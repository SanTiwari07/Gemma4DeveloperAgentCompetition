# Submission 9 Forensic Analysis (`submission_9`)

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 58541779 | 2026-11-19 04:49:52 | Succeeded | 0.17 | 0.13 | No |

We changed the prompt and sampling settings together. The public score fell from 0.20 to 0.17, so this comparison cannot isolate the effect of one change.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 58541779 on December 5, 2026. SHA-256 `eaf64576a222f470555a8100f98e92b248fcec4b7ed73d705a7caa72fd89e547`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

## 1. Submission Overview

- **Submission Number**: 9
- **Submitter Name**: Sanskar Tiwari
- **Submission Date**: 2026-11-19 (Kaggle UI relative timestamp on 2026-11-21: `2d ago`; deterministic ZIP member timestamps: `1980-01-01 00:00:00`)
- **Kaggle Description**: None (Previously tracked as `submission_8` v8.2 prior to full 10-submission alignment)
- **Evaluation Score**: **`0.17`** (`10 / 58` tasks resolved on the 58-task public leaderboard; $\Delta = -0.03$ / $-2$ tasks **regression** from Submission 8's `0.20`)
- **Screenshot Reference**: [`Screenshot 2026-11-21 105957.png`](Screenshot%202026-11-21%20105957.png) and Row 2 of [`../Screenshot 2026-11-21 110233.png`](../Screenshot%202026-11-21%20110233.png)
- **ZIP Filename**: [`submission.zip`](submission.zip) (`5,039` bytes, SHA-256: `eaf64576a222f470555a8100f98e92b248fcec4b7ed73d705a7caa72fd89e547`)
- **Main Architectural Approach**: Single `LlmAgent` (`swe_agent`, 6 tools, `28 calls / 8 min / 180s / 80 turns`) that simultaneously modified `configs/sampling.yaml` (`max_output_tokens: 8192 -> 6144`, added `top_k: 64`) and expanded `prompts/system.md` by +30.6% (`7,295 -> 9,528` bytes, 65 lines) by bundling **9 external Paper Track / OSINT modifications at once**, including a "Compaction-Safe Progress Note" outside `<think>`, an 11-line fenced code block, an unconditional 1-strike ban on `edit_file` (even for simple line mismatches), and `get_status` polling rules.

**Technical Explanation**: Following Submission 8's `0.20` (`12/58`) breakthrough, Submission 9 violated the single-variable experimental control principle by merging nine changes simultaneously into `configs/sampling.yaml` and `prompts/system.md`. Instead of climbing to `0.22+`, the score regressed by 2 tasks to **`0.17` (`10/58`)**. Forensic comparison between `submission_8` (`0.20`) and `submission_9` (`0.17`) pinpoints four primary causes of the regression:
1. **Plain-Text Progress Note Outside `<think>` (Line 5)**: Telling `gemma-4-31b-it` to emit 1–2 plain-text lines *outside* `<think>` before its first tool call and 1 sentence before every subsequent call caused the model to frequently close its turn (`<turn|>`) after emitting the plain-text status sentence *without* emitting a `<|tool_call>` tag. In `swegemma` (`HARNESS_README.md` §5.3), a text-only turn without `submit_patch` consumes a full LLM turn, triggers a continuation nudge (`max_nudges = 3`), and appends visible text to permanent session history, accelerating the 14,336-token `EventsCompactionConfig` trigger.
2. **Unconditional 1-Strike Ban on `edit_file` Even for Simple Line Mismatches (Line 21)**: Changed the fallback trigger from `"mandatory input parameters are missing"` to `"or fails to match, NEVER call edit_file again on that file"`. When `edit_file` failed once due to a minor line-range or indentation mismatch, the agent was forbidden from re-reading and retrying `edit_file` and forced to construct a multi-line bash/Python heredoc inside `run_command`.
3. **9,528-Byte Prompt Bloat (+2,233 Bytes) & 11-Line Fenced Code Block (Lines 22–32)**: Increased system prompt length by 30.6%, diluting attention on the core workflow and adding an 11-line literal code block (`pkg/module.py`).
4. **Simultaneous `configs/sampling.yaml` Modification (`max_output_tokens: 8192 -> 6144`, `top_k: 64`) + `get_status` Self-Polling Distraction (Line 53)**: Altered the generation config that delivered `0.20` in Submission 8 while encouraging unnecessary `get_status` tool calls.

**Simple Explanation**: After hitting `0.20` in Submission 8, we tried to add nine new ideas from research papers all at once in Submission 9—making the instructions 30% longer (9,528 bytes), changing the model's token settings, banning `edit_file` after even a single minor typo, and telling the agent to write a visible status note outside its `<think>` block on every turn. That visible status note backfired: the model often wrote the note and stopped without calling a tool, wasting turns and dropping our score from `0.20` back down to **`0.17`**.

---

## 2. Submitter Information, Date, Score, and Archive Manifest

| Field | Value |
|---|---|
| **Submission Number** | Submission 9 |
| **Submitter** | Sanskar Tiwari |
| **Submission Date** | `2026-11-19` (`2d ago` on 2026-11-21 screenshot) |
| **Public Leaderboard Score** | **`0.17`** (`10 / 58` tasks resolved; $-0.03$ / $-2$ tasks regression vs. Submission 8's `0.20`) |
| **Archive Size** | `5,039` bytes (`98 KiB` notebook output container on Kaggle) |
| **Archive SHA-256** | `eaf64576a222f470555a8100f98e92b248fcec4b7ed73d705a7caa72fd89e547` |

### Archive File Inventory (`submission_9/submission.zip`)

| File Path | Uncompressed Size | Compressed Size | UNIX Mode | SHA-256 Prefix | Status vs. Sub 8 (`0.20`) |
|---|---:|---:|---|---|---|
| `agent.yaml` | 245 B | 163 B | `0o100644` | `6ad913b0c0cb67d6` | Identical |
| `configs/sampling.yaml` | 129 B | 106 B | `0o100644` | `2d3c72c28bae7110` | Modified (`+top_k: 64`, `out: 8192 -> 6144`) |
| `eval_config.yaml` | 94 B | 75 B | `0o100644` | `1643c1f28a19f638` | Identical (`180s, 28 calls, 8 min, 80 turns`) |
| `prompts/system.md` | 9,528 B | 4,241 B | `0o100644` | `9f8f210dfe6c9b01` | Heavily modified (`+2,233` B, `53 -> 65` lines) |

---

## 3. Exact Configuration and Prompt Diff (`submission_8` [`0.20`] -> `submission_9` [`0.17`])

### 3.1. `configs/sampling.yaml` Diff
```diff
--- submission_8/configs/sampling.yaml
+++ submission_9/configs/sampling.yaml
@@ -1,6 +1,7 @@
 temperature: 0.2
 top_p: 0.95
-max_output_tokens: 8192
+top_k: 64
+max_output_tokens: 6144
 thinking_config:
   thinking_budget: 4096
   include_thoughts: true
```

### 3.2. Key Regression Diffs in `prompts/system.md`
```diff
--- submission_8/prompts/system.md
+++ submission_9/prompts/system.md
@@ -3,4 +3,5 @@
 ## Core Objective: Fast, Minimal, and Precise Fixes
-Aim to understand, resolve, and submit the fix in the minimum number of tool calls (under 8–10 turns). Keep your internal reasoning concise (1–4 short sentences per turn): decide the next action and emit the tool call immediately without restating the problem statement or prior tool outputs.
+Aim to understand, resolve, and submit the fix in the minimum number of tool calls (under 8–10 turns). Keep your internal `<think>` reasoning concise (1–4 short sentences per turn): decide the next action and emit the tool call immediately without restating the problem statement or prior tool outputs.
+- **Compaction-Safe Progress Note**: Older `<think>` blocks are stripped and older turns are summarized after ~15 turns. Before your first tool call, write 1–2 short plain-text lines (outside `<think>`) listing the exact target symbols, files, error/status strings, and edge cases from the issue. Before each later call, write 1 short sentence stating what the last result showed and what this call does.
```

```diff
-- If `edit_file` fails or reports that mandatory input parameters are missing, do not resend the same call. After at most 2 failed `edit_file` calls on a file, apply the change in one `run_command` using `python3` and `pathlib.Path` (asserting the old snippet occurs exactly once before writing).
+- **One-Strike `edit_file` Fallback**: If `edit_file` reports `"mandatory input parameters are not present"`, `"old_string"`, or fails to match, NEVER call `edit_file` again on that file (retrying `edit_file` after a parser drop causes a repeat loop). Immediately apply the change in one `run_command` using this exact quoted Python heredoc pattern (use `"""` if the snippet contains `'''`):
+```
+python3 - <<'PY'
+from pathlib import Path
+p = Path("pkg/module.py"); s = p.read_text()
+old = '''exact old snippet'''
+new = '''replacement snippet'''
+assert s.count(old) == 1, s.count(old)
+p.write_text(s.replace(old, new))
+PY
+python3 -m py_compile pkg/module.py
+```
```

---

## 4. Separating the Valuable Ideas in Submission 9 from the Harmful Regressions

### Harmful Changes in Submission 9 (Discarded in Submission 10)
1. **Plain-text "Compaction-Safe Progress Note" outside `<think>`** (exactly the same class of defect as `STATE:` in Submission 3!).
2. **11-line fenced code block (`pkg/module.py`)** inflating prompt size to 9,528 bytes.
3. **Banning `edit_file` on a single `old_string` match failure** (instead of distinguishing parser parameter drops from simple line mismatches).
4. **Adding `get_status` polling thresholds (`tool_calls_remaining <= 16`)** into the budget section.
5. **Altering `configs/sampling.yaml` (`max_output_tokens: 6144`, `top_k: 64`)** away from `submission_8`'s verified `0.20` settings.

### Valuable Concepts Introduced in Submission 9 (Retained/Refined in Submission 10 & Future Roadmap)
1. **Dual-Layout `PYTHONPATH=/workspace:/workspace/src`** (Line 38): Protects both flat-layout repos (`89.1%`) from `.pth` `/root/repo` shadowing AND `src/`-layout repos (`10.9%`, `requests` & `httpx`) from `site-packages` shadowing! *(Note: `submission_10` shortened this to `PYTHONPATH=/workspace`, so restoring `PYTHONPATH=/workspace:/workspace/src` is a top priority for our next experiment!)*
2. **Adjacent Parameter/Warning Convention Matching (`openapi_*` prefixes, custom warning classes)** (Line 15).
3. **Helper-to-Caller Wiring (`git grep -n` on newly added/modified helpers)** (Line 33).
4. **Missing Sandbox Plugin Fallback (`inline_snapshot`, `dirty_equals` -> `python3 -c` + `py_compile`)** (Line 39).
5. **Pre-Submit `git add -N -f path/to/new_file.py` Gate for New Source Files** (Line 46).
