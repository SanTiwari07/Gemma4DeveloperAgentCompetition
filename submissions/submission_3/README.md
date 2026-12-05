# Submission 3 Forensic Analysis (`submission_3`)

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 58012121 | 2026-11-05 06:08:07 | Succeeded | 0.12 | 0.13 | No |

The Falsify Clock agent capped each issue at five minutes and 28 calls. The 0.12 public result came from a completed run.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 58012121 on December 5, 2026. SHA-256 `d020eeb842f8511f0536948d9e92eb7b13084105f14568a7823b2efac12bccb7`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

## 1. Submission Overview

- **Submission Number**: 3
- **Submitter Name**: Mridul Bansal
- **Submission Date**: 2026-11-05 (ZIP member timestamps: `2026-11-05 11:34:08` to `11:34:32`; Kaggle UI relative timestamp on 2026-11-21: `16d ago`)
- **Kaggle Description**: `"Falsify Clock v1: gemma-4-31b-it-qat-w4a16-ct, single agent, all 9 tools, no adapters. Cap of 5 min, 28 calls and 60 turns per task so the run can't pass 12 h. Thinking budget 2048, temp 0.2, max output 6144 to avoid context overflow."`
- **Evaluation Score**: **`0.12`** (`7 / 58` tasks resolved on the 58-task public leaderboard; $\Delta = -0.01$ / $-1$ task regression vs. Submission 2's `0.13`)
- **Screenshot Reference**: [`Screenshot 2026-11-21 105509.png`](Screenshot%202026-11-21%20105509.png) and Row 8 of [`../Screenshot 2026-11-21 110233.png`](../Screenshot%202026-11-21%20110233.png)
- **ZIP Filename**: [`submission.zip`](submission.zip) (`3,400` bytes, SHA-256: `d020eeb842f8511f0536948d9e92eb7b13084105f14568a7823b2efac12bccb7`)
- **Main Architectural Approach**: Single `LlmAgent` (`falsify_clock_agent`) with all 9 tools, `temperature: 0.2`, `max_output_tokens: 6144`, `thinking_budget: 2048`, a strict `5 min / 28 calls / 60 turns` budget, and a ceremonial 6-stage "Contract + Failing Repro" workflow (`A. Contract -> B. Locate -> C. Reproduce -> D. Fix -> E. Verify -> F. Finalize`).

**Technical Explanation**: Submission 3 (`Falsify Clock v1`) introduced three important parameter shifts—`temperature: 0.2`, `max_tool_calls: 28`, and a 2-failure Python script fallback for `edit_file`—that later became standard across the project. However, its score declined to **`0.12` (`7/58`)** due to four compounding architectural mistakes:
1. **Path-Resolution Trap on `write_file("/tmp/contract.txt")` and `write_file("/tmp/repro.py")`**: `swegemma/tools/workspace.py` strips leading `/` and resolves all `write_file` paths inside `/workspace` (`/workspace/tmp/contract.txt` and `/workspace/tmp/repro.py`), polluting the working tree and violating Step F (`Confirm the diff touches only library source files`).
2. **Mandatory 5-to-6 Call Ceremony Under a Tight 5-Minute Clock**: Forcing the agent to write `/tmp/contract.txt` on Call 1 and write/run `/tmp/repro.py` on Calls 3–6 consumed 2–3 minutes of the 5-minute wall-clock cap before any source edit was attempted.
3. **Plain-Text `STATE:` and `EDIT:` Lines Outside `<think>`**: Instructing the agent to emit `STATE: ...` before every tool call triggered text-only turn stops without tool calls (which the prompt itself warned `"ends the task"` or wastes continuation nudges).
4. **Retaining All 9 Tools**: Kept `get_code_neighbors`, `search_similar_code`, and `get_code_subgraph` active and explicitly encouraged their use in Stage B.

**Simple Explanation**: Teammate Mridul Bansal built Submission 3 ("Falsify Clock v1") to guarantee the agent would never exceed the 12-hour total limit by capping each task at 5 minutes and 28 tool calls. It also required the agent to write a contract file (`/tmp/contract.txt`) and a reproduction test script (`/tmp/repro.py`) before fixing any code. Unfortunately, the competition's `write_file` tool secretly writes `/tmp/...` files inside the repository folder (`/workspace/tmp/...`), which polluted our code patches, and spending 5–6 steps writing those files inside a strict 5-minute timer caused the agent to run out of time on harder tasks, dropping the score from `0.13` to `0.12`.

---

## 2. Submitter Information, Date, Score, and Archive Manifest

| Field | Value |
|---|---|
| **Submission Number** | Submission 3 |
| **Submitter** | Mridul Bansal |
| **Timestamp (ZIP Metadata)** | `2026-11-05 11:34:08` – `11:34:32` |
| **Public Leaderboard Score** | **`0.12`** (`7 / 58` tasks resolved; $-0.01$ / $-1$ task vs. Submission 2) |
| **Archive Size** | `3,400` bytes (`87 KiB` notebook output container on Kaggle) |
| **Archive SHA-256** | `d020eeb842f8511f0536948d9e92eb7b13084105f14568a7823b2efac12bccb7` |

### Archive File Inventory (`submission_3/submission.zip`)

| File Path | Uncompressed Size | Compressed Size | UNIX Mode | Timestamp | SHA-256 Prefix | Status vs. Sub 2 |
|---|---:|---:|---|---|---|---|
| `agent.yaml` | 478 B | 293 B | `0o100666` | `2026-11-05 11:34:08` | `8f81ddc94b1a1e0b` | Modified |
| `configs/sampling.yaml` | 119 B | 102 B | `0o100666` | `2026-11-05 11:34:10` | `35ee8affce4eb7e2` | Modified |
| `eval_config.yaml` | 94 B | 77 B | `0o100666` | `2026-11-05 11:34:10` | `7e3a13a4c86bdef1` | Modified |
| `prompts/system.md` | 5,160 B | 2,474 B | `0o100666` | `2026-11-05 11:34:32` | `f44dd32693a385f5` | Rewritten (`+2,255` B) |

---

## 3. Architecture Overview and Configuration Diffs (`submission_2` -> `submission_3`)

```diff
--- submission_2/configs/sampling.yaml
+++ submission_3/configs/sampling.yaml
@@ -1,7 +1,6 @@
-temperature: 0.3
+temperature: 0.2
 top_p: 0.95
-top_k: 64
-max_output_tokens: 8192
+max_output_tokens: 6144
 thinking_config:
-  thinking_budget: 768
+  thinking_budget: 2048
   include_thoughts: true
```

```diff
--- submission_2/eval_config.yaml
+++ submission_3/eval_config.yaml
@@ -1,5 +1,5 @@
 evaluation:
   timeout_seconds: 120
-  max_tool_calls: 50
-  max_time_minutes: 6
-  max_turns: 70
+  max_tool_calls: 28
+  max_time_minutes: 5
+  max_turns: 60
```

---

## 4. Deep Forensic Analysis of `prompts/system.md` (`5,160` bytes, 53 lines)

### The 6-Stage "Falsify Clock" Pipeline
1. **Stage A — Contract (`call 1`)**:
   - Line 15: `Write /tmp/contract.txt with write_file. List every concrete literal from the issue: function, class and argument names, exact error messages...`
   - **Forensic Defect**: In `swegemma/tools/workspace.py` (`HARNESS_README.md` §6.2), `_resolve_workspace_path(filepath)` strips leading `/` (`"/tmp/contract.txt"` -> `"/workspace/tmp/contract.txt"`). Furthermore, when the agent later ran `cat /tmp/contract.txt` via `run_command` (which uses real `/bin/bash` where `/tmp` is the container root `/tmp`), `/tmp/contract.txt` did not exist! And inside `/workspace`, `tmp/contract.txt` remained as an untracked file that `submit_patch`'s `git add -N .` staged directly into the graded patch!
2. **Stage B — Locate (`calls 2 to 4`)**:
   - Lines 18–20: `Start with grep -rn "<most specific literal>" --include=*.py . | grep -v test | head -n 20. If the issue names no identifier, use search_similar_code... Use get_code_neighbors on the suspected function at most twice...`
   - **Forensic Defect**: Explicitly drove the agent to invoke `search_similar_code` and `get_code_neighbors` on up to 3 calls out of a 28-call budget.
3. **Stage C — Reproduce (`calls 3 to 6`)**:
   - Lines 24–25: `Write /tmp/repro.py from the issue text... Run it: cd /workspace && timeout 60 python /tmp/repro.py 2>&1 | tail -n 20`
   - **Forensic Defect**: Because `write_file("/tmp/repro.py")` wrote to `/workspace/tmp/repro.py`, running `python /tmp/repro.py` via `run_command` failed with `FileNotFoundError: [Errno 2] No such file or directory: '/tmp/repro.py'`, burning 2–3 extra turns as the agent tried to figure out why the file it just wrote with `write_file` was missing from `/tmp`!
4. **Stage D — Fix (`by call 8 at the latest`)**:
   - Line 32: `Never include triple quotes or backticks in old_string. If edit_file fails twice, rewrite with a small Python script via run_command that reads the file, replaces the exact text and writes it back.`
   - **Valuable Contribution**: Submission 3 was the **first submission in our project** to identify the backtick hazard in `edit_file` and introduce the Python script fallback via `run_command`!
5. **Stage E & F — Verify & Finalize**:
   - Line 42: `cd /workspace && python -m py_compile <every file you edited> && git status --short && git diff --stat`
   - Line 47: `Call get_status around call 12 and call 20.`

---

## 5. What Worked, What Failed, and Final Verdict

### What Worked (Retained in Later Submissions)
1. **`temperature: 0.2` & `max_tool_calls: 28`**: Established the `temperature: 0.2` and `28`-call ceiling used in every subsequent high-performing submission (`submission_5` through `submission_10`).
2. **Backtick Avoidance & Python Script Fallback for `edit_file` (Line 32)**: First discovered that backticks break `edit_file` and that `run_command` + Python file replacement recovers failed edits.
3. **Sibling Code-Path Rule (Line 31)**: `"if the same logic exists in a sync and an async variant, or in two branches of one function, fix both."`

### What Failed (Discarded in Later Submissions)
1. **Using `write_file` on `/tmp/contract.txt` and `/tmp/repro.py`**: Caused `FileNotFoundError` when running `python /tmp/repro.py` and polluted `/workspace/tmp/` in `git status --short` and `submit_patch`.
2. **`max_time_minutes: 5`**: Too short for 31B on 4x L4 GPUs when combined with a multi-step pre-edit ceremony.
3. **Plain-Text `STATE:` / `EDIT:` Prefix Requirement**: Induced text-only responses and wasted turns.
4. **Encouraging Graph Tools (`search_similar_code`, `get_code_neighbors`)**: Wasted tool calls.
