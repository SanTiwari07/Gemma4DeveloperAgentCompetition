# Submission 12 Engineering Design & Pre-Submission Audit (`submission_12`)

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 58734361 | 2026-11-22 17:46:36 | Succeeded | 0.15 | 0.17 | No |

We made verification commands use the checkout’s import paths consistently and added a compilation check. The run reached 0.17 private.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 58734361 on December 5, 2026. SHA-256 `74334c3629dedc3d9ec44ede6ecd5f10460e15b6d15cdef9e46f336db1c7ebe2`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

## 1. Submission Overview

- **Submission Number**: 12 (Evaluated 2026-11-24)
- **Submitter Name**: Sanskar Tiwari
- **Evaluation Score**: **`0.15`** (`9 / 58` tasks resolved on the 58-task public leaderboard; $\Delta = -0.05$ / $-3$ tasks vs. Submission 8's `0.20`)
- **Screenshot Reference**: [`Screenshot 2026-11-24 082028.png`](Screenshot%202026-11-24%20082028.png) (`Succeeded · Sanskar Tiwari · 1d ago · Score: 0.15 · Uploaded files: submission.zip (100 KiB)`)
- **Foundation**: [`0.2(BEST TILL NOW)/submission.zip`](../0.2%28BEST%20TILL%20NOW%29/submission.zip) / [`submission_8/submission.zip`](../submission_8/submission.zip) (`0.20` LB Best Score, `12/58` tasks)
- **ZIP Filename**: [`submission.zip`](submission.zip) (`4,193` bytes, SHA-256: `74334c3629dedc3d9ec44ede6ecd5f10460e15b6d15cdef9e46f336db1c7ebe2`)
- **Source & Tooling Files**:
  - [`files/agent.yaml`](files/agent.yaml)
  - [`files/configs/sampling.yaml`](files/configs/sampling.yaml)
  - [`files/eval_config.yaml`](files/eval_config.yaml)
  - [`files/prompts/system.md`](files/prompts/system.md)
  - [`make_submission.py`](make_submission.py)
  - [`verify_submission.py`](verify_submission.py)
  - [`kaggle_notebook.ipynb`](kaggle_notebook.ipynb)

---

## 2. Final Pre-Submission Audit Decisions (Why `8192` and `submission_8` Line 19 Were Preserved)

Submission 12 retains **100% byte-for-byte parity** with [`submission_8`](../submission_8/README.md) (`0.20`) across all three YAML configuration files (`agent.yaml`, `configs/sampling.yaml`, `eval_config.yaml`) and **49 of 53 lines** of `prompts/system.md`, modifying only 4 lines (`Lines 25, 27, 30, 34`, `+387` bytes):

1. **Preserved `max_output_tokens: 8192` (`configs/sampling.yaml`)**: During pre-submission audit, lowering `max_output_tokens` to `6144` was rejected and reverted because `EventsCompactionConfig` (`token_threshold=14336`) already compacts well below `24,576` tokens, whereas `6144 - 4096 = 2048` remaining output tokens risks truncating `<|tool_call>` tags on larger edits (`p90` patch in `tasks.jsonl` is `8,089` chars; `16/129` tasks exceed `80` added lines). Every top run in project history (`0.15`, `0.17`, `0.20`) used `8192`.
2. **Preserved `submission_8`'s 2-Strike `edit_file` Rule (Line 19)**: Reverted the split 1-strike missing-parameter rule because forbidding a retry without a quoted heredoc `<<'PY'` forces multi-line edits into `python3 -c "..."` (vulnerable to bash quoting/backslash errors), whereas `submission_8` (`0.20`) lets the model adjust and succeed via `edit_file`'s 3-tier matcher (`exact`/`flexible`/`regex`) and falls back to `python3` after 2 failures.
3. **Purged All `submission_9`/`10`/`11` Regressions**: Removed `sibling methods in the same file/class` (`103 KiB` bloat in Sub 11), `coupled site` caller sweeps (`114 KiB` bloat in Sub 10), `__getattr__ proxies`, hardcoded plugin names (`inline_snapshot`, `dirty_equals`), `openapi_*` anchoring, `git add -N -f`, `python3 - <<'PY'`, and plain-text notes outside `<think>`.
4. **Kept Only Strictly Evidence-Backed Fixes (Lines `25, 27, 30, 34`)**:
   - **Lines 25, 27, 30 (`PYTHONPATH=/workspace:/workspace/src`)**: Defeats pre-baked `.pth` `/root/repo` shadowing and fixes `src/`-layout imports (`psf/requests`, `encode/httpx`) consistently across `pytest`, `unittest`, and inline `python3 -c` (including collection-only missing-plugin fallback on Line 27, closing Sub 11's missing-`PYTHONPATH` bug).
   - **Line 34 (`python3 -m py_compile`)**: Runs in the same `run_command` as `git status --short` (zero extra tool calls; `__pycache__/` and `*.pyc` are excluded by `.git/info/exclude`) to catch syntax errors before `submit_patch`.

---

## 3. Archive Manifest (`submission_12/submission.zip`)

| File Path | Size | UNIX Mode | SHA-256 Prefix | Parity with `submission_8` (`0.20` Best) |
|---|---:|---|---|---|
| `agent.yaml` | 245 B | `0o100644` | `6ad913b0c0cb67d6` | 100% Byte-for-Byte Identical |
| `configs/sampling.yaml` | 119 B | `0o100644` | `571a934e89911734` | 100% Byte-for-Byte Identical (`temp: 0.2, out: 8192, think: 4096`) |
| `eval_config.yaml` | 94 B | `0o100644` | `1643c1f28a19f638` | 100% Byte-for-Byte Identical (`180s, 28 calls, 8 min, 80 turns`) |
| `prompts/system.md` | 7,682 B | `0o100644` | `cd23b16537405d14` | 49 / 53 lines identical (`+387` B across Lines `25, 27, 30, 34`) |

---

## 4. Exact Diff Against `submission_8` (`0.20` Best Score)

`agent.yaml`, `configs/sampling.yaml`, and `eval_config.yaml` have zero diff. Only 4 lines change in `prompts/system.md`:

```diff
--- submission_8/prompts/system.md
+++ submission_12/prompts/system.md
@@ -25 +25 @@
-- **Run ONLY Targeted Tests**: Run only the specific test method or feature keyword verifying your change (e.g. `pytest tests/test_target.py -k "test_feature" -x -q --tb=short` or `python3 -m unittest tests.test_target`). Do not run an entire large test file without `-k`, as unrelated tests in the same file may be slow or broken.
+- **Run ONLY Targeted Tests**: Run only the specific test method or feature keyword verifying your change with `PYTHONPATH=/workspace:/workspace/src` (e.g. `PYTHONPATH=/workspace:/workspace/src pytest tests/test_target.py -k "test_feature" -x -q --tb=short` or `PYTHONPATH=/workspace:/workspace/src python3 -m unittest tests.test_target`). Do not run an entire large test file without `-k`, as unrelated tests in the same file may be slow or broken.
@@ -27 +27 @@
-- **Do NOT Attempt to Fix Existing Tests**: If an unrelated test fails due to pre-existing repository issues or missing fixtures, IGNORE IT. Never spend turns attempting to repair pre-existing test failures, create test stubs, or alter test code.
+- **Do NOT Attempt to Fix Existing Tests**: If an unrelated test fails due to pre-existing repository issues or missing fixtures, IGNORE IT; if `pytest` itself fails collection solely due to missing optional plugins, verify behaviour with `PYTHONPATH=/workspace:/workspace/src python3 -c "..."` instead. Never spend turns attempting to repair pre-existing test failures, create test stubs, or alter test code.
@@ -30 +30 @@
-- Never use `write_file` for scratch or reproduction scripts (`write_file` always writes inside `/workspace`, even if given `/tmp/...`, and every untracked file left under `/workspace` becomes part of the graded patch). Run any quick reproduction or edge-case check inline via `run_command` with `python3 -c` or a `python3` heredoc writing to `/tmp`.
+- Never use `write_file` for scratch or reproduction scripts (`write_file` always writes inside `/workspace`, even if given `/tmp/...`, and every untracked file left under `/workspace` becomes part of the graded patch). Run any quick reproduction or edge-case check inline via `run_command` with `PYTHONPATH=/workspace:/workspace/src python3 -c` or a `python3` heredoc writing to `/tmp`.
@@ -34 +34 @@
-  1. Confirm with `git status --short` that only intended source files are modified (delete any untracked scratch files in `/workspace`), then call `submit_patch` immediately.
+  1. Confirm with `git status --short` and `python3 -m py_compile` on modified `.py` files that only intended source files are modified and syntax-valid (delete any untracked scratch files in `/workspace`), then call `submit_patch` immediately.
```

---

## 5. Verification Performed & Post-Evaluation Analysis (`0.15`, `9/58`)

- **Pre-Submission Local Checks (`python submission_12/verify_submission.py`)**:
  1. Archive, schema, `!include`, 100% YAML parity with `submission_8`, and historical regression checks (Subs 1–11): **Passed**.
  2. Notebook reproducibility check (`kaggle_notebook.ipynb` builds identical `submission.zip` SHA-256 `74334c3629dedc3d9ec44ede6ecd5f10460e15b6d15cdef9e46f336db1c7ebe2`): **Passed**.
  3. Subprocess `PYTHONPATH=/workspace:/workspace/src` precedence test (flat + `src/` layout vs stale shadow path) and `python3 -m py_compile` error-detection test: **Passed**.
- **Live Kaggle Outcome (`0.15`, `9/58` tasks, `100 KiB` output archive)**:
  - Despite retaining 100% YAML parity and 49/53 identical prompt lines with `submission_8` (`0.20`), `submission_12` scored **`0.15`** (`9/58`, `100 KiB` output vs. `submission_8`'s `89 KiB`), down `-3` tasks (`-0.05`) from `submission_8`.
  - **Candidate Causes**:
    1. **Stochastic `vLLM` Variance on $K = 58$**: With $\sigma \approx 1.2\text{--}1.5$ tasks on 4x L4 `vLLM` dynamic batching, a `9/58` vs. `12/58` gap (~$2\sigma$) can arise from run-to-run sampling noise alone if `submission_8`'s `0.20` sat near the upper end of its variance band.
    2. **Friction from the 4 Modified Prompt Lines (`Lines 25, 27, 30, 34`)**: Line 27's `python3 -c` escape hatch on plugin collection errors may encourage shallow inline checks in place of finding runnable tests, and Line 34's `python3 -m py_compile` step + extra prompt tokens (`+387` B) add Step 4 friction.
- **Decision / Next Step**: Created [`submission_13/submission.zip`](../submission_13/submission.zip) as an exact copy of [`0.2(BEST TILL NOW)/submission.zip`](../0.2%28BEST%20TILL%20NOW%29/submission.zip) to run an A/A replication check of the `0.20` baseline while keeping `submission_8` (`0.20`) pinned on Kaggle.
