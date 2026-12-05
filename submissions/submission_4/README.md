# Submission 4 Forensic Analysis (`submission_4`)

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 58048701 | 2026-11-06 06:34:30 | Succeeded | 0.08 | 0.10 | No |

Two parallel scouts fed a fixer. The agents shared one call budget and earned our lowest scored public result.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 58048701 on December 5, 2026. SHA-256 `01356f05b3f7e20bb339ef0b411ebd682860d9ea5320bf29f8d9b8b26877feb0`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

## 1. Submission Overview

- **Submission Number**: 4
- **Submitter Name**: Sanskar Tiwari
- **Submission Date**: 2026-11-06 (Kaggle UI relative timestamp on 2026-11-21: `15d ago`; deterministic ZIP member timestamps: `1980-01-01 00:00:00`)
- **Kaggle Description**: None (Multi-Agent Gamble: `SequentialAgent` + `ParallelAgent`)
- **Evaluation Score**: **`0.08`** (`5 / 58` tasks resolved on the 58-task public leaderboard; $\Delta = -0.04$ / $-2$ tasks vs. Submission 3's `0.12`, and $-0.05$ / $-3$ tasks vs. Submission 1 & 2's `0.13` — **Lowest score in project history**)
- **Screenshot Reference**: [`Screenshot 2026-11-21 105557.png`](Screenshot%202026-11-21%20105557.png) and Row 7 of [`../Screenshot 2026-11-21 110233.png`](../Screenshot%202026-11-21%20110233.png)
- **ZIP Filename**: [`submission.zip`](submission.zip) (`6,567` bytes across 11 files, SHA-256: `01356f05b3f7e20bb339ef0b411ebd682860d9ea5320bf29f8d9b8b26877feb0`)
- **Main Architectural Approach**: Multi-agent pipeline (`SequentialAgent` -> `ParallelAgent` [`scout_locate` + `scout_spec`] -> `fixer` `LlmAgent`) sharing a single `30 tool calls / 7 minutes / 240s` task budget.

**Technical Explanation**: Submission 4 was our only multi-agent architectural experiment. It configured a root `SequentialAgent` (`swe_pipeline`) that first invoked a `ParallelAgent` (`scouts`) running two read-only `LlmAgent` sub-agents concurrently (`scout_locate` to find target file/line locations and `scout_spec` to infer hidden test contracts and sibling code paths, each with `[run_command, read_file]` and `thinking_budget: 2048`), followed by a `fixer` `LlmAgent` (`thinking_budget: 4096`, `max_output_tokens: 8192`) to apply edits, run targeted tests, and call `submit_patch`. Despite introducing major prompt breakthroughs inside `prompts/fixer.md`, the multi-agent architecture collapsed on the leaderboard to **`0.08` (`5/58`)** because `SwegemmaContext` enforces a **shared** tool-call (`30`) and wall-clock (`7 min`) budget across all agents in the hierarchy, and both scouts' full tool outputs and thoughts were appended into the shared conversation history before `fixer` even began.

**Simple Explanation**: In Submission 4, we tested a team-of-agents architecture: two "scout" agents searched the codebase in parallel (one looking for the bug's location, the other looking for existing tests and rules), and then handed their reports to a "fixer" agent. This failed badly (dropping our score to `0.08`, or 5 out of 58 bugs) because all three agents had to share the same 7-minute timer and 30-action limit. By the time both scouts finished searching and writing their reports, half the time and actions were already gone, and the fixer agent still had to re-read the files itself before editing.

---

## 2. Submitter Information, Date, Score, and Archive Manifest

| Field | Value |
|---|---|
| **Submission Number** | Submission 4 |
| **Submitter** | Sanskar Tiwari |
| **Submission Date** | `2026-11-06` (`15d ago` on 2026-11-21 screenshot) |
| **Public Leaderboard Score** | **`0.08`** (`5 / 58` tasks resolved; $-0.04$ vs. Submission 3) |
| **Archive Size** | `6,567` bytes (`35 KiB` notebook output container on Kaggle) |
| **Archive SHA-256** | `01356f05b3f7e20bb339ef0b411ebd682860d9ea5320bf29f8d9b8b26877feb0` |

### Archive File Inventory (`submission_4/submission.zip` — 11 Files)

| File Path | Uncompressed Size | Compressed Size | UNIX Mode | SHA-256 Prefix | Role |
|---|---:|---:|---|---|---|
| `agent.yaml` | 215 B | 147 B | `0o100644` | `5fedfef96cbc4386` | Root `SequentialAgent` (`swe_pipeline`) |
| `scouts.yaml` | 192 B | 119 B | `0o100644` | `5576cad76b4cca31` | Stage 1 `ParallelAgent` (`scouts`) |
| `scout_locate.yaml` | 272 B | 182 B | `0o100644` | `9f7ae2edd696fecd` | Branch 1A `LlmAgent` (`[run_command, read_file]`) |
| `scout_spec.yaml` | 276 B | 186 B | `0o100644` | `2407f85fb7f4ce1a` | Branch 1B `LlmAgent` (`[run_command, read_file]`) |
| `fixer.yaml` | 384 B | 227 B | `0o100644` | `b189c56ffaf7b2e8` | Stage 2 `LlmAgent` (all 9 tools declared) |
| `configs/sampling.yaml` | 119 B | 101 B | `0o100644` | `571a934e89911734` | Fixer config (`temp: 0.2, out: 8192, think: 4096`) |
| `configs/scout_sampling.yaml` | 119 B | 100 B | `0o100644` | `c31b8d09d489b765` | Scout config (`temp: 0.2, out: 4096, think: 2048`) |
| `eval_config.yaml` | 94 B | 77 B | `0o100644` | `82253ab854b8fa13` | `240s cmd, 30 calls, 7 min, 80 turns` |
| `prompts/scout_locate.md` | 1,277 B | 717 B | `0o100644` | `3d96e26496cb55d2` | Locate scout prompt (`LOCATION / CAUSE / FIX`) |
| `prompts/scout_spec.md` | 1,842 B | 970 B | `0o100644` | `b034bebbb486f527` | Spec scout prompt (`TESTS / PATTERN / ALSO CHANGE / SPEC`) |
| `prompts/fixer.md` | 5,251 B | 2,509 B | `0o100644` | `1c1c4939173f978d` | Fixer prompt (adapted from `sample_submission`) |

---

## 3. Multi-Agent Architecture Diagram and Execution Flow

```mermaid
flowchart TD
    Root["agent.yaml: SequentialAgent (swe_pipeline)"] --> Stage1["scouts.yaml: ParallelAgent (scouts)"]
    Root --> Stage2["fixer.yaml: LlmAgent (fixer)\n9 tools, out=8192, think=4096"]
    Stage1 --> ScoutA["scout_locate.yaml: LlmAgent\ntools: [run_command, read_file]\nout=4096, think=2048 (<=3 calls)"]
    Stage1 --> ScoutB["scout_spec.yaml: LlmAgent\ntools: [run_command, read_file]\nout=4096, think=2048 (<=3 calls)"]
    ScoutA -->|"Appends tool calls + LOCATION/CAUSE/FIX to session"| Stage2
    ScoutB -->|"Appends tool calls + TESTS/PATTERN/ALSO CHANGE/SPEC to session"| Stage2
```

---

## 4. Root-Cause Analysis: Why Multi-Agent Orchestration Scored `0.08` (`5/58`)

1. **Shared Budget Depletion Before First Edit (`SwegemmaContext`)**:
   - In `swegemma`, `max_tool_calls: 30` and `max_time_minutes: 7` are enforced globally per task across all agents in the compiled tree.
   - `scout_locate` and `scout_spec` each ran up to 3 tool calls plus a final text synthesis turn (4 LLM turns per scout = 8 LLM turns total, consuming 6–8 tool calls and **2.5 to 3.8 minutes** of GPU generation time).
   - Worse, if the outer runner loop ever triggered a continuation nudge (because `submit_patch` was not called during the scouts phase or if `fixer` stopped without calling `submit_patch`), `SequentialAgent` re-entered from the top (`scouts`), which is why `prompts/scout_locate.md` Line 9 had to include a defensive hack: `"If the conversation already contains your final report, do not call any tool; reply only with the word Done"`—burning 2 more LLM turns per nudge!
2. **Mandatory Re-Reading by `fixer` (Zero Net Call Savings)**:
   - Even after `scout_locate` reported `LOCATION: path:line-range`, `fixer` could not safely call `edit_file` without seeing the exact verbatim indentation of `old_string`. Thus `prompts/fixer.md` Line 4 instructed `fixer`: `"confirm the exact code with at most two reads, then edit."` In effect, `fixer` repeated the exact `read_file` calls the scouts had just performed.
3. **Context Window Bloating & Early Turn-15 Compaction**:
   - Because Google ADK's `ParallelAgent` and `SequentialAgent` share the session event log (`include_contents: "default"`), `fixer` inherited all tool calls, `git grep` outputs, `read_file` outputs, and final reports from both scouts. This pushed the session past the 14,336-token compaction threshold (`EventsCompactionConfig`) almost immediately during `fixer`'s editing/testing loop.
4. **Contradictory Graph-Tool Configuration on `fixer.yaml`**:
   - `fixer.yaml` still declared `get_code_neighbors`, `search_similar_code`, and `get_code_subgraph` in its `tools:` list (causing the harness to inject `## Code Intelligence Tools` into the user prompt), while `prompts/fixer.md` Line 15 contradicted the user prompt by stating: `"Do not use search_similar_code, get_code_neighbors or get_code_subgraph: they only accept exact fully-qualified ids and usually return nothing."`

---

## 5. Crucial Silver Lining: What `submission_4` Contributed to Future Submissions

Even though the multi-agent wrapper (`SequentialAgent` + `ParallelAgent`) failed (`0.08`), `submission_4` was the **first submission to standardize `0o100644` deterministic ZIP packaging** (`make_submission.py`) and introduced **five high-value prompt engineering techniques** inside `prompts/fixer.md` and `prompts/scout_locate.md` that were later ported into our single-agent `submission_7` (`0.17`) and `submission_8` (`0.20`):

1. **Command Batching with `;` (`scout_locate.md` Line 5)**: `"Batch independent searches into one run_command, joining commands with ;"`
2. **Explicit Prohibition of Graph Tools (`fixer.md` Line 15)**: Recognized that the 3 graph tools return nothing or fail on partial names.
3. **Comprehensive Parallel Code-Path List (`fixer.md` Line 20)**: `"sync and async variants, Client and AsyncClient, pydantic v1 and v2 branches, typing overloads, __all__ re-exports"`.
4. **Specific Diagnosis of the Backtick / `"mandatory input parameters"` Parser Bug (`fixer.md` Lines 22–23)**:
   - `"Never let an old_string, new_string or content value end with a backtick character; include the following line instead."`
   - `"If edit_file or write_file reports that mandatory input parameters are missing, the call was garbled. Do not resend it unchanged. Make the same change with one run_command that runs a python3 heredoc which reads the file, asserts the old text occurs exactly once, replaces it, and writes the file back."`
5. **Protecting `/workspace/pytest.ini` and `/workspace/conftest.py` (`fixer.md` Line 44)**.

---

## 6. Final Verdict

- **Discard Permanently**: Multi-agent orchestration (`SequentialAgent`, `ParallelAgent`, `AgentTool` sub-agents). Confirmed both by our `0.08` score and by external Paper Track studies (`M4-on-Github` `EXP-032/051/061/064` and `Aeterna`).
- **Retain**: Deterministic `0o100644` ZIP packaging, `configs/sampling.yaml` (`temperature: 0.2`, `top_p: 0.95`, `max_output_tokens: 8192`, `thinking_budget: 4096`), and the 5 prompt breakthroughs in `prompts/fixer.md` once transplanted into a single `LlmAgent` with the 3 graph tools removed from `agent.yaml`.
