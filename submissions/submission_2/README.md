# Submission 2 Forensic Analysis (`submission_2`)

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 57685354 | 2026-10-27 01:48:00 | Succeeded | 0.13 | 0.06 | No |

We shortened the prompt and cut the thinking budget from 4,096 tokens to 768. The public score held steady while the private score fell to 0.06.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 57685354 on December 5, 2026. SHA-256 `9b775df0b86d2b832124b74ff279ef272dc385ab99b6cf0bd551fd87572f7ccd`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

## 1. Submission Overview

- **Submission Number**: 2
- **Submitter Name**: Sanskar Tiwari
- **Submission Date**: 2026-10-27 (ZIP member timestamps: `2026-10-27 07:14:22` on modified files; Kaggle UI relative timestamp on 2026-11-21: `25d ago`)
- **Kaggle Description**: `"Second Submission"`
- **Evaluation Score**: **`0.13`** (`8 / 58` tasks resolved on the 58-task public leaderboard; $\Delta = 0.00$ vs. Submission 1)
- **Screenshot Reference**: [`Screenshot 2026-11-21 105431.png`](Screenshot%202026-11-21%20105431.png) and Row 9 of [`../Screenshot 2026-11-21 110233.png`](../Screenshot%202026-11-21%20110233.png)
- **ZIP Filename**: [`submission.zip`](submission.zip) (`2,422` bytes, SHA-256: `9b775df0b86d2b832124b74ff279ef272dc385ab99b6cf0bd551fd87572f7ccd`)
- **Main Architectural Approach**: Single `LlmAgent` (`swe_fix_agent`, 9 tools, `6 min / 50 calls`) with an aggressive latency-reduction experiment: slashing `thinking_budget` from `4096` to `768`, lowering `max_output_tokens` from `12288` to `8192`, and compressing `prompts/system.md` from 6 steps (4,020 B) to a 4-step "Edit Early" workflow (2,905 B).

**Technical Explanation**: Submission 2 tested the hypothesis that `submission_1` (`0.13`) was primarily bottlenecked by per-turn reasoning latency within the 6-minute window. It reduced `thinking_config.thinking_budget` by 81.25% (`4096 -> 768`), lowered `max_output_tokens` (`12288 -> 8192`), moved source editing ahead of reproduction (`Step 2: Edit now` before `Step 3: Verify quickly`), and added a 15-call hard edit deadline. However, starving the 31B model of reasoning tokens (`768` cap) degraded root-cause localization and sharply increased `edit_file` tool-call syntax/delimiter errors, completely offsetting the speed gains and resulting in an identical **`0.13` (`8/58`)** score.

**Simple Explanation**: In Submission 2, we tried to make the agent much faster by cutting its "thinking time" per step to less than a fifth of what it had in Submission 1 (`768` tokens instead of `4,096`) and telling it to edit code right away before writing a test script. While the agent acted faster, cutting its thinking budget too low caused it to make more mistakes when formatting code edits and diagnosing bugs, so the score stayed flat at `0.13`.

---

## 2. Submitter Information, Date, Score, and Archive Manifest

| Field | Value |
|---|---|
| **Submission Number** | Submission 2 |
| **Submitter** | Sanskar Tiwari |
| **Timestamp (ZIP Metadata)** | `2026-10-27 07:14:22` (`agent.yaml` & `eval_config.yaml` unchanged from `2026-10-25`) |
| **Public Leaderboard Score** | **`0.13`** (`8 / 58` tasks resolved; $+0.00$ vs. Submission 1) |
| **Archive Size** | `2,422` bytes (`104 KiB` notebook output container on Kaggle) |
| **Archive SHA-256** | `9b775df0b86d2b832124b74ff279ef272dc385ab99b6cf0bd551fd87572f7ccd` |

### Archive File Inventory (`submission_2/submission.zip`)

| File Path | Uncompressed Size | Compressed Size | UNIX Mode | Timestamp | SHA-256 Prefix | Status vs. Sub 1 |
|---|---:|---:|---|---|---|---|
| `agent.yaml` | 430 B | 262 B | `0o100666` | `2026-10-25 18:52:58` | `8e63bf147c068bdc` | Identical |
| `configs/sampling.yaml` | 128 B | 107 B | `0o100666` | `2026-10-27 07:14:22` | `ce03b97b87341885` | Modified |
| `eval_config.yaml` | 94 B | 76 B | `0o100666` | `2026-10-25 18:54:06` | `22433cbe86a7c66c` | Identical |
| `prompts/system.md` | 2,905 B | 1,523 B | `0o100666` | `2026-10-27 07:14:22` | `9c8e82ee5b93c3c2` | Modified (`-1,115` B) |

---

## 3. Architecture Overview and Model Configuration

`agent.yaml` and `eval_config.yaml` are byte-for-byte identical to `submission_1` (`swe_fix_agent`, `gemma-4-31b-it-qat-w4a16-ct`, all 9 tools, `timeout_seconds: 120`, `max_tool_calls: 50`, `max_time_minutes: 6`, `max_turns: 70`).

### Exact Diff in `configs/sampling.yaml` (`submission_1` -> `submission_2`)

```diff
--- submission_1/configs/sampling.yaml
+++ submission_2/configs/sampling.yaml
@@ -1,7 +1,7 @@
 temperature: 0.3
 top_p: 0.95
 top_k: 64
-max_output_tokens: 12288
+max_output_tokens: 8192
 thinking_config:
-  thinking_budget: 4096
+  thinking_budget: 768
   include_thoughts: true
```

**Technical Analysis of `thinking_budget: 768` vs. `4096`**:
- When `thinking_budget: 768` is passed to vLLM (`ThinkingTokenBudgetLogitsProcessor`), the logits processor forces the closing `<channel|>` token as soon as the thought block reaches 768 tokens—often mid-sentence while the model is constructing the exact multi-line `old_string` and `new_string` payload for `edit_file`.
- Independent empirical validation on `dev-48` (`M4-on-Github` `EXP-024`) later proved that reducing `thinking_budget` from `4096` to low budgets (`256`–`768`) **triples `edit_file` mandatory-parameter parser failures (`18.2% -> 53.5%`, $p = 1.2 \times 10^{-10}$)** because truncated reasoning leaves the model unprepared to emit clean `<|"|>` delimiters.
- Conversely, lowering `max_output_tokens` from `12288` to `8192` was a positive change that expanded available prompt context before vLLM's 32,768 limit from `20,480` to `24,576` tokens, and `8192` was later retained in our `0.20` best-scoring solution (`submission_8`).

---

## 4. System Prompt Analysis and Diff (`prompts/system.md`)

```diff
--- submission_1/prompts/system.md
+++ submission_2/prompts/system.md
@@ -1,25 +1,19 @@
-You are an expert Python maintainer fixing one issue in a repository checked out at /workspace. Hidden tests, written by the project's maintainers for the real fix, decide whether you pass. Your job is to make the library behave the way the maintainers intended, with the smallest correct source change.
+You are an expert Python maintainer fixing one issue in a repository at /workspace. Hidden maintainer tests decide whether you pass, so make the library behave as the maintainers intended, with the smallest correct source change.
 
-The task text is often a pull-request description, not a clean bug report. It may be short, may only say "Fix #1234", or may include checklists and links you cannot open. Work out the intended behaviour from: the title and any code or error text in it, the code itself, the repo's existing tests and docs, and `git log`. Do not give up because the text is vague.
+SPEED MATTERS. You have only a few minutes per task and the model is slow. Every thought and every tool call costs time. Think in 1-3 short sentences, then act. Never restate the task or your earlier reasoning. Anything you have edited in /workspace is captured even if time runs out, so make your best-guess fix EARLY and refine it afterwards, rather than exploring until the clock ends.
 
-## Workflow
+The task text is often a pull-request description, short, or just "Fix #1234". Infer the intended behaviour from the title, any code or error text in it, the code itself, nearby tests, and `git log -3`.
 
-1. Locate (at most ~6 calls)...
+## Steps
+1. Locate (at most 4-5 calls). Take identifiers from the task text and run one command such as `grep -rn "name" <package_dir> | head -20`. Use `get_code_neighbors` or `search_similar_code` with a dotted symbol name if grep is not enough. Then `read_file` just the needed line range (about 60-100 lines around the code). Do not read whole files.
+2. Edit now. Fix the root cause in library source with `edit_file`, copying `old_string` exactly (with indentation) and just enough context to be unique...
+3. Verify quickly. Write a 5-15 line repro in /tmp (never in /workspace) and run it, or run only the one relevant existing test...
+4. Finish. `git status --short` must show only source files you meant to change; delete any scratch file you created in /workspace. Call `submit_patch`...
 
 ## Hard rules
-- Never edit or create tests, `conftest.py`, `pytest.ini`, `pyproject.toml`, `setup.cfg` or `tox.ini`: those changes are discarded. If a fix needs a dependency change, do it in source instead.
-- No network: do not run pip install. Everything needed is installed. Stay inside /workspace.
-- Do not reformat, rename or refactor code you do not need to touch.
-- Never end without a non-empty patch. If unsure, submit your best-reasoned minimal fix rather than nothing.
-- Docs-driven fastapi fixes sometimes live in `docs_src/`; edit it only if the task is about those examples.
-
-## Working with limits
-...
+- Never edit or create tests, `conftest.py`, `pytest.ini`, `pyproject.toml`, `setup.cfg` or `tox.ini`; those changes are discarded.
+- No network and no pip install; everything needed is installed. Stay inside /workspace.
+- Do not reformat or refactor code you do not need to touch.
+- Never end without a non-empty patch. If unsure, submit your best minimal fix rather than nothing.
+- If an `edit_file` fails, `read_file` the exact lines and retry; do not guess.
+- If you have used about 15 tool calls and have not edited anything yet, stop exploring and apply your best fix now.
```

### Key Prompt Engineering Changes
1. **Introduced "Anytime Patch Capture" Awareness (Line 3)**: Explicitly informed the agent that `"Anything you have edited in /workspace is captured even if time runs out, so make your best-guess fix EARLY and refine it afterwards"`. This leveraged `swegemma`'s automatic unsubmitted-patch recovery (`HARNESS_README.md` §8.1) and became a foundational pillar of all subsequent high-scoring submissions.
2. **Introduced Hard Call Deadline for First Edit (Line 19)**: Added `"If you have used about 15 tool calls and have not edited anything yet, stop exploring and apply your best fix now"` (later tightened to Call 12 in Submissions 5–10).
3. **Accidental Regression — Dropped `docs_src/` Rule**: In compressing the Hard Rules, `submission_2` deleted `submission_1`'s rule (`Docs-driven fastapi fixes sometimes live in docs_src/`), hurting localization on the 15/129 (`11.6%`) FastAPI tutorial tasks.

---

## 5. Tool Utilization, Subagents, LoRA, and Execution Strategy

- **Tools**: Still declared all 9 tools (including the 3 high-latency/broken graph tools `get_code_neighbors`, `search_similar_code`, `get_code_subgraph`).
- **Subagents & LoRA**: None.
- **Execution Strategy**: 4-step Locate -> Edit -> Verify -> Finish pipeline under a `6 min / 50 calls / 120s` budget.

---

## 6. What Improved, What Failed, and Final Verdict

### What Improved
- **`max_output_tokens: 8192`**: Reclaimed +4,096 tokens of prompt headroom over `submission_1` (`12288`).
- **Early-Edit & Unsubmitted-Diff Insurance Concept**: Recognized that the harness grades `/workspace` even on timeout and established a hard call threshold (`15` calls) for the first edit.
- **Concise Prompting (`Think in 1-3 short sentences`)**: Prompted concise reasoning rather than relying solely on hard token truncation.

### What Failed
- **`thinking_budget: 768` Was Too Restrictive**: Forced premature `<channel|>` cutoffs during complex code analysis and spiked `edit_file` argument corruption, neutralizing the latency savings.
- **Dropped `docs_src/` Guidance**: Removed the FastAPI `docs_src/` instruction.
- **Kept 9 Tools & 50-Call Budget**: Still advertised 50 calls and the 3 code-graph tools.

### Final Verdict
- **Retain**: `max_output_tokens: 8192`, concise thinking instructions in the prompt (`1–3` or `1–4` short sentences), and the hard early-edit call deadline (tightened to 12 calls).
- **Discard**: `thinking_budget: 768` (restore `4096` so the model never suffers forced mid-thought truncation during `edit_file` construction).
