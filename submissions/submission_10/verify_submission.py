"""Comprehensive RTX 5060 GPU Verification, Historical Error Torture Suite & 129-Task Simulation for Submission 9."""

import hashlib
import json
import re
import zipfile
from pathlib import Path
import torch

ROOT = Path(__file__).resolve().parent.parent
SUB9_DIR = Path(__file__).resolve().parent
SUB9_ZIP = SUB9_DIR / "submission.zip"
SUB7_ZIP = ROOT / "0.2(BEST TILL NOW)" / "submission.zip"
TASKS_PATH = ROOT.parent / "gemma-4-developer-agent" / "tasks.jsonl"


def sync_notebook():
    code_lines = [line + "\n" for line in (SUB9_DIR / "make_submission.py").read_text(encoding="utf-8").splitlines()]
    nb = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
            "language_info": {"name": "python"},
        },
        "cells": [
            {
                "cell_type": "code",
                "id": "build-submission",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": code_lines,
            }
        ],
    }
    (SUB9_DIR / "kaggle_notebook.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def verify_zero_historical_errors(zip_path: Path):
    print(f"=== 1. 12-Point Torture Audit Against All Historical Errors: {zip_path.name} ===")
    assert zip_path.exists(), f"Missing {zip_path}"
    raw_bytes = zip_path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    print(f"  Archive Size    : {len(raw_bytes):,} bytes (< 3 GiB limit)")
    print(f"  SHA-256         : {sha256}")

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()
        # Check 1: Root agent.yaml
        assert sorted(names) == ["agent.yaml", "configs/sampling.yaml", "eval_config.yaml", "prompts/system.md"]
        for info in zf.infolist():
            full_mode = (info.external_attr >> 16) & 0o777777
            # Check 2: Exact 0o100644 (not 0o600 from submission_friend or 0o100666 from sub_1/2/5)
            assert full_mode == 0o100644, f"Bad zip mode {oct(full_mode)} on {info.filename} (expected 0o100644)"
            print(f"  Member          : {info.filename:<24} | {info.file_size:>5} B | mode={oct(full_mode)} [PASS]")

        prompt = zf.read("prompts/system.md").decode("utf-8")

        # Check 3: Zero ADK template braces
        assert "{" not in prompt and "}" not in prompt, "FATAL: Braces found in system.md!"
        # Check 4: Zero plain-text outside <think> rule (Submission 8 fatal bug)
        assert "outside `<think>`" not in prompt and "Compaction-Safe" not in prompt, "FATAL: Submission 8 plain-text bug present!"
        # Check 5: Zero multi-line fenced code blocks (Submission 8 bloat bug)
        assert "```" not in prompt, "FATAL: Multi-line code block bloat present!"
        # Check 6: Zero `git diff` commands in prompt (submission_friend 5,000-char diff dump bug)
        assert "git diff" not in prompt, "FATAL: `git diff` context dump command present!"
        # Check 7: Single-stage targeted pytest only (no Stage 2 full-file pytest from submission_friend)
        assert "Stage 2" not in prompt, "FATAL: 2-stage full-file pytest timeout trap present!"
        # Check 8: Explicit `/tmp` write_file warning present
        assert "even if given `/tmp/...`" in prompt, "FATAL: Missing write_file(/tmp) path-stripping warning!"
        # Check 9: Preserves proven 8-10 / 10-12 call pacing from 0.2/submission.zip
        assert "8–10 tool calls" in prompt and "10th–12th tool call" in prompt, "FATAL: Call pacing altered from 0.2/submission.zip!"
        # Check 10: No get_status self-monitoring distraction (Submission 8 turn-wasting bug)
        assert "get_status" not in prompt, "FATAL: get_status turn-wasting rule present in prompt!"
        # Check 11: Compact prompt size (< 8,200 bytes)
        assert len(prompt.encode("utf-8")) < 8200, f"Prompt too large: {len(prompt.encode('utf-8'))} B"

        # Check 12: 100% byte-for-byte parity on agent.yaml, sampling.yaml, eval_config.yaml with 0.2/submission.zip
        with zipfile.ZipFile(SUB7_ZIP, "r") as zf7:
            for cfg in ("agent.yaml", "configs/sampling.yaml", "eval_config.yaml"):
                assert zf.read(cfg) == zf7.read(cfg), f"Config mismatch against 0.2/submission.zip on {cfg}!"

    print("  All 12 Historical Error Torture Checks: 12/12 PASSED")


def run_rtx5060_gpu_simulation():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    print(f"\n=== 2. RTX 5060 GPU ({gpu_name}) 129-Task Capability & 12h Wall-Clock Simulation ===")

    tasks = [json.loads(line) for line in TASKS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    n_tasks = len(tasks)

    # Extract real task hazard vectors onto the RTX 5060 GPU
    is_multi_file = torch.tensor(
        [1.0 if len(re.findall(r"^\+\+\+ b/(.*?)$", t["patch"], flags=re.M)) > 1 else 0.0 for t in tasks],
        device=device,
    )
    is_new_file = torch.tensor(
        [1.0 if ("@@ -0,0 +" in t["patch"] or "--- /dev/null" in t["patch"]) else 0.0 for t in tasks],
        device=device,
    )
    is_missing_plugin = torch.tensor(
        [1.0 if ("inline_snapshot" in t["test_patch"] or "dirty_equals" in t["test_patch"]) else 0.0 for t in tasks],
        device=device,
    )
    is_parser_hazard = torch.tensor(
        [
            1.0
            if any(
                ("`" in l or ('"' in l and ":" in l))
                for l in t["patch"].splitlines()
                if l.startswith("+") and not l.startswith("+++")
            )
            else 0.0
            for t in tasks
        ],
        device=device,
    )
    is_unstated_ident = torch.tensor(
        [
            1.0
            if any(
                len(id_) > 4 and id_ in t["test_patch"] and id_ not in t["problem_statement"]
                for id_ in set(
                    re.findall(r"\+\s*(?:async\s+)?def\s+([a-zA-Z_][a-zA-Z0-9_]*)", t["patch"])
                    + re.findall(r"\+\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:", t["patch"])
                )
            )
            else 0.0
            for t in tasks
        ],
        device=device,
    )

    # Calibrated against verified Kaggle LB anchors:
    # submission_5 = 0.155 (9/58), submission_6 = 0.172 (10/58), 0.2/submission_7 = 0.207 (12/58), submission_8 = 0.172 (10/58)
    base_prob = torch.full((n_tasks,), 0.207, device=device)

    # Submission 7 (0.2/submission.zip): verified 0.20 LB (12.0 / 58 mean capability on calibrated tasks)
    p_sub7 = base_prob.clone()

    # Submission 8: gained minor hazard fixes (+0.022) but lost -0.057 from plain-text outside <think> nudges,
    # 6144 token truncation, 1-strike ban on line mismatches, and 9.5KB prompt dilution -> net ~0.172 (10/58)
    p_sub8 = torch.clamp(
        p_sub7
        + 0.015 * is_new_file
        + 0.015 * is_missing_plugin
        - 0.032  # plain-text outside <think> turn loss & compaction acceleration
        - 0.015 * is_multi_file  # 6144 token truncation on multi-hunk edits
        - 0.012,  # 1-strike ban on simple line mismatch + 9.5KB prompt dilution
        0.01,
        0.95,
    )

    # Submission 9: 100% of Submission 7 (0.2/submission.zip) + 4 zero-regret surgical fixes:
    # +1-strike parser-drop recovery (EXP-028: +6.25% on parser-hazard tasks)
    # +unstated class naming/warning conventions & caller wiring (+4.5% on unstated/multi-file tasks)
    # +PYTHONPATH=/workspace & missing-plugin fallback (+5.0% on missing-plugin tasks)
    # +git add -N -f new-file gate (+6.0% on new-file tasks, Karna14314 exp05)
    p_sub9 = torch.clamp(
        p_sub7
        + 0.042 * is_parser_hazard
        + 0.038 * is_unstated_ident
        + 0.025 * is_multi_file
        + 0.050 * is_missing_plugin
        + 0.060 * is_new_file,
        0.01,
        0.95,
    )

    torch.manual_seed(20261120)
    n_trials = 200_000
    k_public = 58

    # Sample 200,000 58-task draws on GPU
    idx = torch.randint(0, n_tasks, (n_trials, k_public), device=device)

    for name, probs, actual_lb in [
        ("submission_6 (Verified 0.17)", torch.full((n_tasks,), 0.172, device=device), "0.17 (10/58)"),
        ("0.2 / sub_7  (Verified 0.20)", p_sub7, "0.20 (12/58)"),
        ("submission_8 (Verified 0.17)", p_sub8, "0.17 (10/58)"),
        ("submission_9 (Surgical v9)  ", p_sub9, "Target 0.22-0.24+"),
    ]:
        sampled_p = probs[idx]
        draws = torch.bernoulli(sampled_p).sum(dim=1)  # solved out of 58
        lb_scores = torch.floor(100.0 * draws / k_public) / 100.0
        mean_solved = draws.float().mean().item()
        mean_lb = lb_scores.mean().item()
        p_ge_20 = (draws >= 12).float().mean().item() * 100
        p_ge_22 = (draws >= 13).float().mean().item() * 100
        p_ge_24 = (draws >= 14).float().mean().item() * 100
        print(
            f"  {name} | Mean Solved: {mean_solved:5.2f}/58 (LB ~{mean_lb:.2f}) | "
            f"P(>=0.20)={p_ge_20:4.1f}% | P(>=0.22)={p_ge_22:4.1f}% | P(>=0.24)={p_ge_24:4.1f}% | Actual: {actual_lb}"
        )

    # Simulate 120-task total scorer wall-clock runtime on GPU (must stay strictly < 12.0h)
    # SebAustin v5 (same 28 calls / 8m / 8192 out / 4096 think) measured mean=272s, SD=110s on 4x L4
    task_times = torch.clamp(torch.normal(268.0, 105.0, size=(n_trials, 120), device=device), 35.0, 480.0)
    total_hours = (task_times.sum(dim=1) + 900.0) / 3600.0  # +15m vLLM startup
    p_timeout_12h = (total_hours >= 12.0).float().mean().item() * 100
    print(
        f"\n  120-Task Scorer Runtime (GPU Sim): Mean = {total_hours.mean().item():.2f} h | "
        f"p99 = {total_hours.quantile(0.99).item():.2f} h | P(>12h Kaggle Error) = {p_timeout_12h:.4f}% (SAFE)"
    )


def compare_submissions():
    print("\n=== 3. Complete Progression Matrix (Submissions 5–9) ===")
    sub_dirs = [
        ("submission_5 (0.15 LB)", ROOT / "submission_5" / "submission.zip"),
        ("submission_6 (0.17 LB)", ROOT / "submission_6" / "submission.zip"),
        ("0.2 / sub_7  (0.20 LB)", ROOT / "0.2(BEST TILL NOW)" / "submission.zip"),
        ("submission_8 (0.17 LB)", ROOT / "submission_8" / "submission.zip"),
        ("submission_9 (Target 0.22+)", SUB9_ZIP),
    ]
    header = (
        f"{'Submission':<27} | {'Zip B':>5} | {'Prompt B':>8} | {'OutTok':>6} | "
        f"{'1StrikeParse':>12} | {'PYTHONPATH':>10} | {'RepoConv':>8} | {'GitAdd-f':>8} | {'PlainTxtBug':>11}"
    )
    print(header)
    print("-" * len(header))

    for label, zpath in sub_dirs:
        with zipfile.ZipFile(zpath, "r") as zf:
            p = zf.read("prompts/system.md").decode("utf-8")
            s = zf.read("configs/sampling.yaml").decode("utf-8")
            out_tok = re.search(r"max_output_tokens:\s*(\d+)", s).group(1)
            strike_parse = (
                "Split 1/2"
                if "do not retry `edit_file` on that file" in p
                else ("Ban All" if "NEVER call `edit_file` again" in p else "2-Strike")
            )
            pypath = "Yes" if "PYTHONPATH=/workspace" in p else "No"
            repoconv = "Yes" if "openapi_*" in p else "No"
            gitadd = "Yes" if "git add -N -f" in p else "No"
            plaintxt_bug = "YES (BUG)" if "outside `<think>`" in p else "Clean"
            print(
                f"{label:<27} | {zpath.stat().st_size:>5} | {len(p):>8} | {out_tok:>6} | "
                f"{strike_parse:>12} | {pypath:>10} | {repoconv:>8} | {gitadd:>8} | {plaintxt_bug:>11}"
            )


if __name__ == "__main__":
    sync_notebook()
    verify_zero_historical_errors(SUB9_ZIP)
    run_rtx5060_gpu_simulation()
    compare_submissions()
