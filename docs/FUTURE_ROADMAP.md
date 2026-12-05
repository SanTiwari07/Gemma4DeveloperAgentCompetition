# Controlled Experimental Roadmap for Future Submissions (`FUTURE_ROADMAP.md`)

## December 1 decision

Attempt 18 compared a new prompt and budget against the published v24 configuration in the competition harness. V24 passed 3/10 versus 2/10 and was submitted as entry 59204681. The next observation is the official score. Any future offline comparison should add unseen, verifiable issues to test whether the result transfers beyond these ten. [Evaluation report](../submissions/submission_18/RESULT.md) · [Official status](../submissions/submission_18/result.json)

This document defines our disciplined, research-backed experimental roadmap for exceeding our current **`0.20` (`12/58`)** Public Leaderboard baseline ([`0.2(BEST TILL NOW)/submission.zip`](../submissions/0.2%28BEST%20TILL%20NOW%29/submission.zip) / [`submission_8/submission.zip`](../submissions/submission_8/submission.zip)) and advancing toward **`0.24+` (`14+/58`)**, following all requirements of Section 11 of the Master Project Prompt.

---

## 1. Core Experimental Principles (Lessons from Submission 8 vs. Submission 9)

1. **Preserve the Verified `0.20` Baseline**: Never overwrite [`0.2(BEST TILL NOW)/submission.zip`](../submissions/0.2%28BEST%20TILL%20NOW%29/submission.zip) or [`submission_8/submission.zip`](../submissions/submission_8/submission.zip). Build every new experiment in its own dedicated directory (`submission_11/`, `submission_12/`, etc.).
2. **Change One Major Variable at a Time**: `submission_8` (`0.20`) succeeded because it made a clean, focused `+885`-byte upgrade over `submission_7` (`0.17`). `submission_9` (`0.17`) regressed because it bundled 9 prompt and sampling modifications at once (`+2,233` bytes).
3. **Enforce Automated Torture Verification Before Every Upload**: Every candidate `submission.zip` must pass the 12-point historical error check (`verify_submission.py`):
   - `agent.yaml` at root, `0o100644` permissions on all entries.
   - Zero `{` or `}` ADK template braces in `prompts/system.md`.
   - Zero plain-text outside `<think>` instructions.
   - Zero multi-line fenced code blocks (` ``` `) or `git diff` commands in `prompts/system.md`.
   - Single-stage `-k` filtered `pytest` only (never Stage 2 full-file `pytest`).
   - Prompt size strictly `< 8,300` bytes and 53-line structural parity with `submission_8`.

---

## 2. Prioritized Controlled Experiments (`EXP-00` through `EXP-08`)

### Summary Prioritization Table

| Priority | Experiment ID | Target Subsystem | Baseline | Core Modification | Status |
|---:|---|---|---|---|---|
| **0 (Completed)** | **`EXP-00` (`submission_10`)** | `edit_file` recovery, conventions, `PYTHONPATH`, `git add -N -f` | `submission_8` (`0.20`) | Exact `submission_8` configs + 7 modified lines (`8,154` B) | **Scored `0.17` (`10/58`, `114 KiB` output) — Isolated 5 regression causes** |
| **1 (Completed)** | **`EXP-01` ([`submission_11`](../submissions/submission_11/README.md))** | `PYTHONPATH=/workspace:/workspace/src` + `python3 -c` plugin fallback + `sibling methods` + `__getattr__` | `submission_8` (`0.20`) | `submission_8` YAML parity + 6 modified prompt lines (`7,692` B) | **Scored `0.13` (`8/58`, ~26h, `103 KiB` output) — Exposed `sibling methods` bloat, Line 27 `PYTHONPATH` gap, and public-repo overfitting** |
| **2 (Completed)** | **`EXP-02` ([`submission_12`](../submissions/submission_12/README.md))** | Consistent `PYTHONPATH=/workspace:/workspace/src` + collection-only plugin fallback + `py_compile` gate | `submission_8` (`0.20`) | 100% YAML parity (`8192`) + 49/53 prompt lines identical to Sub 8 (`7,682` B) | **Scored `0.15` (`9/58`, `100 KiB` output) — Prompted A/A `0.20` replication ([`submission_13`](../submissions/submission_13/README.md))** |
| **2b (Completed)** | **`EXP-02b` ([`submission_13`](../submissions/submission_13/README.md) & [`submission_14`](../submissions/submission_14/README.md))** | A/A Baseline Replication | `submission_8` (`0.20`) | Exact copies of `0.2(BEST TILL NOW)/submission.zip` (`4,086` B) | **Scored `0.13` (`8/58`, `234 KiB`) and `0.12` (`7/58`, `92 KiB`) with >24h turnaround** |
| **3 (Scored)** | **`EXP-03` ([`submission_15`](../submissions/submission_15/README.md))** | Prompt Compression (`649` tok) + `PYTHONPATH` + Edit Recovery | `submission_8` (`0.20`) | 100% Sub 8 YAML parity + `3,307` B `system.md`, `PYTHONPATH="/workspace:/workspace/src:$PYTHONPATH"`, adjusted-anchor/Python fallback | **0.13 on Kaggle** |
| **3 (Deferred A/B)** | **`EXP-03`** | Context management (`sampling.yaml`) | `submission_12` | Single-variable test: `max_output_tokens: 8192 -> 6144` | **Deferred pending Sub 12 evaluation** |
| **4 (Medium)** | **`EXP-04`** | Debugging workflow & budget allocation | `EXP-01` | Test `timeout_seconds: 180 -> 150` and explicit `get_status` `patch_size: 0` reassurance note | **Medium Priority** |
| **5 (Medium)** | **`EXP-05`** | Diversity sampling for 2nd Final Submission Slot | Best `temp: 0.2` bundle | Single-variable change in `configs/sampling.yaml`: `temperature: 0.4, top_k: 64` (or `temperature: 1.0, top_k: 64` per `v24`) | **Medium Priority (2nd Final Slot)** |
| **6 (Gated)** | **`EXP-06`** | Offline AST/BM25/PPR Localization Skill (`skills/`) | Best prompt bundle | Add zero-dependency stdlib Python localization script under `skills/repo_scout/` (`AsyncFunctionDef`-aware AST + BM25) | **Gated on local 12-hour latency check** |
| **7 (Gated)** | **`EXP-07`** | LoRA Adapter Fine-Tuning (`adapters/main_lora`) | Best prompt bundle | Rank `r=16, lora_alpha=16` QLoRA/DPO adapter trained on `dmitriigluzdov` 103-trajectory kit + on-policy 31B trajectories (`lora/LORA_PLAN.md`) | **Strictly Gated on Gate 1 (`+3/48` local gain & `<10h` runtime)** |

---

## 3. Detailed Specifications for Each Controlled Experiment

### Experiment `EXP-00`: Surgical 4-Pillar Upgrade Over `0.20` Baseline (`submission_10`)
- **Experiment ID**: `EXP-00` (Implemented in [`submission_10/submission.zip`](../submissions/submission_10/submission.zip), SHA-256: `b2c8096f3f417b04...`)
- **Hypothesis**: Restoring 100% configuration and 53-line structural parity with `submission_8` (`0.20` LB), removing all 4 regressions from `submission_9` (`0.17` LB), and grafting 4 compact inline fixes (split 1/2-strike `edit_file` recovery, adjacent `openapi_*` conventions & caller wiring, `PYTHONPATH=/workspace` + missing-plugin fallback, and `git add -N -f`) will recover the `0.20` baseline and resolve `+1` to `+2` additional tasks (`0.22–0.24` LB).
- **Baseline Submission**: `submission_8` (`0.20` LB) / `0.2(BEST TILL NOW)`.
- **Proposed Modification**: Modify only 7 lines (`+859` bytes) inside `prompts/system.md` (Lines 19, 20, 21, 25, 27, 30, 34).
- **Files to Modify**: `prompts/system.md` only (`agent.yaml`, `configs/sampling.yaml`, and `eval_config.yaml` remain byte-for-byte identical to `submission_8`).
- **Expected Benefit**: Eliminates the 89.7% `edit_file` retry spiral on backtick delimiter drops, prevents `.pth` `/root/repo` shadowing on flat repos (`89.1%`), prevents aborting on `inline_snapshot` missing-plugin errors (`16.3%`), and prevents `.gitignore` from dropping new source files (`8.5%`).
- **Potential Downside**: Uses `PYTHONPATH=/workspace` instead of `PYTHONPATH=/workspace:/workspace/src`, leaving `src/`-layout repos (`10.9%`: `requests` and `httpx`) unprotected from `site-packages` shadowing.
- **Evaluation Method**: Live Kaggle Public Leaderboard evaluation (`submission_10`).
- **Success Criteria**: Public LB score $\ge 0.20$ (`12/58`), with target $\ge 0.22$ (`13/58`).
- **Actual Result**: **Scored `0.17` (`10 / 58` tasks, `114 KiB` output archive)** on `2026-11-21` ([`submission_10/Screenshot 2026-11-21 150651.png`](../submissions/submission_10/Screenshot%202026-11-21%20150651.png)). Isolated the 5 defects inside the 7 modified lines (`1-strike` missing-param `python3 - <<'PY'`, repo-wide caller over-editing [`89 -> 114 KiB`], `openapi_*` anchoring, `PYTHONPATH=/workspace` omitting `:/workspace/src`, and `git add -N -f`) that caused the `0.20 -> 0.17` regression, all of which are fixed in `EXP-01` ([`submission_11`](../submissions/submission_11/README.md)).

---

### Experiment `EXP-01` (Priority #1 for Next Submission): Dual-Layout `PYTHONPATH=/workspace:/workspace/src` & Single-Quoted Heredoc Guard
- **Experiment ID**: `EXP-01`
- **Hypothesis**: Upgrading `PYTHONPATH=/workspace` in `submission_10` Lines 25, 27, and 30 to **`PYTHONPATH=/workspace:/workspace/src`** and specifying a single-quoted heredoc (`python3 - <<'PY'`) whenever inline verification snippets contain backslashes or quotes will protect 100% of both flat (`89.1%`) and `src/`-layout (`10.9%`, `psf/requests` and `encode/httpx`) repositories from import shadowing and prevent bash backslash mangling (`rich_3063`), adding `< 80` bytes to `prompts/system.md`.
- **Baseline Submission**: `submission_10` (or `submission_8` [`0.20`]).
- **Proposed Modification**:
  - In `prompts/system.md` Lines 25, 27, and 30, replace every occurrence of `PYTHONPATH=/workspace` with `PYTHONPATH=/workspace:/workspace/src`.
  - In Line 27, change `verify your change with PYTHONPATH=/workspace python3 -c "..."` to `verify your change with PYTHONPATH=/workspace:/workspace/src python3 -c "..." (or a single-quoted heredoc python3 - <<'PY' if the snippet contains backslashes or quotes)`.
- **Files to Modify**: `prompts/system.md` only (3 lines modified, `+78` bytes).
- **Expected Benefit**: Fixes `site-packages` import shadowing on all `14 / 129` (`10.9%`) `src/`-layout tasks (`requests_*`, `httpx_3672`) and eliminates bash backslash corruption during inline verification.
- **Potential Downside**: Virtually zero downside (`:/workspace/src` is a harmless no-op on flat-layout repositories, and prompt length increases by only 78 bytes).
- **Evaluation Method**: Verify with `verify_submission.py` (12/12 historical torture checks) followed by Kaggle Public LB submission (`submission_11`).
- **Success Criteria**: Public LB score $\ge 0.22$ (`13+/58` tasks) with zero timeout errors.
- **Actual Result**: **Scored `0.13` (`8 / 58` tasks, ~26h turnaround, `103 KiB` output archive)** on `2026-11-22` ([`submission_11/Screenshot 2026-11-22 223926.png`](../submissions/submission_11/Screenshot%202026-11-22%20223926.png)). Forensic post-mortem isolated `sibling methods in the same file/class` over-editing, missing `PYTHONPATH` on Line 27's `python3 -c` fallback, public-repo overfitting (`__getattr__`, `inline_snapshot`, `dirty_equals`), and 2-strike parser-drop retries, all of which are resolved in [`submission_12`](../submissions/submission_12/README.md).

---

### Experiment `EXP-02` (Priority #2): Pre-Submit Syntax Compile Gate & Accidental Test-Edit Restoration
- **Experiment ID**: `EXP-02`
- **Hypothesis**: Adding `python3 -m py_compile` on modified source files and `git checkout -- <test_file>` (to revert any accidental test file edits) into Step 4 (`Immediate Patch Submission`) of `EXP-01` will prevent syntax errors or accidental test edits from invalidating otherwise correct patches (`fjcarmona78` & `msingatullin` findings).
- **Baseline Submission**: `EXP-01`.
- **Proposed Modification**: In `prompts/system.md` Line 34 (Step 4.1), update:
  `1. Confirm with git status --short and python3 -m py_compile on edited source files that only intended source files are modified (delete any untracked scratch files in /workspace, restore any accidentally modified test files with git checkout -- <test_file>, and if your fix creates a required new source file, stage it with git add -N -f path/to/new_file.py), then call submit_patch immediately.`
- **Files to Modify**: `prompts/system.md` (Line 34 only, `+95` bytes).
- **Expected Benefit**: Catches syntax/indentation typos before `submit_patch` and ensures clean working-tree hygiene in a single compound shell call alongside `git status --short`.
- **Potential Downside**: Slight risk that a model misreads `git checkout -- <test_file>` and runs `git checkout` on a source file unless explicitly qualified as `test files only`.
- **Evaluation Method**: Local trace inspection on 10 tasks + Kaggle Public LB submission.
- **Success Criteria**: Zero syntax-error patches and Public LB score $\ge 0.22$.
- **Actual Result**: Implemented in [`submission_12`](../submissions/submission_12/README.md) (omitting `git checkout -- <test_file>` and `git add -N -f` after pre-submission audit, keeping only consistent `PYTHONPATH=/workspace:/workspace/src`, Line 27 `python3 -c` plugin fallback, and `python3 -m py_compile`), which **scored `0.15` (`9 / 58` tasks, `100 KiB` output archive)** on `2026-11-24` ([`submission_12/Screenshot 2026-11-24 082028.png`](../submissions/submission_12/Screenshot%202026-11-24%20082028.png)). Subsequent exact copies of `0.2(BEST TILL NOW)/submission.zip` scored **`0.13`** ([`submission_13`](../submissions/submission_13/README.md), `8/58`, `234 KiB`) and **`0.12`** ([`submission_14`](../submissions/submission_14/README.md), `7/58`, `92 KiB`) with >24h turnaround, prompting [`submission_15`](../submissions/submission_15/README.md) (100% Sub 8 YAML parity + compact 649-token `system.md`, `PYTHONPATH="/workspace:/workspace/src:$PYTHONPATH"`, and guarded edit fallback).

---

### Experiment `EXP-03` (Priority #3): Isolated Context-Headroom A/B Test (`max_output_tokens: 6144`)
- **Experiment ID**: `EXP-03`
- **Hypothesis**: Lowering `max_output_tokens` from `8192` to `6144` in `configs/sampling.yaml`—while keeping the clean 53-line prompt from `EXP-01` completely unchanged—will reclaim `+2,048` tokens of input prompt headroom before vLLM's 32,768 limit (`26,624` vs. `24,576` tokens), preventing late-turn `ContextWindowExceededError` crashes on tasks with large tracebacks (`flexonafft` `0.22` LB).
- **Baseline Submission**: `EXP-01`.
- **Proposed Modification**: Change `max_output_tokens: 8192` to `max_output_tokens: 6144` in `configs/sampling.yaml` (single-variable change).
- **Files to Modify**: `configs/sampling.yaml` (1 line).
- **Expected Benefit**: `+2,048` tokens of prompt context headroom without truncating valid tool calls (since `thinking_budget` is `4096` and concise thinking keeps thoughts `< 400` tokens, leaving `> 5,500` tokens for `edit_file` payloads).
- **Potential Downside**: On the rare `12.4%` (`16/129`) of tasks requiring `>80`-line feature additions, if the model emits a full 4,096-token thought block *plus* a `>2,048`-token single `edit_file` call, it could hit `6144` tokens and trigger the harness's unclosed `<|tool_call>` continuation nudge.
- **Evaluation Method**: Single-variable A/B comparison against `EXP-01`.
- **Success Criteria**: Zero `ContextWindowExceededError` failures and Public LB score $\ge \text{EXP-01}$.
- **Actual Result**: Pending.

---

### Experiment `EXP-04` (Priority #4): Per-Command Timeout Tightening (`timeout_seconds: 150`)
- **Experiment ID**: `EXP-04`
- **Hypothesis**: Lowering `evaluation.timeout_seconds` in `eval_config.yaml` from `180` to `150` seconds will recover an additional 30 seconds of agent reasoning time whenever a subprocess hangs (e.g., an infinite loop in a buggy endpoint or slow test), reducing 8-minute task timeouts.
- **Baseline Submission**: `EXP-01`.
- **Proposed Modification**: Change `timeout_seconds: 180` to `timeout_seconds: 150` in `eval_config.yaml`.
- **Files to Modify**: `eval_config.yaml` (1 line).
- **Expected Benefit**: Faster recovery from hung commands while still allowing 2.5 minutes for legitimate targeted `pytest` runs.
- **Potential Downside**: None (any targeted single-test `pytest -k` run taking `>150` seconds is hung).
- **Evaluation Method**: Single-variable test in `eval_config.yaml`.
- **Success Criteria**: Reduced task duration on timeout-prone tasks and Public LB score $\ge 0.22$.
- **Actual Result**: Pending.

---

### Experiment `EXP-05` (Priority #5 — Second Final Submission Slot Strategy): Controlled Entropy Diversity (`temperature: 0.4, top_k: 64`)
- **Experiment ID**: `EXP-05`
- **Hypothesis**: Because Kaggle allows selecting **2 final submissions** for the private leaderboard (~120 tasks), pairing our best deterministic `temperature: 0.2` submission (Slot 1) with an identical prompt at slightly higher sampling entropy (`temperature: 0.4, top_p: 0.95, top_k: 64` or `temperature: 1.0, top_k: 64` per `muhammedidris28` `v24`, Slot 2) maximizes expected best-of-2 performance by breaking repetitive tool-call loops on coin-flip tasks.
- **Baseline Submission**: Best validated `EXP-01`/`EXP-02` bundle.
- **Proposed Modification**: Set `temperature: 0.4` (or `1.0`) and `top_k: 64` in `configs/sampling.yaml`.
- **Files to Modify**: `configs/sampling.yaml` only.
- **Expected Benefit**: Escapes greedy decoding loops and increases best-of-2 private leaderboard ceiling.
- **Potential Downside**: Higher single-run variance ($\sigma \approx 1.6\text{--}2.0$ tasks); must never replace the `temperature: 0.2` anchor in Slot 1.
- **Evaluation Method**: Submit only after Slot 1 (`temperature: 0.2`) is locked at $\ge 0.20\text{--}0.22$.
- **Success Criteria**: Public LB score $\ge 0.22$.
- **Actual Result**: Pending.

---

### Experiment `EXP-06` (Priority #6 — Gated): Zero-Dependency `AsyncFunctionDef`-Aware AST Localization Skill (`skills/repo_scout/`)
- **Experiment ID**: `EXP-06`
- **Hypothesis**: Providing a lightweight stdlib Python ADK skill (`skills/repo_scout/SKILL.md` + `scripts/locate.py`) that parses repository `.py` files with Python's `ast` module (including both `FunctionDef` and `AsyncFunctionDef`, fixing `swegemma` 0.2.7's 158-node async graph bug) and ranks symbols by BM25 against `{problem_statement}` can improve localization on the `11%` of tasks where `git grep` misses the gold file.
- **Baseline Submission**: `EXP-01`.
- **Proposed Modification**: Add `skills: [skills/repo_scout]` to `agent.yaml` and package `skills/repo_scout/SKILL.md` + `scripts/locate.py`.
- **Files to Modify**: `agent.yaml`, `skills/repo_scout/SKILL.md`, `skills/repo_scout/scripts/locate.py`.
- **Expected Benefit**: Fast, single-call AST + BM25 localization for vague PR-title issues.
- **Potential Downside**: Invoking `load_skill` + `run_skill_script` costs 2 tool calls out of the 28-call budget (`SebAustin` found `v2_noskill` beat `v1_skill` when skills required multiple setup turns). To avoid this, the script can also be invoked directly in 1 call via `run_command` if placed in a known path or kept strictly optional for vague issues.
- **Evaluation Method**: Local `swegemma eval` A/B test on the 47 vague-title tasks before any Kaggle upload.
- **Success Criteria**: Must reduce mean calls-to-first-edit and beat the no-skill control by $\ge +2$ tasks locally.
- **Actual Result**: Pending local gate.

---

### Experiment `EXP-07` (Priority #7 — Strictly Gated): Conciseness-Gated QLoRA / DPO Adapter (`adapters/main_lora/`)
- **Experiment ID**: `EXP-07`
- **Hypothesis**: Fine-tuning a rank `r=16, lora_alpha=16` (`scale=1.0`) adapter on the 103 resolved `dmitriigluzdov` Budget-Fit trajectories (`A0`) plus on-policy rejection-sampled trajectories from our `EXP-01` bundle (`A`), using `lora/trajectories_to_sft.py` and `lora/package_lora_submission.py` (with `weight: 0` on tool errors, backtick-corrupted calls, and `/workspace` scratch writes), can reduce `edit_file` formatting errors and improve tool-call efficiency without prompt bloat.
- **Baseline Submission**: `EXP-01` (using `lora/package_lora_submission.py --adapter-dir <adapter> --out submission_lora.zip`).
- **Proposed Modification**: Add `adapter: main_lora` to `agent.yaml` and include `adapters/main_lora/{adapter_config.json, adapter_model.safetensors}` (`~150 MB`, well under the `3 GiB` limit).
- **Files to Modify**: `agent.yaml` and `adapters/main_lora/*`.
- **Expected Benefit**: Internalizes clean `<|"|>` delimiter formatting and concise `<think>` blocks directly into model weights.
- **Potential Downside**: **High Risk**: Every public SFT LoRA report to date (`fatu`, `kapch1980` §7, `arXiv:2611.16485v1` §8.9, Forum `755677`) documented either a **29–45% per-step decoding slowdown** (causing 12-hour Kaggle timeouts at `8 min / 4096 think`) or **65–85% identical consecutive tool-call copy loops**.
- **Evaluation Method (Mandatory 3-Stage Gate from `lora/LORA_PLAN.md`)**:
  1. **vLLM Health & Latency Gate (`lora/check_vllm_adapter.py`)**: Measure base-vs-adapter tokens/sec and KV cache capacity on 4x L4 GPUs. If per-step slowdown exceeds 15%, either reject the adapter or package with `--budget lora-safe` (`6 min, thinking_budget: 2048`).
  2. **Local Held-Out Repo Gate (Gate 1)**: Evaluate 2 passes of the adapter vs. 2 passes of the no-adapter control on a held-out repository (`48` `rich` tasks). Must achieve $\ge +3/48$ mean task gain, identical consecutive tool-call rate $< 10\%$, and mean completion tokens/turn $\le 280$.
  3. **12-Hour Wall-Clock Gate**: `120 tasks × median task time + 15m setup` must be strictly $< 10.0$ hours.
- **Success Criteria**: Passes all 3 local gates and achieves $\ge 0.24$ on the Kaggle Public LB.
- **Actual Result**: Tooling (`lora/sft_common.py`, `lora/trajectories_to_sft.py`, `lora/package_lora_submission.py`, `lora/check_vllm_adapter.py`) is built and unit-tested on synthetic data; awaiting GPU training and Gate 1 validation.
