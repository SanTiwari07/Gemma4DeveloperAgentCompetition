"""Write a SYNTHETIC LoRA adapter for testing package_lora_submission.py.

Random bf16 weights, 2 decoder layers, all 7 projections, named the way PEFT
saves an adapter trained on the dequantized QAT checkpoint (Gemma4ClippableLinear
adds `.linear`), plus one vision-tower tensor that the packager must drop.
Layer-0 q_proj/o_proj dimensions match the official sample adapter; the other
dimensions are placeholders. Useless as a model, never submit it.
"""

from __future__ import annotations

import argparse
import json
import random
import struct
from pathlib import Path

HIDDEN, Q_OUT, KV_OUT, INTER = 5376, 8192, 4096, 21504  # q/o from the sample adapter
SHAPES = {  # module: (in_features, out_features)
    "q_proj": (HIDDEN, Q_OUT), "k_proj": (HIDDEN, KV_OUT), "v_proj": (HIDDEN, KV_OUT),
    "o_proj": (Q_OUT, HIDDEN), "gate_proj": (HIDDEN, INTER), "up_proj": (HIDDEN, INTER),
    "down_proj": (INTER, HIDDEN),
}


def bf16_noise(n: int, rng: random.Random) -> bytes:
    # Small random values: bf16 is the top 16 bits of a float32.
    out = bytearray()
    for _ in range(n):
        out += struct.pack("<f", rng.gauss(0, 0.01))[2:]
    return bytes(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "sample_data" / "fake_adapter_r16")
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--layers", type=int, default=2)
    ap.add_argument("--alpha", type=float, default=32)
    args = ap.parse_args()
    rng = random.Random(0)
    noise = bf16_noise(4096, rng)  # tile a small random block to keep this fast

    tensors = []
    for layer in range(args.layers):
        for module, (fin, fout) in SHAPES.items():
            block = "mlp" if module in ("gate_proj", "up_proj", "down_proj") else "self_attn"
            stem = f"base_model.model.model.language_model.layers.{layer}.{block}.{module}.linear"
            tensors.append((f"{stem}.lora_A.weight", [args.rank, fin]))
            tensors.append((f"{stem}.lora_B.weight", [fout, args.rank]))
    tensors.append(("base_model.model.model.vision_tower.encoder.layers.0.q_proj.lora_A.weight", [args.rank, 64]))

    header, offset = {}, 0
    for name, shape in tensors:
        size = shape[0] * shape[1] * 2
        header[name] = {"dtype": "BF16", "shape": shape, "data_offsets": [offset, offset + size]}
        offset += size
    header["__metadata__"] = {"format": "pt"}
    blob = json.dumps(header).encode()
    blob += b" " * (-len(blob) % 8)
    args.out.mkdir(parents=True, exist_ok=True)
    with open(args.out / "adapter_model.safetensors", "wb") as fh:
        fh.write(struct.pack("<Q", len(blob)) + blob)
        for name, shape in tensors:
            size = shape[0] * shape[1] * 2
            fh.write((noise * (size // len(noise) + 1))[:size])
    config = {
        "base_model_name_or_path": "google/gemma-4-31b-it-qat-w4a16-ct",
        "peft_type": "LORA", "task_type": "CAUSAL_LM", "r": args.rank, "lora_alpha": args.alpha,
        "lora_dropout": 0.05, "bias": "none", "use_dora": False, "use_rslora": False,
        "modules_to_save": None, "inference_mode": True, "layers_to_transform": None,
        "target_modules": r".*language_model.*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)\.linear",
    }
    (args.out / "adapter_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    (args.out / "README.md").write_text("synthetic test adapter\n", encoding="utf-8")
    print("wrote", args.out, f"({offset / 1024**2:.1f} MiB of tensors)")


if __name__ == "__main__":
    main()
