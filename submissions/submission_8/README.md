# Submission 8 Forensic Analysis — Best Performing Solution (`submission_8` & `0.2(BEST TILL NOW)`)

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 58510502 | 2026-11-18 13:04:35 | Succeeded | 0.20 | 0.17 | Yes |

We shortened the command timeout to 180 seconds and required the agent to read the target lines before editing. This selected run earned our best public score and determined our final placement.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 58510502 on December 5, 2026. SHA-256 `9303f266cb8c258da5cd1acd1c833e1d97357b1ad765bf6b75c1aa94822821a4`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

## 1. Submission Overview

- **Submission Number**: 8 (Identical byte-for-byte to [`../0.2(BEST TILL NOW)/submission.zip`](../0.2%28BEST%20TILL%20NOW%29/submission.zip))
- **Submitter Name**: Sanskar Tiwari
- **Submission Date**: 2026-11-18 (Kaggle UI relative timestamp on 2026-11-21: `3d ago`; deterministic ZIP member timestamps: `1980-01-01 00:00:00`)
- **Kaggle Description**: None (Selected for Final Leaderboard Scoring — Yellow selection indicator on [`../Screenshot 2026-11-21 110233.png`](../Screenshot%202026-11-21%20110233.png))
- **Evaluation Score**: **`0.20`** (`12 / 58` tasks resolved on the 58-task public leaderboard; $\lfloor 100 \times 12 / 58 \rfloor / 100 = 0.20$; $\Delta = +0.03$ / $+2$ tasks over Submission 7's `0.17` — **HIGHEST SCORE IN PROJECT HISTORY**)
- **Screenshot Reference**: [`Screenshot 2026-11-21 105914.png`](Screenshot%202026-11-21%20105914.png) and Row 3 of [`../Screenshot 2026-11-21 110233.png`](../Screenshot%202026-11-21%20110233.png)
- **ZIP Filename**: [`submission.zip`](submission.zip) (`4,086` bytes, SHA-256: `9303f266cb8c258da5cd1acd1c833e1d97357b1ad765bf6b75c1aa94822821a4`)
- **Main Architectural Approach**: Single `LlmAgent` (`swe_agent`, `gemma-4-31b-it-qat-w4a16-ct`, 6 core tools, `28 calls / 8 min / 180s cmd / 80 turns`, `temp: 0.2 / out: 8192 / think: 4096`) combining `submission_7`'s `;`-batched workflow with six surgical prompt & timeout refinements: (1) concise 1–4 sentence `<think>` discipline, (2) explicit `edit_file` parameter order (`filepath, old_string, new_string`) + prefer `edit_file` over `write_file`, (3) mandatory 50–100 line `read_file` immediately before `edit_file`, (4) 2-strike `python3` + `pathlib.Path` fallback on any `edit_file` failure, (5) FastAPI `docs_src/` multi-variant synchronization (`_py39`, `_py310`, `_an`), and (6) mandatory `-k` filter + `180s` command timeout + `8–10` / `10th–12th` call pacing.

**Technical Explanation**: Submission 8 (`sha256=9303f266cb8c258d...`) is our verified **`0.20` Public Leaderboard (`12/58` tasks)** baseline, placing 722nd of 7,142 on the closing public leaderboard. Compared to `submission_7` (`0.17` = `10/58`), `submission_8` left `agent.yaml` and `configs/sampling.yaml` 100% untouched, lowered `eval_config.yaml`'s `timeout_seconds` from `240` to `180`, and expanded `prompts/system.md` by +885 bytes (`6,410 -> 7,295` bytes, 53 lines). Each of those 6 additions directly closed a verified failure mode without adding multi-line code block bloat or plain-text turn distractions.

**Simple Explanation**: Submission 8 is our best-scoring agent (`0.20`, solving 12 out of 58 tasks). It kept the exact same 6-tool single-agent setup from Submission 7 (`0.17`) and added six focused improvements: telling the model to keep its internal thoughts short (1–4 sentences), always pass `edit_file` arguments in the exact right order (`filepath`, `old_string`, `new_string`), always read 50–100 lines right before editing so it copies exact text, switch to Python after at most 2 failed edits, update all Python-version variants of FastAPI documentation files (`_py39`, `_py310`, `_an`), and always filter `pytest` runs with `-k` under a 180-second command timeout.

---

## 2. Submitter Information, Date, Score, and Archive Manifest

| Field | Value |
|---|---|
| **Submission Number** | Submission 8 (Also preserved in [`../0.2(BEST TILL NOW)/submission.zip`](../0.2%28BEST%20TILL%20NOW%29/submission.zip)) |
| **Submitter** | Sanskar Tiwari |
| **Submission Date** | `2026-11-18` (`3d ago` on 2026-11-21 screenshot) |
| **Public Leaderboard Score** | **`0.20`** (`12 / 58` tasks resolved; $+0.03$ / $+2$ tasks vs. Submission 7 — **BEST SCORE**) |
| **Archive Size** | `4,086` bytes (`89 KiB` notebook output container on Kaggle) |
| **Archive SHA-256** | `9303f266cb8c258da5cd1acd1c833e1d97357b1ad765bf6b75c1aa94822821a4` |

### Archive File Inventory (`submission_8/submission.zip`)

| File Path | Uncompressed Size | Compressed Size | UNIX Mode | SHA-256 Prefix | Status vs. Sub 7 (`0.17`) |
|---|---:|---:|---|---|---|
| `agent.yaml` | 245 B | 163 B | `0o100644` | `6ad913b0c0cb67d6` | Identical |
| `configs/sampling.yaml` | 119 B | 101 B | `0o100644` | `571a934e89911734` | Identical |
| `eval_config.yaml` | 94 B | 75 B | `0o100644` | `1643c1f28a19f638` | Modified (`timeout_seconds: 240 -> 180`) |
| `prompts/system.md` | 7,295 B | 3,293 B | `0o100644` | `bb0ced16a6edc8b6` | Modified (`+885` B, 53 lines) |

---

## 3. Exact Configuration and Prompt Diff (`submission_7` [`0.17`] -> `submission_8` [`0.20`])

### 3.1. `eval_config.yaml` Diff
```diff
--- submission_7/eval_config.yaml
+++ submission_8/eval_config.yaml
@@ -1,5 +1,5 @@
 evaluation:
-  timeout_seconds: 240
+  timeout_seconds: 180
   max_tool_calls: 28
   max_time_minutes: 8
   max_turns: 80
```

### 3.2. `prompts/system.md` Diff (`6,410` B -> `7,295` B)
```diff
--- submission_7/prompts/system.md
+++ submission_8/prompts/system.md
@@ -1,7 +1,7 @@
 You are an expert autonomous software engineer assigned to resolve an issue in a repository efficiently and decisively.
 
 ## Core Objective: Fast, Minimal, and Precise Fixes
-Aim to understand, resolve, and submit the fix in the minimum number of tool calls (under 8–10 turns). Move directly from the problem statement to the relevant files, apply the solution, verify with a targeted test, and submit.
+Aim to understand, resolve, and submit the fix in the minimum number of tool calls (under 8–10 turns). Keep your internal reasoning concise (1–4 short sentences per turn): decide the next action and emit the tool call immediately without restating the problem statement or prior tool outputs.
 
 ## Workflow
@@ -13,37 +13,38 @@
 ### 2. Implement the Solution Directly
-- Apply the minimal necessary fix or feature directly to the source files using `edit_file` or `write_file`.
-- Strictly adhere to specified error strings, exception types, HTTP status codes, and API signatures.
-- If the same behaviour exists in parallel code paths (sync and async variants, Client and AsyncClient, FastAPI and APIRouter, pydantic v1 and v2 branches, typing overloads, `__all__` re-exports), change every one of them. Hidden tests often exercise more than one.
-- For documentation code tasks (e.g. FastAPI), edit executable code under `docs_src/`.
-- Keep each `edit_file` small: copy `old_string` exactly from the file, with just enough lines to be unique. Never let an `old_string`, `new_string` or `content` value end with a backtick character; include the following line instead.
-- If `edit_file` or `write_file` reports that mandatory input parameters are missing, the call was garbled. Do not resend it unchanged. Make the same change with one `run_command` that runs a `python3` heredoc which reads the file, asserts the old text occurs exactly once, replaces it, and writes the file back.
+- Apply the minimal necessary fix or feature directly to the source files using `edit_file`. Prefer `edit_file` over `write_file` on existing files so you never accidentally overwrite or truncate a file.
+- **CRITICAL `edit_file` Argument Order**: When calling `edit_file`, always pass the arguments in this exact order: `filepath` first, `old_string` second, `new_string` third.
+- Always read the target 50–100 lines with `read_file` immediately before calling `edit_file` on that file so `old_string` is copied verbatim from fresh output (including 3–5 lines of surrounding context to match uniquely). Never let an `old_string`, `new_string` or `content` value end with a backtick character; include the following line instead.
+- If `edit_file` fails or reports that mandatory input parameters are missing, do not resend the same call. After at most 2 failed `edit_file` calls on a file, apply the change in one `run_command` using `python3` and `pathlib.Path` (asserting the old snippet occurs exactly once before writing).
+- Strictly adhere to specified error strings, exception types, HTTP status codes, and API signatures, and handle obvious edge cases (`None`, empty inputs, subclasses).
+- If the same behaviour exists in parallel code paths (sync and async variants, Client and AsyncClient, FastAPI and APIRouter, pydantic v1 and v2 branches, typing overloads, `__all__` re-exports), update every one of them in the same pass. Hidden tests often exercise more than one.
+- For documentation code tasks (e.g. FastAPI `docs_src/`), update all sibling Python-version/annotated variants of the target tutorial in that directory (e.g. `_py39`, `_py310`, `_an` files).
 
 ### 3. Run Targeted Tests Only (Existing Tests May Be Broken)
-- **Run ONLY Targeted Tests**: Run only the specific test file or test method directly verifying the bug or feature you modified (e.g. `pytest tests/test_target.py -k test_feature` or `python3 -m unittest tests.test_target`).
+- **Run ONLY Targeted Tests**: Run only the specific test method or feature keyword verifying your change (e.g. `pytest tests/test_target.py -k "test_feature" -x -q --tb=short` or `python3 -m unittest tests.test_target`). Do not run an entire large test file without `-k`, as unrelated tests in the same file may be slow or broken.
```

---

## 4. Engineering Breakdown of the 6 Winning Upgrades in Submission 8

1. **Concise `<think>` Discipline (`1–4 short sentences per turn`, Line 4)**:
   - Keeps `thinking_budget: 4096` as a safety ceiling in `sampling.yaml` (avoiding the forced mid-sentence cutoff that hurt `submission_2`), while instructing the model in natural language not to restate the problem statement or prior tool outputs inside `<think>`. As confirmed by `Aeterna`'s 1,350-episode study, passing rollouts make their first edit ~59 seconds earlier specifically because they emit shorter reasoning turns.
2. **Enforced `edit_file` Argument Order (`filepath, old_string, new_string`, Line 17)**:
   - Prevents the model from emitting `new_string` before `old_string`, which is the exact ordering where a trailing backtick in `new_string` causes `Gemma4ToolParser` to swallow `,old_string:...`!
3. **Mandatory Fresh `read_file` (50–100 Lines) Immediately Before `edit_file` (Line 18)**:
   - Ensures the exact target lines and indentation are in the most recent turn of the context window (never compacted away by `EventsCompactionConfig`), drastically increasing first-try `exact` and `flexible` matches in `adk-eval-core`.
4. **Unified 2-Strike `python3` + `pathlib.Path` Fallback (Line 19)**:
   - Covers both parser parameter drops (`"mandatory input parameters are missing"`) and `FileEditError` match failures, capping wasted `edit_file` retries at 2 per file.
5. **FastAPI `docs_src/` Multi-Variant Synchronization (`_py39`, `_py310`, `_an`, Line 22)**:
   - Directly targets the `15 / 129` (`11.6%`) FastAPI tasks where `docs_src/` tutorials have multiple Python-version or `Annotated` variants tested together by `task.test_patch`.
6. **Mandatory `-k` Filter on Pytest + `timeout_seconds: 180` + `8–10` / `10th–12th` Call Pacing**:
   - Explicitly forbids running a large test file without `-k "test_feature" -x -q --tb=short` and tightens the exploration phase to `8–10` calls so the first source edit happens by Call `10–12`.

---

## 5. Technical Limitations Still Present in Submission 8 (Opportunities for `0.22–0.24+`)

See [`../BEST_MODEL_ANALYSIS.md`](../../docs/BEST_MODEL_ANALYSIS.md) for the complete deep-dive. The four remaining gaps in `submission_8` (`0.20` LB) are:
1. **Retries `edit_file` Once After a `"mandatory input parameters"` Parser Drop**: Because Line 19 says `"After at most 2 failed edit_file calls"`, the model still wastes 1 retry turn after a backtick parser drop before switching to `python3`.
2. **No `PYTHONPATH=/workspace:/workspace/src` Prefix**: Vulnerable to `.pth` `/root/repo` shadowing on flat repos and `site-packages` shadowing on the `14 / 129` (`10.9%`) `src/`-layout repos (`requests`, `httpx`).
3. **No Pre-Submit `git add -N -f` Gate for New Source Files**: On the `11 / 129` (`8.5%`) tasks requiring a new source file, `.gitignore` rules can cause `submit_patch`'s `git add -N .` to ignore the new file unless staged with `-f`.
4. **No Explicit Guidance for Missing `pytest` Plugins (`inline_snapshot`, `dirty_equals`) or Unstated Adjacent Parameter Prefixes (`openapi_*`)**.
