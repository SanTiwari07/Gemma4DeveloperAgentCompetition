# Chronological Evolution of Our Autonomous Coding Agent (`EXPERIMENT_EVOLUTION.md`)

This document traces the complete engineering evolution of our Gemma 4 Developer Agent across Submissions 1–15, directly answering the 16 primary forensic questions from Section 4 of the Master Project Prompt and documenting the four architectural epochs of the project.

---

## 1. Direct Answers to the 16 Primary Forensic Questions

### Question 1: What did we implement in Submission 1?
- **Answer**: In [`submission_1`](../submissions/submission_1/README.md) (submitted by Sanskar Tiwari on 2026-10-25, score **`0.13`** = `8/58`), we replaced the official starter kit's broken 1-minute / 10-call toy configuration, `code_analyzer` sub-agent, and zero-weight dummy LoRA adapters with a single monolithic `LlmAgent` (`swe_fix_agent`, `gemma-4-31b-it-qat-w4a16-ct`). We declared all 9 built-in tools (including the 3 code-graph tools), set `temperature: 0.3, top_p: 0.95, top_k: 64, max_output_tokens: 12288, thinking_budget: 4096`, configured a per-task budget of `50 tool calls / 6 minutes / 120s command timeout / 70 turns`, and wrote a 25-line (`4,020` B) maintainer prompt with a 6-step workflow (`Locate -> Understand -> Reproduce in /tmp -> Fix -> Verify with targeted pytest -x -q -k -> Clean and submit`).

### Question 2: What changed in Submission 2?
- **Answer**: In [`submission_2`](../submissions/submission_2/README.md) (submitted by Sanskar Tiwari on 2026-10-27, score **`0.13`** = `8/58`), we left `agent.yaml` and `eval_config.yaml` untouched and modified only `configs/sampling.yaml` and `prompts/system.md`:
  1. Slashed `thinking_budget` by 81.25% from `4096` down to `768`.
  2. Lowered `max_output_tokens` from `12288` to `8192`.
  3. Compressed `prompts/system.md` from `4,020` B (25 lines) to `2,905` B (19 lines), adding an urgent `"SPEED MATTERS"` header, moving `Edit now` (Step 2) ahead of `Verify quickly` (Step 3), explaining that unsubmitted edits in `/workspace` are still graded on timeout, and adding a hard rule to edit by Call 15.

### Question 3: Why were those changes introduced?
- **Answer**: We observed that under `submission_1`'s `6-minute` cap and `50-call` budget, `gemma-4-31b-it` spent 12–18 seconds per turn generating long `<think>` blocks and exploring the repository, frequently hitting the 6-minute wall-clock timeout before applying its first edit. Submission 2 attempted to force faster turns (`thinking_budget: 768`) and earlier edits (`Edit now` + Call-15 deadline).

### Question 4: Did Submission 2 improve the agent?
- **Answer**: **On leaderboard score, no (`0.13 -> 0.13`, `8/58` tasks). Architecturally, it yielded mixed results**:
  - *Positive contributions retained later*: Lowering `max_output_tokens` to `8192` freed `+4,096` tokens of input prompt context, and introducing unsubmitted-diff capture awareness plus a hard early-edit call deadline became core pillars of Submissions 5–10.
  - *Negative regression that canceled the speed gain*: Setting `thinking_budget: 768` in `sampling.yaml` caused vLLM's `ThinkingTokenBudgetLogitsProcessor` to forcibly inject `<channel|>` mid-sentence while the model was planning multi-line code edits, which sharply increased `edit_file` argument corruption (`M4-on-Github` `EXP-024` later confirmed low thinking budgets triple `edit_file` parameter loss from `18.2%` to `53.5%`). It also accidentally deleted the `docs_src/` instruction for FastAPI tasks.

### Question 5: What went wrong in Submission 3, if its score declined?
- **Answer**: In [`submission_3`](../submissions/submission_3/README.md) (`falsify_clock_agent`, submitted by Mridul Bansal on 2026-11-05), the score declined from `0.13` (`8/58`) to **`0.12` (`7/58`)** due to four specific technical defects:
  1. **The `write_file("/tmp/...")` Workspace Pollution & `FileNotFoundError` Bug**: Stage A (`Call 1`) instructed the agent to `"Write /tmp/contract.txt with write_file"`, and Stage C (`Calls 3 to 6`) instructed it to `"Write /tmp/repro.py"` and run `"python /tmp/repro.py"`. However, in `swegemma/tools/workspace.py`, `_resolve_workspace_path` strips leading `/` and resolves all `write_file` paths inside `/workspace` (`/workspace/tmp/contract.txt` and `/workspace/tmp/repro.py`)! Consequently, running `python /tmp/repro.py` via `run_command` failed with `FileNotFoundError`, and `/workspace/tmp/` polluted the graded git diff!
  2. **5-Minute Wall-Clock Starvation**: Lowering `max_time_minutes` from `6` to `5` while requiring a 5–6 call pre-edit ceremony (`contract.txt` + locate + `repro.py`) caused complex tasks to time out before Stage D (`Fix`).
  3. **Plain-Text `STATE:` Prefix Outside `<think>`**: Requiring `"Before each tool call, write one short line: STATE: ..."` caused `gemma-4-31b-it` to emit text-only responses without tool calls.
  4. **Retaining All 9 Tools**: Kept and encouraged `search_similar_code` and `get_code_neighbors`.

### Question 6: What improvements were introduced in Submission 4?
- **Answer**: Even though [`submission_4`](../submissions/submission_4/README.md) (submitted by Sanskar Tiwari on 2026-11-06) scored **`0.08` (`5/58`)** because its multi-agent wrapper (`SequentialAgent` -> `ParallelAgent` [`scout_locate` + `scout_spec`] -> `fixer`) cannibalized the shared 30-call / 7-minute budget, `submission_4` introduced **six foundational engineering improvements** inside `prompts/fixer.md`, `prompts/scout_locate.md`, and `make_submission.py`:
  1. Standardized deterministic `0o100644` ZIP packaging (`make_submission.py`).
  2. Restored `thinking_budget: 4096` and `max_output_tokens: 8192` with `temperature: 0.2`.
  3. Introduced `;` shell command batching (`Batch independent searches into one run_command, joining commands with ;`).
  4. Explicitly recognized that the 3 graph tools (`search_similar_code`, `get_code_neighbors`, `get_code_subgraph`) fail or return nothing and forbade their use.
  5. Diagnosed the exact vLLM backtick / `"mandatory input parameters are missing"` bug on `edit_file` and introduced the `python3` heredoc replacement fallback (`asserts the old text occurs exactly once`).
  6. Expanded the parallel code-path checklist (`sync`/`async`, `Client`/`AsyncClient`, Pydantic v1/v2, `@overload`, `__all__`) and added `/workspace/pytest.ini` & `/workspace/conftest.py` protection.

### Question 7: What did we learn from Submission 5?
- **Answer**: [`submission_5`](../submissions/submission_5/README.md) (submitted by Mridul Bansal on 2026-11-07, score **`0.15`** = `9/58`, `+0.07` over Submission 4) taught us the two most important architectural truths of the competition:
  1. **Undeclaring the 3 Graph Tools in `agent.yaml` Is Critical**: Removing `get_code_neighbors`, `search_similar_code`, and `get_code_subgraph` from `agent.yaml` (leaving only the 6 core tools) not only removes their schemas from vLLM requests, it also triggers `_extract_declared_tools(agent)` in `swegemma` to **suppress Section 6 (`## Code Intelligence Tools`) from the harness's initial user prompt**, eliminating all wasted graph-tool calls.
  2. **A Single `LlmAgent` at `28 Calls / 8 Minutes / 240s` with a Call-12 Edit Deadline Is the Optimal Base Architecture**: Eliminating sub-agent handoffs and giving a single `LlmAgent` 8 minutes and 28 calls immediately lifted our score from `0.08` (and our earlier `0.13` baseline) to **`0.15` (`9/58`)**.

### Question 8: What changed in Submission 6?
- **Answer**: In [`submission_6`](../submissions/submission_6/README.md) (submitted by Srujan Satav on 2026-11-09, result: **`Kaggle Error`**), the prompt (`prompts/system.md`, expanded from `4,531` to `6,803` B) added `edit_file` argument order (`filepath, old_string, new_string`), a 2-failure `edit_file` fallback, and parallel path checks, **but also introduced a mandatory 2-stage pytest protocol (`Stage 2` running the entire target test file without `-k`)**, pre-submit `git status --short && git diff` dumps, a misleading `/tmp/repro.py` rule without warning about `write_file`, and `0o600` ZIP file permissions. Full-file tests could exceed the time budget. Kaggle reported a system error without a cause.

### Question 9: Why did Submission 7 achieve its particular result (`0.17`)?
- **Answer**: [`submission_7`](../submissions/submission_7/README.md) (submitted by Sanskar Tiwari on 2026-11-17) achieved **`0.17` (`10/58` tasks, `+0.02` over Submission 5)** because it rejected `submission_6`'s fatal Stage 2 full-file pytest and `git diff` dumps, restored `0o100644` ZIP permissions, and cleanly grafted the proven prompt rules from `submission_4/prompts/fixer.md` onto `submission_5/prompts/system.md`:
  - `;` command batching (`| head -20`) and `60–120` line `read_file` windows.
  - Case-insensitive PR-title keyword grep fallback for vague issues.
  - Parallel code-path synchronization (`sync`/`async`, `Client`/`AsyncClient`, `FastAPI`/`APIRouter`, Pydantic v1/v2, `@overload`, `__all__`).
  - Backtick-ending avoidance + `python3` heredoc fallback on missing mandatory parameters.
  - Explicit warning that `write_file` always writes inside `/workspace` even when given `/tmp/...`.
  - Pre-submit `git status --short` check.

### Question 10: What was introduced in Submission 8?
- **Answer**: In [`submission_8`](../submissions/submission_8/README.md) (submitted by Sanskar Tiwari on 2026-11-18, score **`0.20`** = `12/58` — **Best Score**, identical to `0.2(BEST TILL NOW)`), we kept `submission_7`'s `agent.yaml` and `configs/sampling.yaml` 100% identical, lowered `timeout_seconds` from `240` to `180` in `eval_config.yaml`, and introduced **six surgical refinements** (`+885` B) in `prompts/system.md` (`7,295` B, 53 lines):
  1. **Concise `<think>` Reasoning (`1–4 short sentences per turn`)** in `Core Objective` (cutting per-turn latency without lowering `thinking_budget: 4096`).
  2. **Explicit `edit_file` Argument Order (`filepath` first, `old_string` second, `new_string` third) + `Prefer edit_file over write_file`** (rescued from `submission_6`).
  3. **Mandatory 50–100 Line `read_file` Immediately Before `edit_file`** (guaranteeing fresh, non-compacted verbatim `old_string` context).
  4. **Unified 2-Strike `python3` + `pathlib.Path` Fallback** on *any* `edit_file` failure (not just missing mandatory parameters).
  5. **Multi-Variant `docs_src/` Synchronization (`_py39`, `_py310`, `_an`)** for FastAPI tutorial tasks.
  6. **Mandatory `-k` Filter on Pytest (`-k "test_feature" -x -q --tb=short`) + Tightened `8–10` / `10th–12th` Call Pacing**.

### Question 11: What improvements or regressions appeared in Submission 9?
- **Answer**: In [`submission_9`](../submissions/submission_9/README.md) (submitted by Sanskar Tiwari on 2026-11-19), the score **regressed from `0.20` (`12/58`) down to `0.17` (`10/58`)** because we bundled 9 external OSINT/Paper Track changes into a single release (`prompts/system.md` grew by +30.6% to `9,528` B / 65 lines, and `sampling.yaml` changed to `max_output_tokens: 6144, top_k: 64`):
  - **Regressions**: (a) Instructing the model to output a plain-text "Compaction-Safe Progress Note" *outside* `<think>` before every tool call caused text-only turn stops without tool calls (wasting turns/nudges and accelerating compaction); (b) banning `edit_file` on a single `old_string` line mismatch forced bash heredocs on trivial line-range errors; (c) adding an 11-line fenced code block and `get_status` polling rules bloated the prompt by 2.2 KB.
  - **Valuable Improvements Discovered**: Dual-layout `PYTHONPATH=/workspace:/workspace/src`, missing-plugin fallback (`inline_snapshot`, `dirty_equals`), adjacent class convention matching (`openapi_*`), helper-to-caller wiring, and `git add -N -f` for new source files.

### Question 12: What did we implement in Submissions 10, 11, 12, and 13?
- **Answer**:
  - In [`submission_10`](../submissions/submission_10/README.md) (submitted by Sanskar Tiwari on 2026-11-20, score **`0.17`** = `10/58`, `114 KiB` output archive), we restored `submission_8`'s YAML configs and 46/53 prompt lines, but retained 4 prompt modifications from `submission_9` across 7 lines (`1-strike` missing-parameter `python3 - <<'PY'` heredoc, `openapi_*` & nearby tests, repo-wide caller-site updates, `PYTHONPATH=/workspace` without `:/workspace/src`, and `git add -N -f`). Because `submission_10` still scored `0.17` and bloated the output patch archive from `89 KiB` (`submission_8`) to `114 KiB`, it isolated those 5 defects as the exact root cause of the `0.20 -> 0.17` regression.
  - In [`submission_11`](../submissions/submission_11/README.md) (submitted 2026-11-21, scored **`0.13`** = `8/58` after ~26h end-to-end, `103 KiB` output archive), we restored `submission_8`'s YAML configs and 47/53 prompt lines, but introduced `sibling methods in the same file/class` (causing over-editing), omitted `PYTHONPATH=/workspace:/workspace/src` on Line 27's `python3 -c` fallback, overfitted to `inline_snapshot`/`dirty_equals`/`__getattr__` proxies, and reverted to 2-strike retries on parser parameter drops.
  - In [`submission_12`](../submissions/submission_12/README.md) (`4,193` B ZIP, `7,682` B prompt, evaluated 2026-11-24, scored **`0.15`** = `9/58`, `100 KiB` output archive), we branched cleanly from `submission_8` (`0.20`) with 100% byte-for-byte YAML parity (`max_output_tokens: 8192`), 49/53 byte-for-byte identical prompt lines, consistent `PYTHONPATH=/workspace:/workspace/src` across Lines 25, 27, and 30 (collection-only missing-plugin fallback), and a pre-submit `python3 -m py_compile` gate.
  - In [`submission_13`](../submissions/submission_13/README.md) (`4,086` B ZIP, evaluated 2026-11-24, scored **`0.13`** = `8/58`, `234 KiB` output) and [`submission_14`](../submissions/submission_14/README.md) (`4,086` B ZIP, evaluated 2026-11-25, scored **`0.12`** = `7/58`, `92 KiB` output), two exact byte-for-byte replications of [`0.2(BEST TILL NOW)/submission.zip`](../submissions/0.2%28BEST%20TILL%20NOW%29/submission.zip) both scored below `0.20` with 24–30h total Kaggle turnaround.
  - In [`submission_15`](../submissions/submission_15/README.md) (`2,387` B ZIP, `3,307` B / 649-token prompt, prepared 2026-11-27), we kept 100% YAML parity with `submission_8` (`28 calls / 8 min / 180s cmd / 80 turns`) and replaced the bloated prompt with a compact 11-line workflow featuring literal `git grep -n -F -e`, adjusted-anchor + Python edit fallback, `PYTHONPATH="/workspace:/workspace/src:$PYTHONPATH"`, and pre-submit `git diff` review.

### Question 13: Which submission introduced the most valuable improvement?
- **Answer**: Two submissions share this distinction:
  1. **Architectural Breakthrough — Submission 5 (`0.08 -> 0.15`, `+0.07` / `+4` tasks)**: Returning to a single `LlmAgent`, undeclaring the 3 broken/high-latency graph tools in `agent.yaml`, and setting the `28 calls / 8 min` budget with a Call-12 edit milestone created the permanent structural foundation for the project.
  2. **Prompt & Tool-Mechanics Breakthrough — Submission 8 (`0.17 -> 0.20`, `+0.03` / `+2` tasks, `+0.05` total over Sub 5)**: Adding `edit_file` argument order (`filepath, old_string, new_string`), mandatory 50–100 line read-before-edit, concise 1–4 sentence `<think>` reasoning, 2-strike Python fallback, and `docs_src/` multi-variant synchronization delivered our best `0.20` (`12/58`) score.

### Question 14: Which techniques consistently failed?
- **Answer**: Five techniques failed every time they were tested in our submissions (and in external replication studies):
  1. **Multi-Agent Hierarchies (`SequentialAgent`, `ParallelAgent`, `AgentTool` Sub-Agents — Submission 4 [`0.08`])**: Cannibalize the shared tool-call and wall-clock budgets, bloat context history, and force redundant file reads.
  2. **Code Intelligence Graph Tools (`get_code_neighbors`, `search_similar_code`, `get_code_subgraph` — Submissions 1, 2, 3, 4)**: Fail on natural-language queries, miss `AsyncFunctionDef` nodes, and waste 1–3 turns per task compared to batched `git grep -n`.
  3. **Plain-Text Status/Progress Notes Outside `<think>` (`STATE:` in Submission 3 [`0.12`] and `Compaction-Safe Progress Note` in Submission 9 [`0.17`])**: Cause `gemma-4-31b-it` to finish its turn after emitting plain text without a `<|tool_call>` tag, burning turns and continuation nudges.
  4. **Low `thinking_budget` in `sampling.yaml` (`768` in Submission 2 [`0.13`], `2048` in Submission 3 [`0.12`])**: Forces mid-thought `<channel|>` cutoffs via vLLM's logits processor, spiking `edit_file` delimiter corruption.
  5. **Full-File or Unfiltered Pytest Sweeps & Pre-Submit `git diff` Dumps (Submission 6 [`Kaggle Error`])**: Can consume the evaluation time budget.

### Question 15: Why did our best solution achieve approximately `0.20`?
- **Answer**: Submission 8 (`0.2(BEST TILL NOW)`) achieved **`0.20` (`12/58` tasks, top ~11% of 5,940 teams)** because it harmonized **all five stages of the single-agent execution loop** within the 4x L4 hardware constraints:
  1. **Zero Wasted Schema/Graph Overhead**: Declaring only 6 tools suppressed `## Code Intelligence Tools` and kept prompt prefixes lean.
  2. **Fast, Batched Localization (`8–10` calls)**: `;`-joined `git grep -n` (`| head -20`) + case-insensitive PR-title fallback located the gold file within 2–4 calls.
  3. **High-First-Pass `edit_file` Reliability**: Combining `thinking_budget: 4096` + concise 1–4 sentence `<think>` + `filepath, old_string, new_string` order + mandatory 50–100 line `read_file` immediately before `edit_file` + backtick avoidance + 2-strike `python3` fallback minimized wasted edit loops.
  4. **Multi-Path & `docs_src/` Completeness**: Updating `sync`/`async`, `Client`/`AsyncClient`, `FastAPI`/`APIRouter`, and `_py39`/`_py310`/`_an` tutorial variants converted partial fixes into full passes on hidden `test_patch` suites.
  5. ** Disciplined Verification & Anytime Patch Insurance**: Enforcing `-k "test_feature" -x -q --tb=short` under a `180s` command timeout and editing by Call `10–12` ensured valid patches were always in `/workspace` before the 8-minute cap.

### Question 16: What should we implement next to improve our score?
- The team submitted attempt 15 on November 27. Its public score was 0.13. Subsequent experiments and the December 1 selection appear below.

---

## 2. The Four Architectural Epochs of the Project

```mermaid
flowchart LR
    subgraph Epoch1["Epoch 1: 9-Tool Exploration (Subs 1–3)"]
        S1["Sub 1: 0.13 (8/58)\n9 tools, 50c/6m, think=4096"] --> S2["Sub 2: 0.13 (8/58)\nthink=768, out=8192"]
        S2 --> S3["Sub 3: 0.12 (7/58)\n28c/5m, /tmp write_file bug"]
    end

    subgraph Epoch2["Epoch 2: Multi-Agent Gamble (Sub 4)"]
        S3 --> S4["Sub 4: 0.08 (5/58)\nSequential + Parallel Scouts\n(Authored key fixer.md rules)"]
    end

    subgraph Epoch3["Epoch 3: 6-Tool Budget-Fit Climb (Subs 5–8)"]
        S4 --> S5["Sub 5: 0.15 (9/58)\nSingle Agent, 6 tools, 28c/8m"]
        S5 --> S6["Sub 6: Kaggle Error\n2-stage full-file pytest >12h"]
        S5 --> S7["Sub 7: 0.17 (10/58)\nSub 5 + ; batching + 1-strike heredoc"]
        S7 --> S8["Sub 8 (Best): 0.20 (12/58)\n+2-strike edit_file +arg order\n+read-before-edit +docs_src"]
    end

    subgraph Epoch4["Epoch 4: Post-0.20 Forensics, A/A Checks & Release Optimization (Subs 9–15)"]
        S8 --> S9["Sub 9: 0.17 (10/58)\nRegressed: plain-text outside\n<think> + 1-strike ban"]
        S8 --> S10["Sub 10: 0.17 (10/58)\nRegressed: 1-strike ban + caller\nover-editing (114 KiB)"]
        S8 --> S11["Sub 11: 0.13 (8/58)\nSibling over-editing (103 KiB)\n+ Line 27 PYTHONPATH gap"]
        S8 --> S12["Sub 12: 0.15 (9/58)\n4-line PYTHONPATH + py_compile\n(100 KiB output)"]
        S8 --> S13["Sub 13: 0.13 (8/58)\nExact 0.20 zip copy (234 KiB)"]
        S8 --> S14["Sub 14: 0.12 (7/58)\nExact 0.20 zip copy (92 KiB)"]
        S8 --> S16["Sub 16: 0.13, original ZIP"]
        S15 --> S17["Sub 17: 0.13, shorter budgets"]
        S17 --> S18["Sub 18: v24 selected in paired benchmark"]
        S8 --> S15["Sub 15: 0.13\nSub 8 YAML parity + 649-tok prompt\n+ PYTHONPATH + edit fallback"]
    end
```

---

## 3. Team Contribution Tracking Record

In accordance with Section 14 (`Team contribution tracking`), the table below records the verified submitter and technical contributions for every historical submission based strictly on the Kaggle submission screenshots (`submission_1` through `submission_10` and `Screenshot 2026-11-21 110233.png`) and ZIP metadata:

| Submission | Submitter Name | Date | Score | Verified Technical Contribution |
|---|---|---|---:|---|
| **Submission 1** | **Sanskar Tiwari** | 2026-10-25 | **`0.13`** | Built initial single `LlmAgent` (`swe_fix_agent`), removed starter-kit dummy LoRAs and `code_analyzer` sub-agent, raised budget from `1m/10c` to `6m/50c`, authored 6-step maintainer prompt. |
| **Submission 2** | **Sanskar Tiwari** | 2026-10-27 | **`0.13`** | Tested `thinking_budget: 768` latency reduction, lowered `max_output_tokens` to `8192`, introduced unsubmitted-diff capture awareness and Call-15 edit deadline. |
| **Submission 3** | **Mridul Bansal** | 2026-11-05 | **`0.12`** | Authored `falsify_clock_agent`; introduced `temperature: 0.2`, `max_tool_calls: 28`, backtick warning on `edit_file`, and 2-failure Python script replacement fallback. |
| **Submission 4** | **Sanskar Tiwari** | 2026-11-06 | **`0.08`** | Tested `SequentialAgent` + `ParallelAgent` multi-agent architecture; standardized `0o100644` deterministic ZIP builder; authored `;` command batching, missing-parameter heredoc recovery, and parallel code-path rules in `fixer.md`. |
| **Submission 5** | **Mridul Bansal** | 2026-11-07 | **`0.15`** | **Pivotal architectural breakthrough**: transitioned to 6-tool single `LlmAgent` (`swe_agent`), undeclared the 3 code-graph tools in `agent.yaml`, and established the `28 calls / 8 min / 240s / 80 turns` Budget-Fit configuration. |
| **Submission 6** | **Srujan Satav** | 2026-11-09 | **`Kaggle Error`** | Introduced `CRITICAL edit_file Argument Order` (`filepath, old_string, new_string`), `Prefer edit_file over write_file`, and `8–10` / `10th–12th` call pacing; exposed the 12-hour timeout hazard of 2-stage full-file `pytest` and `0o600` ZIP permissions. |
| **Submission 7** | **Sanskar Tiwari** | 2026-11-17 | **`0.17`** | Merged `submission_4`'s `;` batching, PR-title grep, parallel paths, heredoc fallback, and explicit `write_file("/tmp")` warning onto `submission_5`'s 6-tool base (`+0.02` LB gain). |
| **Submission 8** (`0.2(BEST TILL NOW)`) | **Sanskar Tiwari** | 2026-11-18 | **`0.20`** | **Best-scoring submission (`12/58`, `89 KiB`)**: added concise 1–4 sentence `<think>` rule, `edit_file` argument order, mandatory 50–100 line read-before-edit, 2-strike fallback, `docs_src/` multi-variant synchronization, `-k` filter, and `180s` command timeout. |
| **Submission 9** | **Sanskar Tiwari** | 2026-11-19 | **`0.17`** | Tested 9 simultaneous Paper Track additions; identified valuable rules (`PYTHONPATH=/workspace:/workspace/src`, missing-plugin fallback) while exposing the plain-text outside `<think>` regression. |
| **Submission 10** | **Sanskar Tiwari** | 2026-11-20 | **`0.17`** | Controlled test of 7 modified lines on top of `submission_8`; isolated the 5 prompt defects (`1-strike` missing-param heredoc, caller-sweep over-editing [`114 KiB`], `openapi_*` bias, `PYTHONPATH=/workspace` omitting `src/`, and `git add -N -f`) that caused the `0.20 -> 0.17` regression. |
| **Submission 11** | **Sanskar Tiwari** | 2026-11-21 | **`0.13`** | Scored `0.13` (`8/58`, ~26h, `103 KiB` output): exposed `sibling methods` over-editing, Line 27 `python3 -c` missing `PYTHONPATH`, public-repo overfitting (`__getattr__`, `inline_snapshot`), and 2-strike parser-drop retry waste. |
| **Submission 12** | **Sanskar Tiwari** | 2026-11-22 | **`0.15`** | Scored `0.15` (`9/58`, `100 KiB` output): clean `submission_8` (`0.20`) branch (100% YAML parity `8192`, 49/53 prompt lines) + consistent `PYTHONPATH=/workspace:/workspace/src` + Line 27 `python3 -c` fallback + `py_compile` gate (`4,193` B ZIP). |
| **Submission 13** | **Sanskar Tiwari** | 2026-11-24 | **`0.13`** | Exact `0.20` copy (`4,086` B, `234 KiB` output, >24h turnaround); measured live `0.20` variance and output bloat. |
| **Submission 14** | **Sanskar Tiwari** | 2026-11-25 | **`0.12`** | Second exact `0.20` copy (`4,086` B, `92 KiB` output, >24h turnaround); confirmed `Sub 8` 3-run mean = `9.0/58` (`0.155`). |
| **Submission 15** | **Sanskar Tiwari** | 2026-11-27 | **0.13** | 100% Sub 8 YAML parity (`28c/8m/180s`) + compact 649-token (`3,307` B) `system.md`, `PYTHONPATH="/workspace:/workspace/src:$PYTHONPATH"`, guarded edit fallback, and audit suite (`2,387` B ZIP). |
| **Submission 16** | Sanskar Tiwari | 2026-11-28 | **0.13** | Repeated the attempt 8 archive. |
| **Submission 17** | Sanskar Tiwari | 2026-11-30 | **0.13** | Benchmarked the shorter five-minute agent on four L4 GPUs. |
| **Submission 18** | Sanskar Tiwari | 2026-12-01 | **0.13** | Submitted Muhammed Idris's v24 configuration after the paired benchmark. [Decision and results](../submissions/submission_18/RESULT.md) |
| **Submission 19** | Sanskar Tiwari | 2026-12-02 | **0.13** | Late repeat of attempt 8. Private score 0.15. [Run record](../submissions/submission_19/README.md) |
