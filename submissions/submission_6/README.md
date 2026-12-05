# Submission 6 Forensic Analysis (`submission_6`)

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 58168592 | 2026-11-09 15:16:55 | System error | — | — | No |

The prompt added a full-file test after a focused test. Our review flagged the extra runtime and restrictive ZIP permissions as possible explanations. Kaggle reported only a system error.

**Kaggle error message**

> A system error. Please try resubmitting to resolve the error and contact Kaggle Support if it persists.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 58168592 on December 5, 2026. SHA-256 `4dae40b7fb61ea4aff4430db9df1b8c6ff0dbcb52be4095cd0806fe150504d5f`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

## 1. Submission Overview

- **Submission Number**: 6
- **Submitter Name**: Srujan Satav
- **Submission Date**: 2026-11-09 (ZIP member timestamps: `2026-11-09 20:31:38`; Kaggle UI relative timestamp on 2026-11-21: `12d ago`)
- **Kaggle Description**: None (Previously tracked as `submission_friend` / `sub_v5_chanakya_31b`)
- **Evaluation Score**: **`Kaggle Error`** (`A system error. Please try resubmitting to resolve the error and contact Kaggle Support if it persists.` — no score issued)
- **Screenshot Reference**: [`Screenshot 2026-11-21 105802.png`](Screenshot%202026-11-21%20105802.png) and Row 5 of [`../Screenshot 2026-11-21 110233.png`](../Screenshot%202026-11-21%20110233.png)
- **ZIP Filename**: [`submission.zip`](submission.zip) (`3,825` bytes, SHA-256: `4dae40b7fb61ea4aff4430db9df1b8c6ff0dbcb52be4095cd0806fe150504d5f`)
- **Main Architectural Approach**: Built on `submission_5`'s 6-tool single `LlmAgent` (`28 calls / 8 min / 240s`), adding `edit_file` argument order and 2-failure fallback rules, **but introducing a fatal 2-stage pytest workflow (Stage 2 running the entire test file without `-k`), unbatched commands, `git status --short && git diff` context dumps, a misleading `/tmp/repro.py` rule, and restrictive `0o600` ZIP permissions**.

**Technical Explanation**: Submission 6 attempted to upgrade `submission_5` (`0.15` LB) by adding `edit_file` parameter order (`filepath, old_string, new_string`), a 2-failure `python3 -c` fallback, and parallel code-path checks. However, it simultaneously introduced **five execution and packaging risks** worth investigating:
1. **Mandatory Stage 2 Full-File Pytest Without `-k` (Lines 23–24)**: Instructed the agent that after Stage 1 (`pytest tests/test_target.py -k "test_feature"`) passed, it must run **Stage 2 (`pytest tests/test_target.py -x -q --tb=short`)** across the entire test file. In `fastapi` and `rich`, single test files often contain dozens of slow or broken tests (`inline_snapshot`, slow subprocess/console rendering), potentially consuming a large share of the competition runtime budget.
2. **Unbounded `git status --short && git diff` Before Submission (Lines 32, 41)**: Forced the agent to dump up to `5,000` characters of full `git diff` output into the prompt context on its penultimate turn, inflating vLLM prompt prefill latency and triggering late-turn context compaction.
3. **Zero Command Batching**: Unlike `submission_7` and `submission_8`, it did not batch `git grep` searches with `;`.
4. **Misleading `/tmp/repro.py` Rule Without `write_file` Warning (Line 44)**: Told the agent `"create it ONLY in /tmp (e.g. /tmp/repro.py), never inside /workspace"`, without warning that `write_file("/tmp/repro.py")` strips `/` and writes inside `/workspace/tmp/repro.py`!
5. **Malformed `0o600` UNIX Permissions in ZIP Archive**: All four ZIP entries had `external_attr` mode `0o600` (missing the regular-file bit `0o100000` and world/group read bits `0o044`, compared to `0o100644` in `submission_4`, `7`, `8`, `9`, `10`).

**Simple Explanation**: Teammate Srujan Satav submitted Submission 6 to improve how the agent edits files and checks for regressions. While it had good ideas for fixing `edit_file` errors, it told the agent to run a second, much slower "full test file" check on every bug and to print out the entire code diff before submitting. Extra test runs could consume the time budget. Kaggle did not identify the cause of the system error.

---

## 2. Submitter Information, Date, Score, and Archive Manifest

| Field | Value |
|---|---|
| **Submission Number** | Submission 6 |
| **Submitter** | Srujan Satav |
| **Timestamp (ZIP Metadata)** | `2026-11-09 20:31:38` (`12d ago` on 2026-11-21 screenshot) |
| **Public Leaderboard Score** | **`Kaggle Error`** (system error, cause unspecified) |
| **Archive Size** | `3,825` bytes |
| **Archive SHA-256** | `4dae40b7fb61ea4aff4430db9df1b8c6ff0dbcb52be4095cd0806fe150504d5f` |

### Archive File Inventory (`submission_6/submission.zip`)

| File Path | Uncompressed Size | Compressed Size | UNIX Mode | Timestamp | SHA-256 Prefix | Status vs. Sub 5 |
|---|---:|---:|---|---|---|---|
| `agent.yaml` | 245 B | 163 B | **`0o600`** | `2026-11-09 20:31:38` | `6ad913b0c0cb67d6` | Same content, bad mode (`0o600`) |
| `configs/sampling.yaml` | 119 B | 101 B | **`0o600`** | `2026-11-09 20:31:38` | `571a934e89911734` | Same content, bad mode (`0o600`) |
| `eval_config.yaml` | 94 B | 75 B | **`0o600`** | `2026-11-09 20:31:38` | `916cf6cb34a6cc3d` | Same content, bad mode (`0o600`) |
| `prompts/system.md` | 6,803 B | 3,032 B | **`0o600`** | `2026-11-09 20:31:38` | `a3f997f71cbc40a9` | Modified (`+2,272` B vs. Sub 5) |

---

## 3. Exact Prompt Diff (`submission_5` -> `submission_6`)

```diff
--- submission_5/prompts/system.md
+++ submission_6/prompts/system.md
@@ -13,18 +13,26 @@
-### 2. Implement the Solution Directly
-- Apply the minimal necessary fix or feature directly to the source files using `edit_file` or `write_file`.
+### 2. Implement the Solution Directly and Completely
+- Apply the minimal necessary fix or feature directly to the source files using `edit_file`. Prefer `edit_file` over `write_file` on existing files so you never accidentally overwrite a file.
+- **CRITICAL `edit_file` Argument Order**: When calling `edit_file`, always pass the arguments in this exact order: `filepath` first, `old_string` second, `new_string` third.
+- Copy `old_string` verbatim from `read_file` output (without line numbers), including 3 to 5 lines of surrounding context so it matches uniquely. Never end `old_string` or `new_string` with a raw backtick; include one extra surrounding line instead.
+- **2-Failure `edit_file` Fallback**: If `edit_file` fails, re-read the target lines with `read_file` and never resend the identical `old_string`. After 2 failed `edit_file` calls on the same file, stop calling `edit_file` on that file and apply the change via `run_command` using `python3 -c` and `pathlib.Path` (verifying `s.count(old) == 1` before writing).
+- **Parallel Implementation Completeness**: Before testing, check with `git grep -n` whether the modified function, parameter, or logic also exists in parallel code paths — such as sync vs async variants, `@overload` type signatures, sibling classes or helper modules, and `__all__` exports — and update every parallel site consistently.
 - Strictly adhere to specified error strings, exception types, HTTP status codes, and API signatures.
 - For documentation code tasks (e.g. FastAPI), edit executable code under `docs_src/`.
 
-### 3. Run Targeted Tests Only (Existing Tests May Be Broken)
-- **Run ONLY Targeted Tests**: Run only the specific test file or test method directly verifying the bug or feature you modified (e.g. `pytest tests/test_target.py -k test_feature` or `python3 -m unittest tests.test_target`).
+### 3. Run Two-Stage Targeted Tests Only (Existing Tests May Be Broken)
+- **Stage 1 (Targeted Test)**: Run only the specific test method or keyword directly verifying the bug or feature you modified (e.g. `pytest tests/test_target.py -k "test_feature" -x -q --tb=short` or `python3 -m unittest tests.test_target`).
+- **Stage 2 (Single-File Regression Check)**: Once Stage 1 passes, run the full target test file (`pytest tests/test_target.py -x -q --tb=short`) to ensure your change did not break sibling `PASS_TO_PASS` tests in that file.
```

---

## 4. What Worked, What Failed, and Lessons Learned

### Valuable Ideas Introduced in Submission 6 (Later Rescued in Submission 8 -> `0.20` LB)
Even though Submission 6 failed with `Kaggle Error`, inspecting its `prompts/system.md` reveals that **three of its Section 2 rules were genuinely valuable** and were later rescued (in clean form) in `submission_8` (`0.20` LB):
1. **`Prefer edit_file over write_file on existing files`** (Line 14).
2. **`CRITICAL edit_file Argument Order: filepath first, old_string second, new_string third`** (Line 15).
3. **Tightening exploration pacing from `10` calls to `8–10` calls (`10th–12th` call edit deadline)** (Lines 39–40).

### Risks identified during review
1. **NEVER run Stage 2 full-file `pytest` without `-k`**: Running an entire test file without `-k` hits unrelated broken/slow tests and blows up wall-clock time across 120 tasks.
2. **NEVER run `git diff` before `submit_patch`**: `git status --short` is sufficient and costs <100 chars; `git diff` dumps up to 5,000 chars of redundant tokens into context.
3. **NEVER tell the agent to create `/tmp/repro.py` without explicitly forbidding `write_file`**: `write_file("/tmp/repro.py")` writes to `/workspace/tmp/repro.py`.
4. **ALWAYS enforce `0o100644` permissions on all ZIP entries**.
