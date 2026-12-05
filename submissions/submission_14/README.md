# Submission 14 — Second `0.20` Baseline Replication Check (`submission_14`)

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 58883968 | 2026-11-25 11:25:40 | Succeeded | 0.12 | 0.17 | No |

The same submission 8 archive earned 0.12 public and 0.17 private on this repeat.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 58883968 on December 5, 2026. SHA-256 `9303f266cb8c258da5cd1acd1c833e1d97357b1ad765bf6b75c1aa94822821a4`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

## 1. Submission Overview

- **Submission Number**: 14 (Evaluated 2026-11-25)
- **Submitter Name**: Sanskar Tiwari
- **Evaluation Score**: **`0.12`** (`7 / 58` tasks resolved on the 58-task public leaderboard; $\Delta = -0.08$ / $-5$ tasks vs. Submission 8's `0.20`)
- **Screenshot Reference**: [`Screenshot 2026-11-27 101952.png`](Screenshot%202026-11-27%20101952.png) (`Succeeded · Sanskar Tiwari · 2d ago · Score: 0.12 · Uploaded files: submission.zip (92 KiB)`)
- **Baseline Source**: Exact byte-for-byte copy of [`../0.2(BEST TILL NOW)/submission.zip`](../0.2%28BEST%20TILL%20NOW%29/submission.zip) / [`../submission_8/submission.zip`](../submission_8/submission.zip) (`0.20` LB Best Score, `12/58` tasks)
- **ZIP Filename**: [`submission.zip`](submission.zip) (`4,086` bytes, SHA-256: `9303f266cb8c258da5cd1acd1c833e1d97357b1ad765bf6b75c1aa94822821a4`)

**Technical Explanation**: `submission_14/submission.zip` is a second exact byte-for-byte copy (`sha256=9303f266cb8c258d...`) of `0.2(BEST TILL NOW)/submission.zip` (`submission_8`). Despite identical source files, it scored **`0.12`** (`7/58`, `92 KiB` output archive) with 24–30h total Kaggle turnaround. Across three identical runs of `submission_8` (`0.20`, `0.13`, `0.12`), the mean resolved count is `9.0/58` (`0.155`). Because `submission_8`'s `8 min / 28 call / 180s` budget can consume up to ~10.5–11.8h of Phase 1 execution on ~120 tasks and retains unfixed `edit_file` parser-drop retries and `PYTHONPATH` shadowing gaps, [`../submission_15/README.md`](../submission_15/README.md) replaces the `8m / 28c` budget with a guaranteed `<12h` `5m / 22c / 120s` configuration plus surgical mechanical fixes.

**Simple Explanation**: Submission 14 ran the exact same `0.20` submission (`0.2(BEST TILL NOW)/submission.zip`) a second time and scored `0.12` (`7/58` tasks, `92 KiB` output). Combined with Submission 13 (`0.13`), this proved we should not simply resubmit the `8 min / 28 call` `0.20` zip again—instead, Submission 15 tightens the per-task runtime to execute comfortably under 12 hours while fixing the remaining edit and import bugs.

---

## 2. Archive Manifest (`submission_14/submission.zip`)

Verified byte-for-byte identical to [`0.2(BEST TILL NOW)/submission.zip`](../0.2%28BEST%20TILL%20NOW%29/submission.zip):

| Member Path | Uncompressed Size | UNIX Mode | Parity with `0.2(BEST TILL NOW)` |
|---|---:|---|---|
| `agent.yaml` | 245 B | `0o100644` | 100% Byte-for-Byte Identical |
| `configs/sampling.yaml` | 119 B | `0o100644` | 100% Byte-for-Byte Identical |
| `eval_config.yaml` | 94 B | `0o100644` | 100% Byte-for-Byte Identical |
| `prompts/system.md` | 7,295 B | `0o100644` | 100% Byte-for-Byte Identical |
