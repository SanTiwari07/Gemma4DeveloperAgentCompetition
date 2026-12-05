"""Package a PEFT LoRA adapter into a v3-based submission.zip, with limit checks.

Stdlib only, so it runs locally, in a CPU Kaggle notebook, or on the training box.

What it does:
  1. Reads the v3 bundle (prompt, sampling, budgets) from ../submissions/submission_3/submission.zip.
  2. Inspects adapters/<name>: adapter_config.json + adapter_model.safetensors.
     - rank <= 128 (vLLM max_lora_rank), no DoRA, no modules_to_save, peft_type LORA;
     - every tensor is a lora_A/lora_B pair on a language-model decoder layer;
     - A/B shapes agree with r; dimensions agree with the official sample adapter
       (catches an adapter trained on the wrong base model);
     - lora_B is not all zeros (an untrained adapter changes nothing);
     - optional --scan-nan for NaN/Inf.
  3. Normalises tensor names to the layout of the official sample adapter
     (base_model.model.model.language_model.layers.N...): strips the `.linear`
     that PEFT adds when it wraps Gemma4ClippableLinear, maps text-only
     `model.layers.N` names, drops vision/audio tower tensors. Rewrites
     target_modules to the module names actually present.
  4. Optional --lora-alpha override (the scale alpha/r is the first knob to sweep).
  5. Writes agent.yaml with `adapter: <name>`, checks extensions, size (< 3 GiB
     unpacked), file names, and writes a deterministic zip, then re-reads it.

Budgets: --budget v3 keeps 8 min / 28 calls / 240 s / thinking 4096 (default).
--budget lora-safe uses 6 min / thinking 2048: a forum team (discussion 755677)
saw the same rank-16 adapter run "complete, no score" (over the 12 h limit) at
8 min / 4096 and score 0.17 at 6 min / 2048, because the adapter made each
step ~29% slower. Measure your own adapter's step time before choosing.

Example:
  python package_lora_submission.py --adapter-dir runs/r16/adapter --out submission_lora_r16.zip
  python package_lora_submission.py --adapter-dir runs/r16/adapter --lora-alpha 8 --out sweep_a8.zip
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sft_common import BASE_MODEL, SAMPLE_ADAPTER, load_v3, parse_flat_yaml_numbers  # noqa: E402

MAX_TOTAL_BYTES = 3 * 1024**3  # 3,221,225,472, strict "<"
MAX_LORA_RANK = 128
VLLM_RANKS = (1, 8, 16, 32, 64, 128)  # vLLM rounds max_lora_rank up to one of these
ALLOWED_EXT = {".yaml", ".yml", ".md", ".txt", ".py", ".json", ".safetensors"}
ADAPTER_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
MODULES = ("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj")
CANONICAL_RE = re.compile(
    r"^base_model\.model\.model\.language_model\.layers\.(\d+)\."
    r"(self_attn|mlp)\.(" + "|".join(MODULES) + r")\.lora_(A|B)\.weight$"
)
DROP_RE = re.compile(r"vision_tower|audio_tower|multi_modal_projector|embed_vision|embed_audio")
RENAMES = [
    (re.compile(r"\.(\w+_proj)\.linear\.lora_"), r".\1.lora_"),  # Gemma4ClippableLinear wrapper
    (re.compile(r"\.lora_(A|B)\.default\.weight$"), r".lora_\1.weight"),
    (re.compile(r"^base_model\.model\.model\.layers\."), "base_model.model.model.language_model.layers."),
    (re.compile(r"^base_model\.model\.language_model\.model\.layers\."),
     "base_model.model.model.language_model.layers."),
    (re.compile(r"^base_model\.model\.language_model\.layers\."),
     "base_model.model.model.language_model.layers."),
]
DTYPE_BYTES = {"BF16": 2, "F16": 2, "F32": 4}
BUDGETS = {
    "v3": None,  # keep submission_3/make_submission.py values
    "lora-safe": {"max_time_minutes": 6, "thinking_budget": 2048},
}


class CheckError(Exception):
    pass


# ---------------------------------------------------------------- safetensors

def read_safetensors_header(path: Path) -> tuple[dict, int]:
    with open(path, "rb") as fh:
        raw = fh.read(8)
        if len(raw) != 8:
            raise CheckError(f"{path}: not a safetensors file")
        n = struct.unpack("<Q", raw)[0]
        if n > 100 * 1024**2:
            raise CheckError(f"{path}: header of {n} bytes is implausible")
        header = json.loads(fh.read(n))
    return header, 8 + n


def write_safetensors(src: Path, dst: Path, header: dict, data_start: int, keep: dict[str, str]):
    """Copy tensors listed in keep {old_name: new_name} from src to dst, compacting data."""
    tensors = {k: v for k, v in header.items() if k != "__metadata__"}
    new_header, layout, offset = {}, [], 0
    for old in sorted(keep, key=lambda k: tensors[k]["data_offsets"][0]):
        begin, end = tensors[old]["data_offsets"]
        new_header[keep[old]] = {
            "dtype": tensors[old]["dtype"],
            "shape": tensors[old]["shape"],
            "data_offsets": [offset, offset + end - begin],
        }
        layout.append((begin, end))
        offset += end - begin
    if "__metadata__" in header:
        new_header["__metadata__"] = header["__metadata__"]
    blob = json.dumps(new_header, separators=(",", ":")).encode()
    blob += b" " * (-len(blob) % 8)  # safetensors pads the header to 8 bytes
    with open(src, "rb") as fin, open(dst, "wb") as fout:
        fout.write(struct.pack("<Q", len(blob)) + blob)
        for begin, end in layout:
            fin.seek(data_start + begin)
            remaining = end - begin
            while remaining:
                chunk = fin.read(min(remaining, 64 * 1024**2))
                if not chunk:
                    raise CheckError(f"{src}: truncated tensor data")
                fout.write(chunk)
                remaining -= len(chunk)


def tensor_bytes(fh, data_start: int, info: dict, chunk: int = 64 * 1024**2):
    begin, end = info["data_offsets"]
    fh.seek(data_start + begin)
    remaining = end - begin
    while remaining:
        block = fh.read(min(remaining, chunk))
        remaining -= len(block)
        yield block


def has_nan_or_inf(block: bytes, dtype: str) -> bool:
    """NaN/Inf <=> all exponent bits set. Checked with byte maps + big-int AND (C speed)."""
    if dtype == "BF16":  # exponent = hi[6:0] + lo[7]
        hi = block[1::2].translate(bytes(1 if (b & 0x7F) == 0x7F else 0 for b in range(256)))
        lo = block[0::2].translate(bytes(1 if b & 0x80 else 0 for b in range(256)))
        return (int.from_bytes(hi, "little") & int.from_bytes(lo, "little")) != 0
    if dtype == "F16":  # exponent = hi[6:2]
        hi = block[1::2].translate(bytes(1 if (b & 0x7C) == 0x7C else 0 for b in range(256)))
        return any(hi)
    if dtype == "F32":  # exponent = b3[6:0] + b2[7]
        b3 = block[3::4].translate(bytes(1 if (b & 0x7F) == 0x7F else 0 for b in range(256)))
        b2 = block[2::4].translate(bytes(1 if b & 0x80 else 0 for b in range(256)))
        return (int.from_bytes(b3, "little") & int.from_bytes(b2, "little")) != 0
    return False


# ---------------------------------------------------------------- adapter

def normalise_name(name: str) -> str:
    for pattern, repl in RENAMES:
        name = pattern.sub(repl, name)
    return name


def inspect_adapter(adapter_dir: Path, *, reference_dir: Path | None, scan_nan: bool,
                    allow_unknown: bool) -> dict:
    cfg_path = adapter_dir / "adapter_config.json"
    st_path = adapter_dir / "adapter_model.safetensors"
    for p in (cfg_path, st_path):
        if not p.is_file():
            raise CheckError(f"missing {p}")
    extra = sorted(p.name for p in adapter_dir.iterdir() if p.name not in {cfg_path.name, st_path.name})
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    errors, warnings = [], []

    if cfg.get("peft_type", "LORA") != "LORA":
        errors.append(f"peft_type is {cfg.get('peft_type')!r}, vLLM serves LORA only")
    if cfg.get("use_dora"):
        errors.append("use_dora=true: vLLM does not serve DoRA adapters")
    if cfg.get("modules_to_save"):
        errors.append(f"modules_to_save={cfg['modules_to_save']}: vLLM LoRA cannot load extra full modules")
    if cfg.get("bias", "none") != "none":
        errors.append(f"bias={cfg['bias']!r}: vLLM LoRA expects bias='none'")
    if cfg.get("rank_pattern") or cfg.get("alpha_pattern"):
        warnings.append("rank_pattern/alpha_pattern set: confirm vLLM honours them (prefer uniform r)")
    base = str(cfg.get("base_model_name_or_path", ""))
    if base and "31b" not in base.lower():
        warnings.append(f"base_model_name_or_path={base!r} does not look like the 31B model")
    r = int(cfg.get("r", 0))
    alpha = float(cfg.get("lora_alpha", r))
    if not 1 <= r <= MAX_LORA_RANK:
        errors.append(f"r={r} outside 1..{MAX_LORA_RANK}")

    header, data_start = read_safetensors_header(st_path)
    tensors = {k: v for k, v in header.items() if k != "__metadata__"}
    keep, dropped, unknown = {}, [], []
    for name in tensors:
        if DROP_RE.search(name):
            dropped.append(name)
            continue
        new = normalise_name(name)
        if CANONICAL_RE.match(new):
            if new in keep.values():
                errors.append(f"two tensors map to {new}")
            keep[name] = new
        else:
            unknown.append(name)
    if unknown:
        msg = f"{len(unknown)} tensor names not recognised, e.g. {unknown[:3]}"
        (warnings if allow_unknown else errors).append(msg)
    if dropped:
        warnings.append(f"dropping {len(dropped)} vision/audio tensors, e.g. {dropped[:2]}")

    # Pair and shape checks.
    pairs: dict[tuple, dict] = {}
    dtypes = set()
    for old, new in keep.items():
        layer, _, module, ab = CANONICAL_RE.match(new).groups()
        pairs.setdefault((int(layer), module), {})[ab] = tensors[old]
        dtypes.add(tensors[old]["dtype"])
    ranks = set()
    for (layer, module), ab in sorted(pairs.items()):
        if set(ab) != {"A", "B"}:
            errors.append(f"layer {layer} {module}: has lora_{''.join(ab)} only")
            continue
        a, b = ab["A"]["shape"], ab["B"]["shape"]
        if len(a) != 2 or len(b) != 2 or a[0] != b[1]:
            errors.append(f"layer {layer} {module}: A{a} and B{b} disagree on rank")
            continue
        ranks.add(a[0])
    if ranks and ranks != {r} and not cfg.get("rank_pattern"):
        errors.append(f"tensor ranks {sorted(ranks)} != config r={r}")
    bad_dtypes = dtypes - DTYPE_BYTES.keys()
    if bad_dtypes:
        errors.append(f"unsupported dtypes {sorted(bad_dtypes)}")
    if "F32" in dtypes:
        warnings.append("F32 tensors: save as bf16 to halve the size")

    # Dimension check against the official sample adapter (layer 0 q_proj/o_proj).
    if reference_dir and (reference_dir / "adapter_model.safetensors").is_file():
        ref_header, _ = read_safetensors_header(reference_dir / "adapter_model.safetensors")
        for ref_name, ref in ref_header.items():
            m = CANONICAL_RE.match(ref_name)
            if not m or (int(m.group(1)), m.group(3)) not in pairs:
                continue
            mine = pairs[(int(m.group(1)), m.group(3))][m.group(4)]["shape"]
            ref_shape = ref["shape"]
            # compare the non-rank dimension
            if (m.group(4) == "A" and mine[1] != ref_shape[1]) or (m.group(4) == "B" and mine[0] != ref_shape[0]):
                errors.append(f"{ref_name}: shape {mine} vs reference {ref_shape} (wrong base model?)")

    # Zero / NaN checks.
    zero_b = nonzero_b = 0
    nan_tensors = []
    with open(st_path, "rb") as fh:
        for old, new in keep.items():
            info = tensors[old]
            is_b = ".lora_B." in new
            if not (is_b or scan_nan):
                continue
            all_zero = True
            for block in tensor_bytes(fh, data_start, info):
                if all_zero and block.count(0) != len(block):
                    all_zero = False
                if scan_nan and has_nan_or_inf(block, info["dtype"]):
                    nan_tensors.append(new)
                    break
                if not scan_nan and not all_zero:
                    break
            if is_b:
                zero_b += all_zero
                nonzero_b += not all_zero
    if keep and nonzero_b == 0:
        errors.append("every lora_B tensor is all zeros: the adapter is untrained and changes nothing")
    elif zero_b:
        warnings.append(f"{zero_b} lora_B tensors are all zeros")
    if nan_tensors:
        errors.append(f"NaN/Inf in {len(nan_tensors)} tensors, e.g. {nan_tensors[:2]}")

    modules_found = sorted({m for (_, m) in pairs})
    layers_found = sorted({layer for (layer, _) in pairs})
    params = sum(
        int(t["shape"][0]) * int(t["shape"][1]) for old, t in tensors.items() if old in keep
    )
    size = sum(t["data_offsets"][1] - t["data_offsets"][0] for old, t in tensors.items() if old in keep)
    if r and r not in VLLM_RANKS:
        up = next(x for x in VLLM_RANKS if x >= r) if r <= MAX_LORA_RANK else None
        warnings.append(f"r={r} is not one of {VLLM_RANKS}; vLLM rounds the LoRA buffers up to {up}")
    if r > 32:
        warnings.append(
            f"r={r}: the server sizes LoRA buffers from the largest rank, which costs KV cache "
            "(forum: r16 -> ~27.7k KV tokens on 4xL4). Prefer r<=32 unless you measured it.")

    return {
        "config": cfg, "config_path": cfg_path, "st_path": st_path, "header": header,
        "data_start": data_start, "keep": keep, "renamed": sum(1 for k, v in keep.items() if k != v),
        "dropped": dropped, "errors": errors, "warnings": warnings, "extra_files": extra,
        "r": r, "alpha": alpha, "modules": modules_found, "layers": layers_found,
        "params": params, "bytes": size, "dtypes": sorted(dtypes),
    }


# ---------------------------------------------------------------- bundle

def build_files(v3_files: dict, adapter_name: str, budget: str) -> dict:
    files = dict(v3_files)
    agent = files["agent.yaml"]
    if re.search(r"^adapter:", agent, re.M):
        agent = re.sub(r"^adapter:.*$", f"adapter: {adapter_name}", agent, flags=re.M)
    else:
        agent = re.sub(r"^(model:.*\n)", rf"\1adapter: {adapter_name}\n", agent, count=1, flags=re.M)
    files["agent.yaml"] = agent
    override = BUDGETS[budget]
    if override:
        files["eval_config.yaml"] = re.sub(
            r"(max_time_minutes:\s*)\S+", rf"\g<1>{override['max_time_minutes']}", files["eval_config.yaml"])
        files["configs/sampling.yaml"] = re.sub(
            r"(thinking_budget:\s*)\S+", rf"\g<1>{override['thinking_budget']}", files["configs/sampling.yaml"])
    return files


def check_text_files(files: dict, adapter_name: str, system_prompt: str) -> list[str]:
    errors = []
    agent = files["agent.yaml"]
    if not re.search(rf"^model:\s*{re.escape(BASE_MODEL)}\s*$", agent, re.M):
        errors.append(f"agent.yaml must declare model: {BASE_MODEL}")
    if len(re.findall(rf"^adapter:\s*{re.escape(adapter_name)}\s*$", agent, re.M)) != 1:
        errors.append(f"agent.yaml must contain exactly one 'adapter: {adapter_name}' line")
    if "{" in system_prompt or "}" in system_prompt:
        errors.append("brace in system prompt (ADK would treat it as a state variable)")
    ev = parse_flat_yaml_numbers(files["eval_config.yaml"])
    gen = parse_flat_yaml_numbers(files["configs/sampling.yaml"])
    if gen.get("max_output_tokens", 0) > 32768 or gen.get("thinking_budget", 0) > 32768:
        errors.append("max_output_tokens / thinking_budget above 32768")
    if set(ev) - {"timeout_seconds", "max_tool_calls", "max_time_minutes", "max_turns"}:
        errors.append(f"unknown eval_config keys {sorted(ev)}")
    try:
        import yaml  # optional, preinstalled on Kaggle
    except ImportError:
        return errors

    class IncludeLoader(yaml.SafeLoader):
        pass

    def include(loader, node):
        rel = loader.construct_scalar(node)
        if rel not in files:
            raise CheckError(f"!include {rel} not in bundle")
        return files[rel] if rel.endswith(".md") else yaml.safe_load(files[rel])

    IncludeLoader.add_constructor("!include", include)
    parsed = yaml.load(agent, Loader=IncludeLoader)
    if parsed.get("adapter") != adapter_name or parsed.get("model") != BASE_MODEL:
        errors.append("YAML parse of agent.yaml disagrees with the text checks")
    return errors


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--adapter-dir", type=Path, required=True)
    ap.add_argument("--adapter-name", default="main_lora")
    ap.add_argument("--out", type=Path, help="submission zip to write (not needed with --check-only)")
    ap.add_argument("--budget", choices=sorted(BUDGETS), default="v3")
    ap.add_argument("--lora-alpha", type=float, help="override lora_alpha (scale = alpha / r)")
    ap.add_argument("--reference-adapter", type=Path, default=SAMPLE_ADAPTER)
    ap.add_argument("--scan-nan", action="store_true", help="scan every tensor for NaN/Inf (slower)")
    ap.add_argument("--allow-unknown-tensors", action="store_true")
    ap.add_argument("--check-only", action="store_true", help="inspect the adapter, write nothing")
    args = ap.parse_args(argv)

    if not ADAPTER_NAME_RE.match(args.adapter_name):
        ap.error(f"adapter name must match {ADAPTER_NAME_RE.pattern}")
    if not args.check_only and not args.out:
        ap.error("--out is required unless --check-only is given")
    v3 = load_v3()
    info = inspect_adapter(args.adapter_dir, reference_dir=args.reference_adapter,
                           scan_nan=args.scan_nan, allow_unknown=args.allow_unknown_tensors)
    alpha = args.lora_alpha if args.lora_alpha is not None else info["alpha"]
    report = {
        "adapter_dir": str(args.adapter_dir),
        "rank": info["r"], "lora_alpha": alpha,
        "scale_alpha_over_r": round(alpha / info["r"], 4) if info["r"] else None,
        "target_modules": info["modules"],
        "layers": f"{len(info['layers'])} layers ({info['layers'][0]}..{info['layers'][-1]})" if info["layers"] else "none",
        "tensors_kept": len(info["keep"]), "tensors_renamed": info["renamed"],
        "tensors_dropped": len(info["dropped"]),
        "params": info["params"], "adapter_mib": round(info["bytes"] / 1024**2, 1),
        "dtypes": info["dtypes"],
        "ignored_files_in_adapter_dir": info["extra_files"],
    }
    scale = alpha / info["r"] if info["r"] else 0
    if scale > 1.5:
        info["warnings"].append(
            f"alpha/r = {scale:.2f}: a forum adapter at r16/alpha32 (scale 2) fell into repetition "
            "loops; sweep alpha (e.g. scale 0.5 and 1.0) with --lora-alpha")
    for w in info["warnings"]:
        print("WARNING:", w)
    if info["errors"]:
        for e in info["errors"]:
            print("ERROR:", e)
        print(json.dumps(report, indent=2))
        return 1
    if args.check_only:
        print(json.dumps(report, indent=2))
        print("adapter OK (check only, nothing written)")
        return 0

    files = build_files(v3["FILES"], args.adapter_name, args.budget)
    text_errors = check_text_files(files, args.adapter_name, v3["SYSTEM_PROMPT"])
    if text_errors:
        for e in text_errors:
            print("ERROR:", e)
        return 1

    cfg = dict(info["config"])
    cfg["lora_alpha"] = alpha
    cfg["target_modules"] = info["modules"]
    cfg["inference_mode"] = True
    if cfg.get("layers_to_transform") is not None and set(cfg["layers_to_transform"]) != set(info["layers"]):
        cfg["layers_to_transform"] = None
    cfg_text = json.dumps(cfg, indent=2, sort_keys=True) + "\n"

    prefix = f"adapters/{args.adapter_name}/"
    with tempfile.TemporaryDirectory(prefix="lora_pkg_") as tmp:
        st_out = Path(tmp) / "adapter_model.safetensors"
        if info["renamed"] or info["dropped"]:
            write_safetensors(info["st_path"], st_out, info["header"], info["data_start"], info["keep"])
        else:
            shutil.copyfile(info["st_path"], st_out)
        members = {name: text.encode("utf-8") for name, text in files.items()}
        members[prefix + "adapter_config.json"] = cfg_text.encode("utf-8")
        total = sum(len(b) for b in members.values()) + st_out.stat().st_size
        for name in list(members) + [prefix + "adapter_model.safetensors"]:
            if Path(name).suffix not in ALLOWED_EXT:
                print("ERROR: extension not allowed:", name)
                return 1
        if total >= MAX_TOTAL_BYTES:
            print(f"ERROR: unpacked size {total:,} >= {MAX_TOTAL_BYTES:,} bytes")
            return 1

        args.out.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.out, "w") as zf:
            for name in sorted(members):
                zi = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o100644 << 16
                zf.writestr(zi, members[name])
            zi = zipfile.ZipInfo(prefix + "adapter_model.safetensors", date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_STORED  # bf16 weights barely compress
            zi.external_attr = 0o100644 << 16
            with open(st_out, "rb") as src, zf.open(zi, "w", force_zip64=True) as dst:
                shutil.copyfileobj(src, dst, 64 * 1024**2)

    # Re-open and verify what was written.
    with zipfile.ZipFile(args.out) as zf:
        names = zf.namelist()
        assert zf.testzip() is None, "corrupt zip"
        assert len(names) == len(set(names)), "duplicate members"
        assert all(not n.startswith("/") and ".." not in Path(n).parts for n in names)
        for name, data in members.items():
            assert zf.read(name) == data, name
        unpacked = sum(i.file_size for i in zf.infolist())
        assert unpacked < MAX_TOTAL_BYTES
        with zf.open(prefix + "adapter_model.safetensors") as fh:
            n = struct.unpack("<Q", fh.read(8))[0]
            zipped_header = json.loads(fh.read(n))
        zipped_names = [k for k in zipped_header if k != "__metadata__"]
        assert all(CANONICAL_RE.match(k) for k in zipped_names), "non-canonical tensor name in zip"
        assert len(zipped_names) == len(info["keep"])

    digest = hashlib.sha256()
    with open(args.out, "rb") as fh:
        for block in iter(lambda: fh.read(64 * 1024**2), b""):
            digest.update(block)
    ev = parse_flat_yaml_numbers(files["eval_config.yaml"])
    gen = parse_flat_yaml_numbers(files["configs/sampling.yaml"])
    report.update({
        "zip": str(args.out), "members": sorted(names),
        "unpacked_bytes": unpacked, "zip_bytes": args.out.stat().st_size,
        "budget": {**ev, "thinking_budget": gen.get("thinking_budget")},
        "sha256": digest.hexdigest(),
    })
    print(json.dumps(report, indent=2))
    if args.budget == "v3":
        print("NOTE: v3 budgets (8 min / thinking 4096). With an adapter each step is slower; time a "
              "run on 4xL4 (check_vllm_adapter.py --latency) before submitting, or use --budget lora-safe.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
