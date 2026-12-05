# Submission 1 Forensic Analysis (`submission_1`)

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 57631482 | 2026-10-25 13:26:08 | Succeeded | 0.13 | 0.10 | No |

Nine tools and a six-minute limit established the first single-agent baseline.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 57631482 on December 5, 2026. SHA-256 `1ff226511621c623bc14ceee08e3d13890df2197f3218b41ab076537b49d3da2`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

## 1. Submission Overview

- **Submission Number**: 1
- **Submitter Name**: Sanskar Tiwari
- **Submission Date**: 2026-10-25 (ZIP member timestamps: `2026-10-25 18:52:58` to `18:54:06`; Kaggle UI relative timestamp on 2026-11-21: `1mo ago`)
- **Kaggle Description**: `"First submission :)"`
- **Evaluation Score**: **`0.13`** (`8 / 58` tasks resolved on the 58-task public leaderboard; $\lfloor 100 \times 8 / 58 \rfloor / 100 = 0.13$)
- **Screenshot Reference**: [`Screenshot 2026-11-21 105333.png`](Screenshot%202026-11-21%20105333.png) and Row 10 of [`../Screenshot 2026-11-21 110233.png`](../Screenshot%202026-11-21%20110233.png)
- **ZIP Filename**: [`submission.zip`](submission.zip) (`2,884` bytes, SHA-256: `1ff226511621c623bc14ceee08e3d13890df2197f3218b41ab076537b49d3da2`)
- **Main Architectural Approach**: Single `LlmAgent` (`swe_fix_agent`) powered by `gemma-4-31b-it-qat-w4a16-ct` with all 9 built-in `swegemma` tools enabled (including the 3 code-graph tools), no sub-agents, no LoRA adapters, a 6-minute / 50-call per-task budget, and a 25-line maintainer-style system prompt.

**Technical Explanation**: Submission 1 replaced the official starter kit's multi-agent/LoRA scaffolding (`swe_baseline_agent` + `code_analyzer` `AgentTool` + zero-initialized dummy `main_lora`/`tool_lora` adapters + 1-minute / 10-call toy budget) with a single monolithic `LlmAgent` declaring all 9 host tools (`run_command`, `read_file`, `edit_file`, `write_file`, `get_status`, `submit_patch`, `get_code_neighbors`, `search_similar_code`, `get_code_subgraph`), `temperature: 0.3`, `max_output_tokens: 12288`, `thinking_budget: 4096`, and a 6-minute / 50-tool-call evaluation budget.

**Simple Explanation**: This was our team's very first baseline entry. Instead of using the competition's broken sample config (which only gave the agent 1 minute per bug), we created a single AI coding agent with 6 minutes and 50 actions per bug, gave it access to all 9 competition tools, and wrote a clear 6-step guide telling it how to find, fix, test, and submit code changes. It solved 8 out of 58 test problems for a score of `0.13`.

---

## 2. Submitter Information, Date, Score, and Archive Manifest

| Field | Value |
|---|---|
| **Submission Number** | Submission 1 |
| **Submitter** | Sanskar Tiwari |
| **Timestamp (ZIP Metadata)** | `2026-10-25 18:52:58` – `18:54:06` |
| **Public Leaderboard Score** | **`0.13`** (`8 / 58` tasks resolved) |
| **Archive Size** | `2,884` bytes (`79 KiB` notebook output container on Kaggle) |
| **Archive SHA-256** | `1ff226511621c623bc14ceee08e3d13890df2197f3218b41ab076537b49d3da2` |

### Archive File Inventory (`submission_1/submission.zip`)

| File Path | Uncompressed Size | Compressed Size | UNIX Mode | Timestamp | SHA-256 Prefix |
|---|---:|---:|---|---|---|
| `agent.yaml` | 430 B | 262 B | `0o100666` | `2026-10-25 18:52:58` | `8e63bf147c068bdc` |
| `configs/sampling.yaml` | 130 B | 109 B | `0o100666` | `2026-10-25 18:52:58` | `4e7afd22fd6aa771` |
| `eval_config.yaml` | 94 B | 76 B | `0o100666` | `2026-10-25 18:54:06` | `22433cbe86a7c66c` |
| `prompts/system.md` | 4,020 B | 1,983 B | `0o100666` | `2026-10-25 18:53:00` | `71cb5606b125bcc7` |

---

## 3. Architecture Overview

**Technical Explanation**: The submission uses Google ADK's default `LlmAgent` class (`agent_class` omitted in `agent.yaml`, which `adk-submission`'s `SandboxedAgentConfig` resolves to `LlmAgent`). Unlike `gemma-4-developer-agent/sample_submission/agent.yaml`, which attached a `sub_agents/code_analyzer.yaml` `AgentTool` and two dummy LoRA adapters (`main_lora` and `tool_lora`), `submission_1` collapses the agent hierarchy into a single root agent (`swe_fix_agent`) that retains full conversational history across turns, managed by the harness's `EventsCompactionConfig(compaction_interval=15, overlap_size=2, token_threshold=14336, event_retention_size=5)`.

**Simple Explanation**: Rather than splitting the work between a manager agent and a helper agent, Submission 1 uses one single agent that reads the problem, searches the code, edits the files, and runs the tests in one continuous conversation.

```yaml
# submission_1/submission.zip :: agent.yaml
name: swe_fix_agent
description: Autonomous software engineer that fixes issues in Python repositories and submits a minimal patch.
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include prompts/system.md
tools:
  - run_command
  - read_file
  - edit_file
  - write_file
  - get_status
  - submit_patch
  - get_code_neighbors
  - search_similar_code
  - get_code_subgraph
generate_content_config: !include configs/sampling.yaml
```

---

## 4. Model Configuration and Sampling Parameters

```yaml
# submission_1/submission.zip :: configs/sampling.yaml
temperature: 0.3
top_p: 0.95
top_k: 64
max_output_tokens: 12288
thinking_config:
  thinking_budget: 4096
  include_thoughts: true
```

**Technical Explanation**:
- **Base Model**: `gemma-4-31b-it-qat-w4a16-ct` served on 4x NVIDIA L4 GPUs (`tensor_parallel_size=4`, `max_model_len=32768`).
- **Sampling (`temperature: 0.3`, `top_p: 0.95`, `top_k: 64`)**: Slightly higher temperature (`0.3`) than the starter kit (`0.2`), adding top-k truncation at `64`.
- **Output Ceiling (`max_output_tokens: 12288`)**: Because vLLM enforces `prompt_tokens + max_output_tokens <= 32768`, reserving `12,288` tokens for output restricted the maximum allowable input prompt context to `32,768 - 12,288 = 20,480` tokens. Any turn whose accumulated prompt history exceeded `20,480` tokens before compaction risked a `ContextWindowExceededError`.
- **Reasoning (`thinking_budget: 4096`, `include_thoughts: true`)**: Enables native `<|channel>thought...<channel|>` reasoning up to 4,096 tokens per turn via vLLM's `ThinkingTokenBudgetLogitsProcessor`, retaining `Part(thought=True)` in subsequent turns until stripped or compacted.

**Simple Explanation**: We used the largest allowed 31-billion-parameter Gemma 4 model. We allowed it up to 4,096 tokens (~3,000 words) of internal thinking per step and up to 12,288 tokens for its total response. However, reserving 12,288 tokens for the response left less room in the model's 32,768-token memory window for reading long code files.

---

## 5. System Prompt Analysis (`prompts/system.md`)

`prompts/system.md` is 4,020 bytes (25 lines) divided into four sections:
1. **Role & PR-Description Framing (Lines 1–3)**: Frames the agent as an expert Python maintainer and explicitly warns that task descriptions are often terse pull-request descriptions (`"Fix #1234"`) rather than clean bug reports, advising the agent to infer intended behavior from titles, code, tests, docs, and `git log`.
2. **6-Step Workflow (Lines 5–12)**:
   - `1. Locate (at most ~6 calls)`: Extract identifiers and search with `grep -rn "name" <pkg_dir> | head -20` or `search_similar_code` / `get_code_neighbors`, then `read_file` line ranges.
   - `2. Understand before editing`: Read the whole function and its callers; find existing tests (`grep -rln "name" tests | head`).
   - `3. Reproduce when cheap`: Put a 5–15 line script in `/tmp/repro.py` and run `cd /workspace && python /tmp/repro.py`.
   - `4. Fix at the root cause in library source, not in tests`: Handle `None`/empty values, subclasses, sync/async paths, and both Pydantic code paths in FastAPI.
   - `5. Verify`: Rerun `/tmp/repro.py`, then run targeted `python -m pytest tests/test_x.py -x -q -k name`.
   - `6. Clean and submit`: Check `git status --short`, delete scratch files in `/workspace`, call `submit_patch`, and verify `patch_size > 0`.
3. **Hard Rules (Lines 14–19)**: Forbids editing tests or runner config files (`conftest.py`, `pytest.ini`, `pyproject.toml`, `setup.cfg`, `tox.ini`), forbids `pip install`, forbids refactoring unrelated code, requires a non-empty patch, and notes that FastAPI docs fixes live in `docs_src/`.
4. **Working with Limits (Lines 21–25)**: Advises spending the first third locating, middle third implementing, and final calls verifying; thinking briefly; making small incremental `edit_file` calls; and re-reading lines when `edit_file` fails.

---

## 6. Subagent Architecture, Skills, and Custom Tools

- **Subagents**: None. Removed `sub_agents/code_analyzer.yaml` from the starter kit.
- **Skills**: None (`skills/` directory omitted).
- **LoRA Adapters**: None (`adapters/` directory omitted; removed the starter kit's no-op `main_lora` and `tool_lora` adapters).

---

## 7. Tool Utilization and Code Graph Utilization

- **Declared Tools (9/9)**: `run_command`, `read_file`, `edit_file`, `write_file`, `get_status`, `submit_patch`, `get_code_neighbors`, `search_similar_code`, `get_code_subgraph`.
- **Code Graph Utilization Flaw**:
  - Because `get_code_neighbors`, `search_similar_code`, and `get_code_subgraph` were declared in `agent.yaml` and encouraged in `prompts/system.md` Step 1 (`or search_similar_code / get_code_neighbors`), the harness also injected Section 6 (`## Code Intelligence Tools`) into the initial user prompt.
  - In practice, `search_similar_code` only matches precomputed symbol keys in `.npz` files (or falls back to crude token overlap) and frequently returns unhelpful snippets or errors when given natural-language queries, while `get_code_neighbors` misses `AsyncFunctionDef` nodes due to an AST builder bug in `swegemma` (affecting 158 async functions across `fastapi` and `httpx`). Every call to these graph tools wasted 1–3 turns of the agent's budget.
- **Missing `write_file("/tmp/...")` Warning**: Step 3 told the agent to `"Put scratch scripts in /tmp (never in /workspace), for example cd /workspace && python /tmp/repro.py"`, without warning that calling `write_file(filepath="/tmp/repro.py")` strips the leading `/` and writes to `/workspace/tmp/repro.py`!

---

## 8. Repository Navigation, Debugging, Patch Generation, and Testing Strategy

- **Repository Navigation**: `grep -rn "name" <pkg_dir> | head -20` via `run_command` (sequentially, without `;` batching) plus `read_file` with line ranges.
- **Debugging Methodology**: Reproduce via `/tmp/repro.py` (5–15 lines) before editing, plus inspecting `git log`.
- **Patch Generation**: `edit_file` with exact `old_string` copying; no fallback to Python when `Gemma4ToolParser` drops `old_string` on backtick-containing code, and no instruction on `edit_file` parameter order (`filepath, old_string, new_string`).
- **Testing & Validation**: Targeted `python -m pytest tests/test_x.py -x -q -k name` without `PYTHONPATH=/workspace` prefix.

---

## 9. Execution Efficiency and Budget Management (`eval_config.yaml`)

```yaml
# submission_1/submission.zip :: eval_config.yaml
evaluation:
  timeout_seconds: 120
  max_tool_calls: 50
  max_time_minutes: 6
  max_turns: 70
```

- **Mismatch Between `max_tool_calls: 50` and `max_time_minutes: 6`**: On 4x L4 GPUs, each `gemma-4-31b-it` turn with `thinking_budget: 4096` takes ~12–18 seconds. In a 6-minute (360-second) window, the model can only execute ~20–25 tool calls before hitting the 6-minute wall-clock timeout! Because the prompt told the agent `"Spend roughly the first third locating and understanding"`, the agent believed it had ~16 calls for exploration (`50 / 3`) and frequently timed out at 6 minutes while still exploring or reproducing before making its first edit.

---

## 10. Comparison with Official Starter Kit (`sample_submission`)

| Dimension | Official Starter Kit (`sample_submission`) | Submission 1 (`submission_1`) |
|---|---|---|
| **Agent Hierarchy** | `swe_baseline_agent` + `code_analyzer` `AgentTool` | Single `LlmAgent` (`swe_fix_agent`) |
| **LoRA Adapters** | 2 zero-weight dummy adapters (`main_lora`, `tool_lora`) | None (clean base model) |
| **Tools Declared** | 9 tools + `code_analyzer` `AgentTool` | 9 built-in tools |
| **Per-Task Budget** | `1 min`, `10 calls`, `60s cmd`, `50 turns` | `6 min`, `50 calls`, `120s cmd`, `70 turns` |
| **Sampling** | `temp: 0.2`, `max_output_tokens: 16384`, `think: 4096` | `temp: 0.3`, `top_k: 64`, `max_output_tokens: 12288`, `think: 4096` |
| **Public LB Score** | Toy config (~`0.02–0.05` due to 1-min timeout) | **`0.13`** (`8 / 58` tasks) |

---

## 11. What Worked, What Failed, and Lessons Learned

### What Worked (Confirmed by Evidence)
1. **Removing the Starter Kit's 1-Minute Cap & Dummy Sub-Agent/LoRA Overhead**: Raising `max_time_minutes` from `1` to `6` and removing the redundant `code_analyzer` sub-agent and zero-weight LoRA adapters established a functional **`0.13` (`8/58`)** baseline.
2. **PR-Description Inference & Parallel Path Awareness**: Framing vague issues as PR descriptions and explicitly mentioning sync/async and Pydantic v1/v2 code paths helped on FastAPI tasks.

### What Failed / Technical Limitations
1. **50-Call Budget Illusion Under a 6-Minute Clock**: Advertising `50` tool calls in the harness prompt while capping time at `6` minutes caused the agent to over-explore and time out with empty diffs.
2. **Retaining the 3 Code-Graph Tools**: Leaving `get_code_neighbors`, `search_similar_code`, and `get_code_subgraph` enabled wasted turns and prompt tokens.
3. **No Defense Against `edit_file` Backtick Delimiter Corruption or `write_file("/tmp/...")` Path Stripping**: Caused repeat loops on `edit_file` failures and risked writing `/workspace/tmp/repro.py` into the graded patch.

### Final Verdict
- **Retain**: Single `LlmAgent` architecture, targeted `pytest -x -q -k`, PR-title inference, and parallel code-path awareness.
- **Discard**: `max_tool_calls: 50` (must be matched to wall-clock reality at `28`), `max_output_tokens: 12288`, `temperature: 0.3`, and the 3 code-graph tools.
