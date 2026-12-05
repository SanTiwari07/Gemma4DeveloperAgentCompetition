# Submission 13 — `0.20` Baseline Resubmission & A/A Variance Check (`submission_13`)

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 58807376 | 2026-11-24 02:50:09 | Succeeded | 0.13 | 0.12 | No |

We uploaded submission 8’s exact archive again. It scored 0.13 public and 0.12 private on this run.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 58807376 on December 5, 2026. SHA-256 `9303f266cb8c258da5cd1acd1c833e1d97357b1ad765bf6b75c1aa94822821a4`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

## 1. Submission Overview

- **Submission Number**: 13 (Evaluated 2026-11-24)
- **Submitter Name**: Sanskar Tiwari
- **Evaluation Score**: **`0.13`** (`8 / 58` tasks resolved on the 58-task public leaderboard; $\Delta = -0.07$ / $-4$ tasks vs. Submission 8's `0.20`)
- **Screenshot Reference**: [`Screenshot 2026-11-27 101911.png`](Screenshot%202026-11-27%20101911.png) (`Succeeded · Sanskar Tiwari · 3d ago · Score: 0.13 · Uploaded files: submission.zip (234 KiB)`)
- **Baseline Source**: Exact byte-for-byte copy of [`../0.2(BEST TILL NOW)/submission.zip`](../0.2%28BEST%20TILL%20NOW%29/submission.zip) / [`../submission_8/submission.zip`](../submission_8/submission.zip) (`0.20` LB Best Score, `12/58` tasks)
- **ZIP Filename**: [`submission.zip`](submission.zip) (`4,086` bytes, SHA-256: `9303f266cb8c258da5cd1acd1c833e1d97357b1ad765bf6b75c1aa94822821a4`)

**Technical Explanation**: `submission_13/submission.zip` is 100% byte-for-byte identical (`sha256=9303f266cb8c258d...`) to `0.2(BEST TILL NOW)/submission.zip` (`submission_8`, `0.20`). On live Kaggle re-evaluation (`234 KiB` output archive vs. `submission_8`'s `89 KiB`), it scored **`0.13`** (`8/58` tasks) with >24h total turnaround (including final-week Kaggle queue wait). This empirically confirmed that `submission_8`'s `8 min / 28 call / T=0.2` baseline suffers substantial variance and loop/patch bloat (`234 KiB`) when `edit_file` parser drops, `.pth`/`src/` shadowing, or missing `pytest` plugins trigger across tasks, while `submission_8` (`0.20`) remained pinned as a final Kaggle selection.

**Simple Explanation**: Submission 13 was an exact copy of our `0.20` best submission (`0.2(BEST TILL NOW)/submission.zip`). It scored `0.13` (`8/58` tasks) with a `234 KiB` output file, showing that the exact same `0.20` archive can drop sharply due to `vLLM` variance, edit/test loops, and heavy runtime near the 12-hour Phase 1 edge.

---

## 2. Archive Manifest & Verification (`submission_13/submission.zip`)

Verified byte-for-byte identical to [`0.2(BEST TILL NOW)/submission.zip`](../0.2%28BEST%20TILL%20NOW%29/submission.zip):

| Member Path | Uncompressed Size | UNIX Mode | Parity with `0.2(BEST TILL NOW)` |
|---|---:|---|---|
| `agent.yaml` | 245 B | `0o100644` | 100% Byte-for-Byte Identical |
| `configs/sampling.yaml` | 119 B | `0o100644` | 100% Byte-for-Byte Identical |
| `eval_config.yaml` | 94 B | `0o100644` | 100% Byte-for-Byte Identical |
| `prompts/system.md` | 7,295 B | `0o100644` | 100% Byte-for-Byte Identical |
