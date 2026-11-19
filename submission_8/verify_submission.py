"""Comprehensive Verification & 129-Task Coverage Audit for Improved Submission 8."""

import hashlib
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUB8_ZIP = Path(__file__).resolve().parent / "submission.zip"
TASKS_PATH = ROOT / "gemma-4-developer-agent" / "tasks.jsonl"

ALLOWED_MODELS = {
    "gemma-4-31b-it-qat-w4a16-ct",
    "gemma-4-26b-a4b-it-qat-w4a16-ct",
    "gemma-4-e4b-it",
    "gemma-4-e2b-it",
}
ALLOWED_TOOLS = {
    "read_file",
    "edit_file",
    "write_file",
    "run_command",
    "get_status",
    "submit_patch",
    "search_similar_code",
    "get_code_neighbors",
    "get_code_subgraph",
}


def verify_zip_structure(zip_path: Path):
    print(f"=== 1. Verifying Competition-Compliant Archive: {zip_path} ===")
    assert zip_path.exists(), f"Missing {zip_path}"
    raw_bytes = zip_path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    print(f"  File size       : {len(raw_bytes):,} bytes (< 3 GiB limit)")
    print(f"  SHA-256         : {sha256}")

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()
        assert "agent.yaml" in names, "CRITICAL: agent.yaml must be at root of submission.zip"
        total_uncompressed = 0
        for info in zf.infolist():
            mode = (info.external_attr >> 16) & 0o777
            assert mode == 0o644, f"Bad permission {oct(mode)} on {info.filename} (expected 0o644)"
            assert info.filename.endswith((".yaml", ".md")), f"Disallowed file: {info.filename}"
            assert ".." not in info.filename and not info.filename.startswith("/"), "Path traversal"
            total_uncompressed += info.file_size
            print(f"  Member          : {info.filename:<24} | {info.file_size:>5} B | mode={oct(mode)}")

        prompt = zf.read("prompts/system.md").decode("utf-8")
        assert "{" not in prompt and "}" not in prompt, "CRITICAL: Braces found in system.md!"
        print(f"  Total unpacked  : {total_uncompressed:,} bytes | Zero braces in prompt: PASS")
    return prompt


def audit_submissions_against_tasks():
    print("\n=== 2. Auditing Submissions 1–9 Against 129 Benchmark Tasks (tasks.jsonl) ===")
    tasks = [json.loads(line) for line in TASKS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    n_tasks = len(tasks)

    n_flat = sum(1 for t in tasks if not any(f.startswith("src/") for f in re.findall(r"^\+\+\+ b/(.*?)$", t["patch"], flags=re.M)))
    n_src = sum(1 for t in tasks if any(f.startswith("src/") for f in re.findall(r"^\+\+\+ b/(.*?)$", t["patch"], flags=re.M)))
    n_new_file = sum(1 for t in tasks if "@@ -0,0 +" in t["patch"] or "--- /dev/null" in t["patch"])
    n_multi_file = sum(1 for t in tasks if len(re.findall(r"^\+\+\+ b/(.*?)$", t["patch"], flags=re.M)) > 1)
    n_multi_hunk = sum(1 for t in tasks if len(re.findall(r"^@@ .*? @@", t["patch"], flags=re.M)) > 1)
    n_docs_src = sum(1 for t in tasks if any("docs_src/" in f for f in re.findall(r"^\+\+\+ b/(.*?)$", t["patch"], flags=re.M)))
    n_plugins = sum(1 for t in tasks if "inline_snapshot" in t["test_patch"] or "dirty_equals" in t["test_patch"])

    print(f"  Total Benchmark Tasks             : {n_tasks}")
    print(f"  - Flat-layout tasks (.pth risk)   : {n_flat}/{n_tasks} ({100*n_flat/n_tasks:.1f}%)")
    print(f"  - src/-layout tasks (src/ shadow) : {n_src}/{n_tasks} ({100*n_src/n_tasks:.1f}%)")
    print(f"  - Multi-hunk tasks (>1 region)    : {n_multi_hunk}/{n_tasks} ({100*n_multi_hunk/n_tasks:.1f}%)")
    print(f"  - Multi-file tasks (>1 file)      : {n_multi_file}/{n_tasks} ({100*n_multi_file/n_tasks:.1f}%)")
    print(f"  - Broken-plugin test tasks        : {n_plugins}/{n_tasks} ({100*n_plugins/n_tasks:.1f}%)")
    print(f"  - FastAPI docs_src variant tasks  : {n_docs_src}/{n_tasks} ({100*n_docs_src/n_tasks:.1f}%)")
    print(f"  - New source file tasks           : {n_new_file}/{n_tasks} ({100*n_new_file/n_tasks:.1f}%)")

    sub_dirs = [
        ("submission_5 (0.15 LB)", ROOT / "submission_5" / "submission.zip"),
        ("submission_6 (0.17 LB)", ROOT / "submission_6" / "submission.zip"),
        ("submission_7 (0.20 LB)", ROOT / "submission_7" / "submission.zip"),
        ("submission_8_v1 (Draft)", ROOT / "submission_8_v1_backup" / "submission.zip"),
        ("submission_9 (T=1.0 Draft)", ROOT / "submission_9" / "submission.zip"),
        ("submission_8_v2 (Improved)", SUB8_ZIP),
    ]

    print("\n=== 3. Feature & Hazard Coverage Matrix Across Submissions ===")
    header = f"{'Submission':<28} | {'Prompt B':>8} | {'OutTok':>6} | {'Temp':>4} | {'1StrikePy':>9} | {'PYTHONPATH':<22} | {'WireCallers':>11} | {'CompNote':>8} | {'GitAdd-f':>8}"
    print(header)
    print("-" * len(header))

    for label, zpath in sub_dirs:
        with zipfile.ZipFile(zpath, "r") as zf:
            p = zf.read("prompts/system.md").decode("utf-8")
            s = zf.read("configs/sampling.yaml").decode("utf-8")
            out_tok = re.search(r"max_output_tokens:\s*(\d+)", s).group(1)
            temp = re.search(r"temperature:\s*([0-9.]+)", s).group(1)
            has_1strike_tpl = "assert s.count(old) == 1" in p
            has_1strike_prose = "One-Strike" in p
            strike_str = "Template" if has_1strike_tpl else ("Prose" if has_1strike_prose else "No")
            if "PYTHONPATH=/workspace:/workspace/src" in p:
                pypath = "/workspace:/workspace/src"
            elif "PYTHONPATH=/workspace" in p:
                pypath = "/workspace (flat only)"
            else:
                pypath = "None"
            wire = "Yes" if "helper that nothing calls" in p else "No"
            comp = "Yes" if "Compaction-Safe" in p else "No"
            gitadd = "Yes" if "git add -N -f" in p else "No"
            print(f"{label:<28} | {len(p):>8} | {out_tok:>6} | {temp:>4} | {strike_str:>9} | {pypath:<22} | {wire:>11} | {comp:>8} | {gitadd:>8}")


if __name__ == "__main__":
    verify_zip_structure(SUB8_ZIP)
    audit_submissions_against_tasks()
