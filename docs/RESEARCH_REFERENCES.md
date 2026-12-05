# External Research & Open-Source Solutions Reference (`RESEARCH_REFERENCES.md`)

## Sources used for attempt 18

Muhammed Idris published the exact v24 configuration and a machine-readable leaderboard record showing 0.24 for that version. It is the source for the submitted ZIP. [Gemma 4 Agent Runs](https://www.kaggle.com/datasets/muhammedidris28/gemma4-agent-runs)

Hugging Face trained LoRA adapters inside the target agent harness for Qwen3.8-27B. Attempt 18 adopted the evaluation approach and ran the two Gemma candidates without adapters. The measured development results were 30% and 20%. [Harness adapters at scale](https://huggingface.co/blog/harness-adapters-at-scale) · [Attempt 18 evidence](../submissions/submission_18/RESULT.md)

This document synthesizes our external technical research across **195+ GitHub repositories, 130+ Kaggle notebooks, 135+ Kaggle competition discussions, Paper Track empirical studies, and foundational SWE-bench literature**, structured according to Section 10 of the Master Project Prompt.

---

## 1. Critical Differences Between External Benchmarks (SWE-bench) and the Gemma 4 Competition (`swegemma`)

Before adopting any external technique, engineers must account for five fundamental architectural differences between standard **SWE-bench Verified/Lite** and the **Google Gemma 4 Developer Agent Competition (`swegemma`)**:

| Dimension | Standard SWE-bench Verified / Lite | Google Gemma 4 Competition (`swegemma` + `adk-submission`) | Engineering Implication |
|---|---|---|---|
| **Entrypoint & Execution Model** | Arbitrary Python agent loop (`agent.py`, custom Python scaffolds, AST rewriters, multi-pass trajectory reranking / Best-of-$N$ voting). | **Declarative YAML Only (`compile_submission`)**: No custom Python agent code (`importlib` is blocked). Only declarative `agent.yaml`, `.md` prompts, ADK `skills/` (`SKILL.md` + `.py` scripts invoked via `run_skill_script`), and `.safetensors` LoRA adapters are permitted. | External Python harnesses (e.g., `Agentless` or `OpenHands` Python orchestrators) cannot be imported directly; their workflows must be translated into `prompts/system.md` or ADK `skills/`. |
| **Model & Serving Stack** | Frontier proprietary models (`Claude 4.5`, `GPT-4o`) with 128k–200k context windows and unconstrained API budgets. | **Single Base Model (`gemma-4-31b-it-qat-w4a16-ct`)** served locally via `vLLM 0.19.1` on **4x NVIDIA L4 GPUs** (`max_model_len = 32768`, `tool_call_parser = "gemma4"`). | Must respect the `32,768`-token combined prompt+output ceiling, ADK's `14,336`-token `EventsCompactionConfig` trigger, and `Gemma4ToolParser`'s `<\|"\|>` delimiter quirks. |
| **Wall-Clock Budget** | Often 30–60 minutes per instance or unconstrained offline compute. | **Hard 12-Hour Total Limit Across All ~120 Evaluation Tasks** (~6 minutes average per task, or `8 min` cap with early exits averaging ~4.5 min). | Multi-agent loops, verbose SFT LoRA adapters (+29–45% latency), or full-file `pytest` sweeps can consume the 12-hour budget. Submission 6 received an unspecified system error. |
| **Container Sandbox & Test Environment** | Clean per-instance conda environments where local `pytest` mirrors grading. | **Two-Container Split (`Container A` vs. `Container B`)**: In `Container A`, `.pth` files in several images point to `/root/repo` instead of `/workspace`, and `21/129` (`16.3%`) tasks lack optional `pytest` plugins (`inline_snapshot`, `dirty_equals`) locally, while `Container B` resets test files and applies hidden `task.test_patch`. | Agent must prefix commands with `PYTHONPATH=/workspace:/workspace/src` and verify via `python3 -c` + `py_compile` when local `pytest` fails collection due to missing plugins. |
| **Patch Extraction & Protected Files** | Standard `git diff`. | `git add -N . && git diff --binary` followed by `strip_protected_files_from_patch` (stripping all `test_*.py`, `tests/`, `conftest.py`, `pytest.ini`, `pyproject.toml`, `setup.cfg`). | `write_file("/tmp/...")` strips `/` and writes into `/workspace/tmp/...` (polluting the patch), while legitimate new source files matched by `.gitignore` are dropped unless staged with `git add -N -f`. |

---

## 2. Detailed Profiles of 16 Verified Public Implementations (All 14 Required Attributes)

### 2.1. Solution 1: `M4-on-Github/Gemma4_Dev_Agent_Kaggle` (`EXP-001` through `EXP-083`)
1. **Repository / Paper Name**: `Gemma4_Dev_Agent_Kaggle` (83 Pre-Registered Controlled Experiments on `swegemma`)
2. **Source URL**: https://github.com/M4-on-Github/Gemma4_Dev_Agent_Kaggle
3. **Author / Organization**: Rain M4
4. **Architecture**: Single `LlmAgent` (`gemma-4-31b-it-qat-w4a16-ct`), 6 core tools (`run_command`, `read_file`, `edit_file`, `write_file`, `get_status`, `submit_patch`), `28 calls / 8 min`.
5. **Model Used**: `gemma-4-31b-it-qat-w4a16-ct`
6. **Tool Orchestration Strategy**: Keeps `edit_file` primary, but enforces a **1-Strike Heredoc Route (`EXP-026` / `EXP-028`)** that switches immediately to `python3 - <<'PY'` on the first `edit_file` parameter-drop failure.
7. **Repository Understanding Strategy**: Batched `git grep -n` + **Sweep Findability (`EXP-082`)** requiring a grep sweep for coupled identifiers before testing.
8. **Prompting Strategy**: Compact Contract-First prompt (`swe_coder.md`); proved in `EXP-024` that `thinking_budget: 4096` prevents the 3x surge in `edit_file` parameter loss observed at `thinking_budget: 256` (`18.2% -> 53.5%`, $p = 1.2 \times 10^{-10}$).
9. **Fine-Tuning Approach**: Prompt-only (tested and rejected sub-agents in `EXP-032/051/061/064`).
10. **Reported Performance (Verified)**: **`0.18` Public LB** (`11/58`, Kaggle Ref `57497885`); **`37.5%` (`18/48`)** on `dev-48`; `EXP-028` proved 1-strike heredoc cut lost `edit_file` calls by 75% (`67 -> 17`), cut task duration by 34s (`5.05m -> 4.48m`), and raised resolves from `12/48` to `15/48` (`+6.25%`).
11. **Compatibility with Competition**: 100% native (`Apache-2.0` license).
12. **Potential Implementation Effort**: Trivial (already integrated into `submission_10` Line 19 and Line 21).
13. **Potential Risks**: As we discovered in `submission_9`, banning `edit_file` on a simple `old_string` line mismatch is counterproductive; the 1-strike ban should apply specifically to `"mandatory input parameters are missing"`, with 1 retry allowed for simple line mismatches (as implemented in `submission_10`).
14. **How We Can Test the Technique**: Evaluated in `submission_10` (`Notebook Running`) and `EXP-01`.

---

### 2.2. Solution 2: `kapch1980/gemma4-dev-agent-paper` (`PAPER.md` & `bundles/v8b`)
1. **Repository / Paper Name**: `gemma4-dev-agent-paper` (Winnability Census & 1,807-Edit Call Audit)
2. **Source URL**: https://github.com/kapch1980/gemma4-dev-agent-paper
3. **Author / Organization**: Kapil Chopra
4. **Architecture**: Single `LlmAgent`, 6 core tools, `28 calls / 8 min`.
5. **Model Used**: `gemma-4-31b-it-qat-w4a16-ct`
6. **Tool Orchestration Strategy**: Proved that removing `edit_file` entirely (`v7c`, `0.15` LB) increased empty patches (`24 -> 30`) and failed on bash backslash quoting (`rich_3063`), whereas keeping `edit_file` primary with an `assert s.count(old) == 1` Python heredoc fallback is optimal. Also documented that `get_status` always reports `patch_size: 0` until `submit_patch` is called.
7. **Repository Understanding Strategy**: **Adjacent Convention Inspection**: identified 5 "missing-info" tasks (`fastapi_13713` `openapi_external_docs`, `fastapi_14583` deprecation warning, `fastapi_14258`) that fail unless the agent inspects sibling parameters in `__init__` (`openapi_*` prefix) and existing warnings/tests.
8. **Prompting Strategy**: `temperature: 0.2` (`0.17–0.24` LB) consistently outperformed `temperature: 1.0` (`0.12` LB on Run #9).
9. **Fine-Tuning Approach**: Evaluated self-distilled SFT LoRA (§7) and found it increased completion tokens by 50–65% (`279 -> 418–460` tok/call) and caused 12-hour Kaggle timeouts.
10. **Reported Performance (Verified)**: **`0.24` (`b024`) and `0.18` (`v8b`) Public LB** across 14 logged Kaggle submissions; `33.3%–40.0%` on `eval30`/`eval30b`.
11. **Compatibility with Competition**: 100% compatible.
12. **Potential Implementation Effort**: Trivial (adjacent convention rule integrated in `submission_10` Line 20).
13. **Potential Risks**: None when expressed concisely.
14. **How We Can Test the Technique**: Integrated in `submission_10` Line 20 (`openapi_*` prefixes, custom warning classes).

---

### 2.3. Solution 3: `SebAustin/gemma4-developer-agent` (`verracodeguacas` / `BF5` & `sound71` Study)
1. **Repository / Paper Name**: `gemma4-developer-agent` (`EXPERIMENTS.md` & `gemma-4-agent-budget-fit-single-agent`)
2. **Source URL**: https://github.com/SebAustin/gemma4-developer-agent and https://www.kaggle.com/code/verracodeguacas/gemma-4-agent-budget-fit-single-agent
3. **Author / Organization**: Seb Austin (`verracodeguacas`)
4. **Architecture**: Single `LlmAgent`, 6 core tools (`run_command`, `read_file`, `edit_file`, `write_file`, `get_status`, `submit_patch`), `28 calls / 8 min / 240s / 80 turns`.
5. **Model Used**: `gemma-4-31b-it-qat-w4a16-ct`
6. **Tool Orchestration Strategy**: Removed the 3 graph tools from `agent.yaml` and `code_analyzer` sub-agent; established the `28 calls / 8 min` Budget-Fit baseline (`submission_5`).
7. **Repository Understanding Strategy**: Direct `git grep -n` and `find tests -name`.
8. **Prompting Strategy**: Enforced Call-12 first-edit milestone; audited ADK `EventsCompactionConfig` (`token_threshold=14336`) across 71 tasks (`sound71`), proving compaction fires in `47/71` (`66.2%`) tasks at median call 16 and doubles exact-repeat tool calls from `8%` to `17%`. Also proved that pasting `{problem_description}` into `system.md` (`v6_issue_recovery`) backfires (`28/71` vs. `30/71`) by triggering compaction 2 calls earlier.
9. **Fine-Tuning Approach**: Prompt-only.
10. **Reported Performance (Verified)**: **`0.22` Public LB (`13/58`)** and **`0.18` Public LB (`11/58`)**; **`42.3%` (`30/71`)** on `sound71`; **`50.0%` (`20/40`)** on `sound40`.
11. **Compatibility with Competition**: 100% native (`Apache-2.0` license; direct ancestor of our `submission_5` through `submission_10`).
12. **Potential Implementation Effort**: Already our foundational base architecture.
13. **Potential Risks**: None.
14. **How We Can Test the Technique**: Already verified across Submissions 5, 7, 8 (`0.20`), and 10.

---

### 2.4. Solution 4: `kaitofukami/gemma4-agent-v8-shell` & `arXiv:2611.16485v1` (`SH6` & Red-Team Harness Audit)
1. **Repository / Paper Name**: `gemma4-agent-v8-shell` (`SH6`) & Extended Red-Team Evaluation Paper ([arXiv:2611.16485v1](https://arxiv.org/html/2611.16485v1))
2. **Source URL**: https://www.kaggle.com/code/kaitofukami/gemma4-agent-v8-shell and https://arxiv.org/html/2611.16485v1
3. **Author / Organization**: Kaito Fukami et al.
4. **Architecture**: Single `LlmAgent` (tested both 6-tool `BF5` and 3-tool shell-only `SH6` declaring `[run_command, get_status, submit_patch]`).
5. **Model Used**: `gemma-4-31b-it-qat-w4a16-ct`
6. **Tool Orchestration Strategy**: Discovered two critical container bugs in `swegemma`: (a) `.pth` files in `/opt/.../site-packages/` pointing to `/root/repo` instead of `/workspace`, and (b) `27/67` FastAPI tasks failing local `pytest` collection due to missing test-only wheels (`inline_snapshot`, `dirty_equals`).
7. **Repository Understanding Strategy**: Batched shell commands with `PYTHONPATH=/workspace` prefix.
8. **Prompting Strategy**: Prefix all verification commands with `PYTHONPATH=/workspace` and do not abort when local `pytest` fails collection due to missing sandbox plugins.
9. **Fine-Tuning Approach**: Evaluated SFT LoRA (§8.9) and confirmed a 29–45% decoding slowdown that caused 12-hour timeouts.
10. **Reported Performance (Verified)**: **`62.9%` (`44/70`)** vs. `BF5`'s **`52.9%` (`37/70`)** on the 70-task dev+hidden benchmark; masking broken local test runners lifted `BF5` from `17/30` to `19/30` (Table 8).
11. **Compatibility with Competition**: 100% compatible (`Apache-2.0` / `CC BY 4.0`).
12. **Potential Implementation Effort**: Trivial (`PYTHONPATH` and missing-plugin fallback are 2 sentences in `system.md`).
13. **Potential Risks**: Note that while removing `edit_file` (`SH6`) worked on the 70-task split, `kapch1980` (`v7c`) found removing `edit_file` dropped Public LB from `0.18` to `0.15` due to bash quoting errors. Thus, keeping `edit_file` primary while adopting `SH6`'s `PYTHONPATH` and missing-plugin fixes is strictly safer.
14. **How We Can Test the Technique**: Integrated in `submission_10` Lines 25, 27, 30, and upgraded to `PYTHONPATH=/workspace:/workspace/src` in `EXP-01`.

---

### 2.5. Solution 5: `Moebius1453/gemma4-dev-agent` (129-Task Container Environment Audit)
1. **Repository / Paper Name**: `Moebius1453/gemma4-dev-agent` (`docs/engineering-notes.md`)
2. **Source URL**: https://github.com/Moebius1453/gemma4-dev-agent
3. **Author / Organization**: Moebius1453
4. **Architecture**: Single `LlmAgent`, 6 core tools.
5. **Model Used**: `gemma-4-31b-it-qat-w4a16-ct`
6. **Tool Orchestration Strategy**: Standard 6 tools + dual-layout `PYTHONPATH` prefix.
7. **Repository Understanding Strategy**: Audited all 129 task containers and proved that `PYTHONPATH=/workspace` alone fixes flat-layout repos (`fastapi`, `rich`, `89.1%`), **but misses `src/`-layout repos (`psf/requests`, `encode/httpx`, `10.9%` = `14/129` tasks)** whenever `site-packages` shadows `/workspace/src`. Universal fix: **`PYTHONPATH=/workspace:/workspace/src`**.
8. **Prompting Strategy**: Prefix all `pytest` and `python3 -c` commands with `PYTHONPATH=/workspace:/workspace/src`.
9. **Fine-Tuning Approach**: Prompt-only.
10. **Reported Performance (Verified)**: **`33.3%` (`43/129`)** on full 129-task local benchmark.
11. **Compatibility with Competition**: 100% native.
12. **Potential Implementation Effort**: Trivial (+15 bytes per occurrence: appending `:/workspace/src` to `PYTHONPATH=/workspace`).
13. **Potential Risks**: Zero risk (Python simply ignores `/workspace/src` on flat repos where `src/` does not exist, and resolves `src/requests` and `src/httpx` on `src/`-layout repos).
14. **How We Can Test the Technique**: Priority #1 experiment (`EXP-01` in `FUTURE_ROADMAP.md`).

---

### 2.6. Solution 6: `Karna14314/gemma4hack` (`exp05` Untracked New-File Gate)
1. **Repository / Paper Name**: `gemma4hack` (`docs/PAPER_TRACK_DRAFT.md`, 18-Submission Kaggle Audit)
2. **Source URL**: https://github.com/Karna14314/gemma4hack
3. **Author / Organization**: Karna (`Karna14314`)
4. **Architecture**: Single `LlmAgent`, 6 core tools, `28 calls / 8 min`.
5. **Model Used**: `gemma-4-31b-it-qat-w4a16-ct`
6. **Tool Orchestration Strategy**: Discovered that `submit_patch` runs `git add -N .`, which silently drops newly created untracked source files (`11/129 = 8.5%` of tasks) if they match broad `.gitignore` patterns, and that running `git add -N -f <new_file.py>` before `submit_patch` recovers them.
7. **Repository Understanding Strategy**: `git grep -n` + `read_file`.
8. **Prompting Strategy**: Pre-submit `git status --short` + `git add -N -f` gate (`exp05`).
9. **Fine-Tuning Approach**: Prompt-only.
10. **Reported Performance (Verified)**: **`0.20` Public LB (`12/58`, Kaggle Ref `57553805`)**.
11. **Compatibility with Competition**: 100% compatible (standard `git add -N -f` flag).
12. **Potential Implementation Effort**: Trivial (integrated in `submission_10` Line 34).
13. **Potential Risks**: Agent must only run `git add -N -f` on legitimate new source files, after deleting any scratch files in `/workspace`.
14. **How We Can Test the Technique**: Integrated in `submission_10` Line 34.

---

### 2.7. Solution 7: `flexonafft` (`Budget-Aware Coding Agent v2`)
1. **Repository / Paper Name**: `gemma-4-budget-aware-coding-agent-v2`
2. **Source URL**: https://www.kaggle.com/code/flexonafft/gemma-4-budget-aware-coding-agent-v2
3. **Author / Organization**: `flexonafft`
4. **Architecture**: Single `LlmAgent`, 6 core tools, `28 calls / 7 min / 240s`, `max_output_tokens: 6144`.
5. **Model Used**: `gemma-4-31b-it-qat-w4a16-ct`
6. **Tool Orchestration Strategy**: Batched shell exploration (`;`), 2-failure Python edit fallback, and `max_output_tokens: 6144` (reclaiming +2,048 prompt tokens before vLLM's 32,768 limit).
7. **Repository Understanding Strategy**: Parallel code-path inspection (`sync`/`async`, base/subclass) before testing.
8. **Prompting Strategy**: "Anytime Patch Insurance" (requiring a source edit in the working tree by Call 10–12).
9. **Fine-Tuning Approach**: Prompt-only.
10. **Reported Performance (Verified)**: **`0.22` Public LB (`13/58`, Rank 19)**.
11. **Compatibility with Competition**: 100% native (`CC BY 4.0`).
12. **Potential Implementation Effort**: Trivial (`max_output_tokens: 6144` is a 1-line change in `configs/sampling.yaml`).
13. **Potential Risks**: None when tested in isolation (`EXP-03`).
14. **How We Can Test the Technique**: Controlled single-variable experiment `EXP-03` in `FUTURE_ROADMAP.md`.

---

### 2.8. Solution 8: `muhammedidris28` (`agents/v24`) & `honghanhhh` (`Contract-First`)
1. **Repository / Paper Name**: `muhammedidris28` `v24` (audited in `M4-on-Github` `EXP-016`) & `honghanhhh/gemma-4-baseline-lb-0-24`
2. **Source URL**: https://www.kaggle.com/code/honghanhhh/gemma-4-baseline-lb-0-24 and https://github.com/fatu/gemma4-dev-agent
3. **Author / Organization**: Muhammed Idris / `honghanhhh` / `fatu`
4. **Architecture**: Single `LlmAgent`, 6 core tools, `28 calls / 8 min / 240s`.
5. **Model Used**: `gemma-4-31b-it-qat-w4a16-ct`
6. **Tool Orchestration Strategy**: Contract-First inline `python3 -c` reproduction (forbidding standalone `/tmp/repro.py` files, which `EXP-009` showed consume 27.3% of wall-clock time).
7. **Repository Understanding Strategy**: Single compound Turn-1 shell call (`git status --short; git grep -n ...`).
8. **Prompting Strategy**: `v24` used `temperature: 1.0, top_p: 0.95, top_k: 64` to escape greedy tool loops, whereas `v19` used `temperature: 0.2`.
9. **Fine-Tuning Approach**: Prompt-only (`fatu` also tested QLoRA on E2B/E4B/31B and documented copy loops in `RESULTS.md`).
10. **Reported Performance (Verified)**: **`0.24` Public LB (`14/58`, Rank 3)** on peak draw (`0.18` on `v19` @ `temp: 0.2`; replications of `v24` scored `0.15–0.18` due to higher variance at `temp: 1.0`).
11. **Compatibility with Competition**: 100% native (`Apache-2.0`).
12. **Potential Implementation Effort**: Trivial (`configs/sampling.yaml`).
13. **Potential Risks**: High run-to-run variance at `temperature: 1.0` (`kapch1980` saw a drop to `0.12` at `temp: 1.0`, and `fatu` observed draws of `0.24`, `0.18`, `0.15`).
14. **How We Can Test the Technique**: Reserve as an optional high-variance tail-upside experiment (`EXP-06`) only after locking in a `temperature: 0.2` score $\ge 0.22$.

---

### 2.9. Solutions 9–16: Additional Verified Open-Source & Research Implementations

| # | Repository / Paper & URL | Author | Architecture & Model | Key Technical Strategy | Verified Score | Compatibility & Effort |
|---|---|---|---|---|---|---|
| **9** | **`Aeterna-Data-AI-ML-Research/Kaggle-Gemma-4-Developer-Agent-Competition`** (https://github.com/Aeterna-Data-AI-ML-Research/Kaggle-Gemma-4-Developer-Agent-Competition) | Dawidhanitra | 9 architectures audited across 1,350 episodes on `gemma-4-31b-it-qat-w4a16-ct` | Proved gold-file localization is already `89%` (`47/52`) on empty-diff timeouts; passing rollouts edit 59s earlier with shorter `<think>` turns. | Local `27.1%` (`129` tasks) | 100% compatible; validates our concise `<think>` + Call 10–12 edit rules. |
| **10** | **`lspecian/gemma4-moving-failures`** (https://github.com/lspecian/gemma4-moving-failures) | Lucas Specian | Single `LlmAgent` + `repo-tools` ADK skill (`flow.py`, `edit.py`, `search.py`) on `31b-qat` | 6,000-run study across 118 experiments; showed fixing one stage shifts failures to the next stage unless localization, editing, and verification are fixed together. | **`0.24` LB** (`14/58`); `43.4%` (`49/113`) local | 100% native (`MIT`); supports holistic stage coverage. |
| **11** | **`fjcarmona78/gemma4-agent-noise-study`** (https://github.com/fjcarmona78/gemma4-agent-noise-study) | F. J. Carmona | Single `LlmAgent` (`31b-qat`) with pre-submit hygiene & `noedit` ablations | Restoring accidentally modified test files (`git checkout -- <test_file>`) and forbidding `git reset`/`git checkout` on modified source files before `submit_patch`. | **`0.20` LB** (`12/58`, 15 logged Ref IDs) | 100% native (`Apache-2.0`); tested in `EXP-02`. |
| **12** | **`msingatullin/gemma-4-developer-agent`** (https://github.com/msingatullin/gemma-4-developer-agent) | M. Singatullin | Single `LlmAgent` (`31b-qat`) + `ast.parse` symbol slicer & `py_compile` gate | Enforces `python3 -m py_compile` syntax verification before `submit_patch` so syntax errors never invalidate a patch. | **`69.4%` (`25/36`)** stratified local | 100% native (`Apache-2.0`); integrated in `submission_10` & `EXP-02`. |
| **13** | **`zzgtylors/graphloc-end-to-end-gemma-4-agent-skill` & `Yuxiang-Ren-HUB/gemma4-graph-toolkit-audit`** (https://github.com/Yuxiang-Ren-HUB/gemma4-graph-toolkit-audit) | zzgtylors / Yuxiang Ren | Offline Python AST + BM25 + PPR `GraphLoc` skill (`31b-qat`) | Proved `swegemma` 0.2.7's graph builder missed **158 `AsyncFunctionDef` nodes** across `fastapi` and `httpx`, explaining why built-in graph tools fail on async endpoints. | Fixes 158 missing async graph nodes | 100% compatible (`Apache-2.0`); confirms why built-in graph tools must stay disabled. |
| **14** | **`dmitriigluzdov` Public Gemma 4 LoRA Kit** (referenced in `lora/LORA_PLAN.md`) | Dmitrii Gluzdov / Nebius | 103 resolved `gemma-4-31b-it` call-level trajectories across 55 SWE-rebench tasks (52 repos) | Call-by-call native format with preserved `<\|channel>thought...<channel\|>` tokens (`CC BY 4.0`), compatible with `lora/trajectories_to_sft.py`. | Training dataset (55 tasks) | 100% compatible (`CC BY 4.0`), subject to `lora/LORA_PLAN.md` Gate 1. |
| **15** | **`SWE-agent/mini-swe-agent`** (https://github.com/SWE-agent/mini-swe-agent) | Princeton / SWE-agent Team | Minimal bash-only agent (~100 lines Python, model-agnostic) | Demonstrates that stateless bash execution (`subprocess.run`) with strict output truncation avoids stateful tool-schema parser bugs. | `>74%` on SWE-bench Verified (with frontier models) | Directly inspired our 1-strike `python3 - <<'PY'` heredoc fallback (`MIT`). |
| **16** | **`OpenAutoCoder/Agentless`** (https://github.com/OpenAutoCoder/Agentless) | UIUC / OpenAutoCoder | 3-phase pipeline: Hierarchical Localization -> Search/Replace Repair -> Regression Validation | Proved that localized search/replace patches (`old_string` -> `new_string`) with syntax/regression checks outperform complex agent loops on tight budgets. | `50.8%` SWE-bench Verified (GPT-4o) | Directly informs our 4-step `Locate -> Implement -> Verify -> Submit` prompt (`MIT`). |

---

## 3. Research Prioritization Matrix (Categories A, B, and C)

### Category A: High-Potential Techniques (Worth Testing Immediately)
1. **Dual-Layout `PYTHONPATH=/workspace:/workspace/src` + Single-Quoted Heredoc Verification (`Moebius1453`, `SH6`, `kapch1980`)**:
   - Fixes `.pth` `/root/repo` shadowing on the `89.1%` flat repos AND `site-packages` shadowing on the `10.9%` (`14/129`) `src/`-layout repos (`requests`, `httpx`), while preventing bash backslash mangling (`rich_3063`).
2. **Split 1-Strike / 2-Strike `edit_file` Recovery (`M4-on-Github` `EXP-026/028` + `submission_10`)**:
   - Immediate switch to `python3 - <<'PY'` on `"mandatory input parameters are missing"` (saving 75% of wasted `edit_file` calls), while preserving 1 re-read + `edit_file` retry on simple `old_string` match failures.
3. **Adjacent Class Naming/Warning Conventions (`openapi_*`) & Coupled Caller Wiring (`kapch1980` + `M4-on-Github` `EXP-082`)**:
   - Targets the #1 loss class on 31B (`27.1%` partial fixes) and the `17.8%` (`23/129`) tasks with unstated identifiers in `test_patch`.
4. **Pre-Submit Workspace Hygiene (`git status --short`, `py_compile`, `git add -N -f <new_file>`, `git checkout -- <test_file>`) (`Karna14314` `exp05`, `fjcarmona78`, `msingatullin`)**:
   - Protects the `8.5%` (`11/129`) new-file tasks from `.gitignore` drops and ensures zero syntax errors or accidental test modifications invalidate a patch.

### Category B: Experimental Techniques (Require Controlled Single-Variable A/B Testing)
1. **`max_output_tokens: 6144` Context Headroom Adjustment (`flexonafft` `0.22` LB, `fatu` `ab1`)**:
   - Reclaims `+2,048` input prompt tokens before vLLM's 32,768 limit (`26,624` vs. `24,576`). Must be tested in isolation on the clean 53-line prompt (`EXP-03`) rather than bundled with prompt bloat as in `submission_9`.
2. **Moderate Sampling Entropy (`temperature: 0.4–1.0, top_k: 64`) for Second Final Submission Slot (`muhammedidris28` `v24` `0.24` LB)**:
   - Breaks greedy tool-call loops and increases single-draw tail upside, at the cost of higher run-to-run variance. Suitable only as a secondary diversity submission once a `temperature: 0.2` submission is locked at $\ge 0.20\text{--}0.22$.
3. **On-Policy Rejection-Sampled / Length-Gated LoRA Adapter (`r=16, lora_alpha=16`, `lora/LORA_PLAN.md`)**:
   - Requires passing Gate 1 on local 4x L4 / H100 Docker evaluation ($\ge +3/48$ held-out repo gain, copy-loop rate $< 10\%$, completion tokens/turn $\le 280$, total 120-task runtime $< 10$ hours) before spending a Kaggle submission.

### Category C: Low-Priority / Rejected Techniques (Incompatible, Expensive, or Proven Harmful)
1. **Multi-Agent Hierarchies (`SequentialAgent`, `ParallelAgent`, `AgentTool` Sub-Agents)**: Proven to score `0.08` in `submission_4` and rejected across `EXP-032/051/061/064`.
2. **Built-In Code Graph Tools (`get_code_neighbors`, `search_similar_code`, `get_code_subgraph`)**: Miss 158 `AsyncFunctionDef` nodes, fail on keyword queries, and waste turns (`0.13 -> 0.15` jump when removed in `submission_5`).
3. **Plain-Text Status/Progress Notes Outside `<think>` (`STATE:` in `submission_3`, `Compaction-Safe Progress Note` in `submission_9`)**: Induce text-only turn stops without tool calls and regressed `submission_9` from `0.20` to `0.17`.
4. **Removing `edit_file` Completely (`noedit` / Shell-Only Edits)**: Tested by `kapch1980` (`v7c`) and dropped Public LB from `0.18` to `0.15` due to increased empty patches (`24 -> 30`).
5. **Pasting `{problem_description}` into `prompts/system.md`**: Raises `adk-submission` brace interpolation errors and triggers Turn-15 compaction 2 calls earlier (`SebAustin` `v6_issue_recovery`).
6. **Two-Stage Full-File Pytest Without `-k` or Pre-Submit `git diff` Dumps**: Identified as a potential runtime risk when investigating submission 6.
7. **Calling `submit_patch()` Early ("Submit Early and Again Later")**: `swegemma` (`HARNESS_README.md` §5.3) terminates the agent loop immediately as soon as the turn containing `submit_patch()` finishes!
