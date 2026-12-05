# Submission 5 Forensic Analysis (`submission_5`)

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 58096527 | 2026-11-07 15:21:42 | Succeeded | 0.15 | 0.12 | No |

One agent used six workspace tools. The public score rose from 0.08 to 0.15.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 58096527 on December 5, 2026. SHA-256 `60f8d46b14b6227e8ba2b7984cd12ba0860371d97450f00d4f7c70b0df17c455`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

## 1. Submission Overview

- **Submission Number**: 5
- **Submitter Name**: Mridul Bansal
- **Submission Date**: 2026-11-07 (ZIP member timestamps: `2026-11-07 20:38:26`; Kaggle UI relative timestamp on 2026-11-21: `14d ago`)
- **Kaggle Description**: None (Clean 6-Tool "Budget-Fit" Single `LlmAgent`)
- **Evaluation Score**: **`0.15`** (`9 / 58` tasks resolved on the 58-task public leaderboard; $\Delta = +0.07$ / $+4$ tasks vs. Submission 4's `0.08`, and $+0.02$ / $+1$ task above our initial `0.13` plateau!)
- **Screenshot Reference**: [`Screenshot 2026-11-21 105645.png`](Screenshot%202026-11-21%20105645.png) and Row 6 of [`../Screenshot 2026-11-21 110233.png`](../Screenshot%202026-11-21%20110233.png)
- **ZIP Filename**: [`submission.zip`](submission.zip) (`2,920` bytes, SHA-256: `60f8d46b14b6227e8ba2b7984cd12ba0860371d97450f00d4f7c70b0df17c455`)
- **Main Architectural Approach**: Single `LlmAgent` (`swe_agent`, `gemma-4-31b-it-qat-w4a16-ct`) with **only the 6 core workspace/execution tools** (`run_command`, `read_file`, `edit_file`, `write_file`, `get_status`, `submit_patch` — completely removing the 3 code-graph tools from `agent.yaml`), `temperature: 0.2`, `max_output_tokens: 8192`, `thinking_budget: 4096`, and a calibrated `8 min / 28 calls / 240s / 80 turns` per-task budget.

**Technical Explanation**: Submission 5 represents the **most important architectural inflection point** in the first half of the project. By abandoning the multi-agent hierarchy of `submission_4` (`0.08`) and removing `get_code_neighbors`, `search_similar_code`, and `get_code_subgraph` from `agent.yaml`, `submission_5` achieved three structural wins simultaneously:
1. It eliminated all 3 graph tool JSON schemas from every vLLM prompt request and triggered `swegemma`'s `_extract_declared_tools(agent)` filter (`HARNESS_README.md` §5.2), which **automatically suppressed Section 6 (`## Code Intelligence Tools`) from the harness's initial user prompt**.
2. It aligned the per-task budget (`max_tool_calls: 28`, `max_time_minutes: 8`, `timeout_seconds: 240`, `max_turns: 80`) with the physical throughput of `gemma-4-31b-it-qat-w4a16-ct` on 4x L4 GPUs (~15s/turn × 28 calls ≈ 7 minutes), while adding an explicit `## Budget: 28 tool calls, 8 minutes` section to `prompts/system.md` requiring a source edit by the 12th tool call.
3. This clean 4-file configuration (`agent.yaml`, `configs/sampling.yaml`, `eval_config.yaml`, `prompts/system.md`) immediately broke through our `0.13` ceiling to **`0.15` (`9/58`)** and became the permanent architectural foundation for Submissions 6 through 10 (including our `0.20` Best Score in Submission 8).

**Simple Explanation**: After the multi-agent experiment in Submission 4 failed (`0.08`), teammate Mridul Bansal switched to a streamlined single-agent setup ("Budget-Fit") in Submission 5. Most importantly, we completely deleted the 3 slow and buggy "code graph" tools from the agent's configuration so the agent would only use standard shell commands (`git grep`) and file tools, and we gave it 8 minutes and 28 actions per bug with a strict rule to make its first code edit by action #12. This jumped our score from `0.08` up to a new high of `0.15` (9 out of 58 tasks).

---

## 2. Submitter Information, Date, Score, and Archive Manifest

| Field | Value |
|---|---|
| **Submission Number** | Submission 5 |
| **Submitter** | Mridul Bansal |
| **Timestamp (ZIP Metadata)** | `2026-11-07 20:38:26` (`14d ago` on 2026-11-21 screenshot) |
| **Public Leaderboard Score** | **`0.15`** (`9 / 58` tasks resolved; $+0.07$ vs. Sub 4, $+0.02$ vs. Sub 1 & 2) |
| **Archive Size** | `2,920` bytes (`117 KiB` notebook output container on Kaggle) |
| **Archive SHA-256** | `60f8d46b14b6227e8ba2b7984cd12ba0860371d97450f00d4f7c70b0df17c455` |

### Archive File Inventory (`submission_5/submission.zip`)

| File Path | Uncompressed Size | Compressed Size | UNIX Mode | Timestamp | SHA-256 Prefix |
|---|---:|---:|---|---|---|
| `agent.yaml` | 245 B | 163 B | `0o100666` | `2026-11-07 20:38:26` | `6ad913b0c0cb67d6` |
| `configs/sampling.yaml` | 119 B | 101 B | `0o100666` | `2026-11-07 20:38:26` | `571a934e89911734` |
| `eval_config.yaml` | 94 B | 75 B | `0o100666` | `2026-11-07 20:38:26` | `916cf6cb34a6cc3d` |
| `prompts/system.md` | 4,531 B | 2,127 B | `0o100666` | `2026-11-07 20:38:26` | `4b7fbf0a9987bb69` |

---

## 3. Exact Configuration Files (`agent.yaml`, `sampling.yaml`, `eval_config.yaml`)

> **Important Forensic Fact**: The `agent.yaml` (`sha256=6ad913b0c0cb67d6`) and `configs/sampling.yaml` (`sha256=571a934e89911734`) introduced in `submission_5` remained **100% byte-for-byte identical** in `submission_6`, `submission_7` (`0.17`), `submission_8` (`0.20` Best Score), `0.2(BEST TILL NOW)`, and `submission_10`!

```yaml
# submission_5/submission.zip :: agent.yaml
name: swe_agent
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include prompts/system.md
tools:
  - run_command
  - read_file
  - edit_file
  - write_file
  - get_status
  - submit_patch
generate_content_config: !include configs/sampling.yaml
```

```yaml
# submission_5/submission.zip :: configs/sampling.yaml
temperature: 0.2
top_p: 0.95
max_output_tokens: 8192
thinking_config:
  thinking_budget: 4096
  include_thoughts: true
```

```yaml
# submission_5/submission.zip :: eval_config.yaml
evaluation:
  timeout_seconds: 240
  max_tool_calls: 28
  max_time_minutes: 8
  max_turns: 80
```

---

## 4. System Prompt Analysis (`prompts/system.md`, 4,531 Bytes, 44 Lines)

`submission_5/prompts/system.md` took the clean 4-section template from `gemma-4-developer-agent/sample_submission/prompts/system.md` (3,888 B) and made **two surgical changes**:

1. **Replaced `search_similar_code` with `git grep -n` in Section 1 (Line 11)**:
   - Starter kit: `- If the problem statement does not provide explicit file paths, use search_similar_code with keywords from the error message to locate relevant files efficiently, rather than running find or grep across the entire repo.`
   - Submission 5: `- If the problem statement does not provide explicit file paths, search for its most specific identifier or error string with git grep -n "text" -- '*.py' | head -20.`
2. **Added `## Budget: 28 tool calls, 8 minutes` (Lines 31–36)**:
   - `- You have at most 28 tool calls and 8 minutes for this task. When either runs out, the working tree is graded as it is, so an edit made in time counts even if you never reach submit_patch.`
   - `- Use at most about 10 tool calls to find and read the code.`
   - `- By your 12th tool call you must have edited a source file. If you have not, stop exploring and make your best-guess edit in the most likely place now. Runs that are still only reading after 12 calls almost never succeed; more reading does not help.`
   - `- After your edit: one compile check or one targeted test, a correction if needed, then submit_patch. Do not start new exploration after your 20th tool call.`

---

## 5. What Worked, What Was Still Missing, and Final Verdict

### What Worked
1. **Pruning the 3 Code-Graph Tools from `agent.yaml`**: Eliminated graph-tool errors, suppressed the harness's `## Code Intelligence Tools` prompt block, and forced fast `git grep -n` localization.
2. **8-Minute / 28-Call Budget + Call-12 First-Edit Deadline**: Prevented the empty-diff exploration timeouts that plagued `submission_1` and `submission_2`, and avoided the 5-minute starvation of `submission_3`.
3. **Single `LlmAgent` with Full `thinking_budget: 4096` and `temperature: 0.2`**: Restored deep single-agent reasoning without sub-agent handoff overhead.

### What Was Still Missing (Why Score Stopped at `0.15` Instead of `0.20`)
Because `submission_5` started from a clean `sample_submission` prompt rather than `submission_4/prompts/fixer.md`, it **omitted** the prompt-level safeguards discovered in `submission_4`:
- No `;` command batching (`git grep` calls were still run one per turn).
- No backtick-ending warning or Python heredoc fallback when `edit_file` failed.
- No `edit_file` argument order instruction (`filepath, old_string, new_string`) or read-before-edit requirement.
- No warning that `write_file("/tmp/...")` writes inside `/workspace/tmp/...`.
- No parallel code-path (`sync`/`async`, `Client`/`AsyncClient`) or multi-variant `docs_src/` instructions.
- No `git status --short` pre-submit hygiene check.

### Final Verdict
- **Retain as Base Architecture**: `submission_5`'s exact `agent.yaml` (6 tools) and `configs/sampling.yaml` (`temp: 0.2, out: 8192, think: 4096`) became the permanent foundation for Submissions 6–10.
- **Next Step**: Layer the proven prompt safeguards from `submission_4/prompts/fixer.md` onto `submission_5/prompts/system.md` without breaking the 12-hour wall-clock budget.
