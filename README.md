# Google Gemma 4 Developer Agent Competition — Master Research & Forensic Documentation

**Attempt 18 is submitted.** Kaggle lists **S18 V24 Reference Agent – Version 1**, entry **59204681**. The submitted v24 agent passed **3/10 (30%)** in development. The experimental candidate passed **2/10 (20%)**. Attempt 17 scored **0.13** officially, and attempt 8 holds the recorded team best of **0.20** through attempt 17. [Attempt 18 and current score](submission_18/README.md) · [Submitted ZIP](submission_18/submitted/submission.zip)

## 1. Competition Overview and Project Objective

- **Competition**: [Google - The Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview) (Hosted by Google DeepMind on Kaggle)
- **Official Links**:
  - [Overview](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview) | [Rules](https://www.kaggle.com/competitions/gemma-4-developer-agent/rules) | [Data](https://www.kaggle.com/competitions/gemma-4-developer-agent/data) | [Code](https://www.kaggle.com/competitions/gemma-4-developer-agent/code) | [Discussions](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion) | [Models](https://www.kaggle.com/competitions/gemma-4-developer-agent/models)
- **Authoritative Harness Reference**: [`gemma-4-developer-agent/HARNESS_README.md`](gemma-4-developer-agent/HARNESS_README.md) (`swegemma` + `adk-submission` + `adk-eval-core`)
- **Primary Objective**: Build an autonomous software engineering agent powered by a single supported quantized Gemma 4 model (`gemma-4-31b-it-qat-w4a16-ct`, `gemma-4-12b-it-qat-w4a16-ct`, `gemma-4-e4b-it-qat-w4a16-ct`, or `gemma-4-e2b-it-qat-w4a16-ct`) capable of independently navigating unfamiliar Python repositories, diagnosing bugs or feature specifications, running targeted verification inside air-gapped Docker sandboxes, and submitting unified git diffs (`submit_patch`) that pass hidden maintainer test suites (`task.test_patch`).

### Core Competition & Hardware Constraints

| Constraint Category | Enforced Competition Specification |
|---|---|
| **Compute Hardware** | `4 x NVIDIA L4 GPUs` (`24 GB` VRAM/GPU = `96 GB` total VRAM), `vLLM 0.19.1` (`tensor_parallel_size=4`, `max_model_len=32768`, `tool_call_parser="gemma4"`, `reasoning_parser="gemma4"`). |
| **Container Sandboxes** | Two-phase hermetic evaluation (`Container A` for agent execution, `Container B` for verification), `4 GiB` RAM, `2 vCPUs`, `network_mode="none"` (100% offline/air-gapped). |
| **Total Execution Budget** | **12 hours maximum wall-clock runtime** across all evaluation tasks (`~120` tasks total; `K = 58` tasks on the Public Leaderboard split), including container setup but excluding Phase 2 patch verification. |
| **Evaluation Metric** | Binary `PASS/FAIL` per task (`pytest` exit code `0` + JUnit XML validation of `FAIL_TO_PASS` and `PASS_TO_PASS` tests). Public LB score is truncated to 2 decimal places: $\text{Score} = \lfloor 100 \times k / 58 \rfloor / 100$. |
| **Submission Contract** | Declarative-only ZIP archive (`submission.zip`, unpacked size `< 3 GiB`) with `agent.yaml` at the root (`0o100644` permissions). Supports prompts (`.md`), sampling/eval configs (`.yaml`), sub-agents, ADK `skills/`, and `.safetensors` PEFT LoRA adapters (`max_lora_rank <= 128`). |

---

## 2. Project Directory Structure and Documentation Sitemap

```text
Google Gemma 4/
│
├── README.md                                 # Main project entry point, sitemap, and update policy
├── SUBMISSION_COMPARISON.md                  # Submission comparison through attempt 18, diffs & statistics
├── EXPERIMENT_EVOLUTION.md                   # Chronological evolution & answers to 16 forensic questions
├── BEST_MODEL_ANALYSIS.md                    # Deep technical dissection of the 0.20 best solution
├── ROOT_CAUSE_ANALYSIS.md                    # Issue-level 14-category failure audit & post-mortems
├── FUTURE_ROADMAP.md                         # Prioritized controlled experiments (EXP-00 to EXP-07)
├── RESEARCH_REFERENCES.md                    # External research across 195+ repos & Paper Track studies
├── OSINT_RESEARCH_REPORT.md                  # Detailed competitive intelligence & leaderboard audit
├── Screenshot 2026-11-21 110233.png          # Master Kaggle Submissions tab screenshot (all 10 runs)
│
├── 0.2(BEST TILL NOW)/                       # Preserved untouched baseline (Score: 0.20, 12/58 tasks)
│   ├── README.md                             # Best Score baseline documentation & full source listing
│   └── submission.zip                        # Verified 0.20 archive (sha256=9303f266cb8c258d...)
│
├── submission_1/                             # Sub 1 (Sanskar Tiwari, 2026-10-25) -> Score: 0.13 (8/58)
│   ├── README.md
│   ├── Screenshot 2026-11-21 105333.png
│   └── submission.zip
│
├── submission_2/                             # Sub 2 (Sanskar Tiwari, 2026-10-27) -> Score: 0.13 (8/58)
│   ├── README.md
│   ├── Screenshot 2026-11-21 105431.png
│   └── submission.zip
│
├── submission_3/                             # Sub 3 (Mridul Bansal, 2026-11-05)  -> Score: 0.12 (7/58)
│   ├── README.md
│   ├── Screenshot 2026-11-21 105509.png
│   └── submission.zip
│
├── submission_4/                             # Sub 4 (Sanskar Tiwari, 2026-11-06) -> Score: 0.08 (5/58)
│   ├── README.md
│   ├── Screenshot 2026-11-21 105557.png
│   └── submission.zip
│
├── submission_5/                             # Sub 5 (Mridul Bansal, 2026-11-07)  -> Score: 0.15 (9/58)
│   ├── README.md
│   ├── Screenshot 2026-11-21 105645.png
│   └── submission.zip
│
├── submission_6/                             # Sub 6 (Srujan Satav, 2026-11-09)   -> Kaggle Error (>12h)
│   ├── README.md
│   ├── Screenshot 2026-11-21 105802.png
│   └── submission.zip
│
├── submission_7/                             # Sub 7 (Sanskar Tiwari, 2026-11-17) -> Score: 0.17 (10/58)
│   ├── README.md
│   ├── Screenshot 2026-11-21 105837.png
│   └── submission.zip
│
├── submission_8/                             # Sub 8 (Sanskar Tiwari, 2026-11-18) -> Score: 0.20 (12/58, BEST)
│   ├── README.md
│   ├── Screenshot 2026-11-21 105914.png
│   └── submission.zip
│
├── submission_9/                             # Sub 9 (Sanskar Tiwari, 2026-11-19) -> Score: 0.17 (10/58)
│   ├── README.md
│   ├── Screenshot 2026-11-21 105957.png
│   └── submission.zip
│
├── submission_10/                            # Sub 10 (Sanskar Tiwari, 2026-11-20) -> Score: 0.17 (10/58)
│   ├── README.md
│   ├── Screenshot 2026-11-21 150651.png
│   ├── files/                                # Source YAML & system.md files for Submission 10
│   ├── make_submission.py                    # Reproducible deterministic ZIP builder
│   ├── verify_submission.py                  # 12-point historical error torture suite & GPU simulator
│   ├── kaggle_notebook.ipynb                 # Single-cell Kaggle submission notebook
│   └── submission.zip                        # Surgical v10 archive (sha256=b2c8096f3f417b04...)
│
├── submission_11/                            # Sub 11 (Sanskar Tiwari, 2026-11-21) -> Score: 0.13 (8/58, ~26h)
│   ├── README.md
│   ├── Screenshot 2026-11-22 223926.png
│   ├── files/                                # Source YAML & system.md files for Submission 11
│   ├── make_submission.py                    # Reproducible deterministic ZIP builder
│   ├── verify_submission.py                  # 22-point verification & synthetic audit script
│   ├── kaggle_notebook.ipynb                 # Single-cell Kaggle submission notebook
│   └── submission.zip                        # Sub 11 archive (sha256=fa8c667b5d99ea19...)
│
├── submission_12/                            # Sub 12 (Sanskar Tiwari, 2026-11-22) -> Score: 0.15 (9/58, 100 KiB)
│   ├── README.md
│   ├── Screenshot 2026-11-24 082028.png
│   ├── files/                                # Source YAML & system.md files for Submission 12
│   ├── make_submission.py                    # Deterministic ZIP builder & notebook sync
│   ├── verify_submission.py                  # Schema, regression, notebook, PYTHONPATH & py_compile suite
│   ├── kaggle_notebook.ipynb                 # Single-cell Kaggle submission notebook
│   └── submission.zip                        # Verified Sub 12 archive (sha256=74334c3629dedc3d...)
│
├── submission_13/                            # Sub 13 (Evaluated 2026-11-24) -> Score: 0.13 (8/58, 234 KiB; 0.20 Copy)
│   ├── README.md
│   ├── Screenshot 2026-11-27 101911.png
│   └── submission.zip                        # Exact copy of 0.2(BEST TILL NOW) (sha256=9303f266cb8c258d...)
│
├── submission_14/                            # Sub 14 (Evaluated 2026-11-25) -> Score: 0.12 (7/58, 92 KiB; 0.20 Copy)
│   ├── README.md
│   ├── Screenshot 2026-11-27 101952.png
│   └── submission.zip                        # Exact copy of 0.2(BEST TILL NOW) (sha256=9303f266cb8c258d...)
│
├── submission_15/                            # Sub 15 (2026-11-27) -> Score 0.13 (649-Token Release)
│   ├── README.md
│   ├── FINAL_VERDICT.md
│   ├── files/                                # Source YAML & 3,307 B system.md files for Submission 15
│   ├── make_submission.py                    # Deterministic ZIP builder & notebook sync
│   ├── verify_submission.py                  # Compiler, schema & release verifier
│   ├── kaggle_notebook.ipynb                 # Single-cell Kaggle submission notebook
│   └── submission.zip                        # Verified Sub 15 archive (sha256=507874ddba937d73...)
│
├── submission_16/                            # Exact repeat of attempt 8, scored 0.13
├── submission_17/                            # 3/10 development issues, scored 0.13
├── submission_18/                            # Benchmark records and submission receipt
│   └── submitted/submission.zip              # Exact v24 archive sent to Kaggle
│
├── gemma-4-developer-agent/                  # Official competition dataset, harness docs & starter kit
│   ├── HARNESS_README.md
│   ├── tasks.jsonl                           # 129 public benchmark tasks (fastapi, rich, requests, httpx)
│   ├── sample_submission/                    # Official starter kit baseline
│   ├── graphs/                               # 127 precomputed AST/call graph JSONs
│   ├── embeddings/                           # 127 precomputed node embedding NPZ archives
│   ├── sandbox/                              # Container setup scripts
│   └── wheels/                               # Offline Python wheelhouse
│
└── lora/                                     # PEFT LoRA SFT data conversion, packaging & vLLM verification
    ├── LORA_PLAN.md
    ├── sft_common.py
    ├── trajectories_to_sft.py
    ├── package_lora_submission.py
    └── check_vllm_adapter.py
```

---

## 3. Historical Submission List and Score Progression

The table follows the team's Kaggle entry history. [Kaggle submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

| Sub # | Folder & README Link | Submitter | Date | Architecture & Key Changes | Per-Task Budget | Public LB Score | Evidence |
|---:|---|---|---|---|---|---:|---|
| **1** | [`submission_1/README.md`](submission_1/README.md) | Sanskar Tiwari | 2026-10-25 | Single `LlmAgent` (`swe_fix_agent`), **9 tools** (incl. 3 graph tools), `temp: 0.3, out: 12288, think: 4096`, 25-line maintainer prompt (`4,020` B) | `50 calls · 6 min · 120s` | **`0.13`** (`8/58`) | [`Screenshot`](submission_1/Screenshot%202026-11-21%20105333.png) |
| **2** | [`submission_2/README.md`](submission_2/README.md) | Sanskar Tiwari | 2026-10-27 | Single `LlmAgent`, **9 tools**, slashed `thinking_budget: 768`, `out: 8192`, 19-line "Edit Early" prompt (`2,905` B) with Call-15 edit deadline | `50 calls · 6 min · 120s` | **`0.13`** (`8/58`) | [`Screenshot`](submission_2/Screenshot%202026-11-21%20105431.png) |
| **3** | [`submission_3/README.md`](submission_3/README.md) | Mridul Bansal | 2026-11-05 | `falsify_clock_agent`, **9 tools**, `temp: 0.2, out: 6144, think: 2048`; 6-stage ceremony writing `/tmp/contract.txt` & `/tmp/repro.py` via `write_file` | `28 calls · 5 min · 120s` | **`0.12`** (`7/58`) | [`Screenshot`](submission_3/Screenshot%202026-11-21%20105509.png) |
| **4** | [`submission_4/README.md`](submission_4/README.md) | Sanskar Tiwari | 2026-11-06 | Multi-Agent: `SequentialAgent` -> `ParallelAgent` (`scout_locate` + `scout_spec`) -> `fixer` (`6,567` B ZIP, 11 files); authored key rules in `fixer.md` | `30 calls · 7 min · 240s` | **`0.08`** (`5/58`) | [`Screenshot`](submission_4/Screenshot%202026-11-21%20105557.png) |
| **5** | [`submission_5/README.md`](submission_5/README.md) | Mridul Bansal | 2026-11-07 | **Breakthrough Base**: Single `LlmAgent` (`swe_agent`), **6 core tools** (3 graph tools removed from `agent.yaml`), `temp: 0.2, out: 8192, think: 4096` (`4,531` B) | `28 calls · 8 min · 240s` | **`0.15`** (`9/58`) | [`Screenshot`](submission_5/Screenshot%202026-11-21%20105645.png) |
| **6** | [`submission_6/README.md`](submission_6/README.md) | Srujan Satav | 2026-11-09 | Sub 5 + `edit_file` arg order + 2-strike fallback + **2-stage full-file `pytest` (no `-k`)** + `git diff` + `0o600` ZIP permissions (`6,803` B) | `28 calls · 8 min · 240s` | **`Kaggle Error`** (>12h) | [`Screenshot`](submission_6/Screenshot%202026-11-21%20105802.png) |
| **7** | [`submission_7/README.md`](submission_7/README.md) | Sanskar Tiwari | 2026-11-17 | Sub 5 + `;` command batching + PR-title grep + parallel code paths + heredoc fallback + `/tmp` `write_file` warning + `git status --short` (`6,410` B) | `28 calls · 8 min · 240s` | **`0.17`** (`10/58`) | [`Screenshot`](submission_7/Screenshot%202026-11-21%20105837.png) |
| **8** | [`submission_8/README.md`](submission_8/README.md) & [`0.2(BEST TILL NOW)/README.md`](0.2%28BEST%20TILL%20NOW%29/README.md) | Sanskar Tiwari | 2026-11-18 | **Best Performing Solution**: Sub 7 + concise 1–4 sentence `<think>` + `edit_file` arg order + mandatory 50–100 line read-before-edit + 2-strike fallback + `docs_src/` variants + `-k` filter (`7,295` B) | `28 calls · 8 min · 180s` | **`0.20`** (`12/58`) | [`Screenshot`](submission_8/Screenshot%202026-11-21%20105914.png) |
| **9** | [`submission_9/README.md`](submission_9/README.md) | Sanskar Tiwari | 2026-11-19 | Sub 8 + 9 bundled OSINT changes: plain-text progress note outside `<think>`, 11-line code block, 1-strike ban on line mismatch, `out: 6144, top_k: 64` (`9,528` B) | `28 calls · 8 min · 180s` | **`0.17`** (`10/58`) | [`Screenshot`](submission_9/Screenshot%202026-11-21%20105957.png) |
| **10** | [`submission_10/README.md`](submission_10/README.md) | Sanskar Tiwari | 2026-11-20 | **Surgical v10**: Restored Sub 8 (`0.20`) configs + 7 modified lines (`1-strike` missing-param heredoc, caller-site sweep, `openapi_*` & nearby tests, `PYTHONPATH=/workspace`, `git add -N -f`) (`8,154` B) | `28 calls · 8 min · 180s` | **`0.17`** (`10/58`) | [`Screenshot`](submission_10/Screenshot%202026-11-21%20150651.png) |
| **11** | [`submission_11/README.md`](submission_11/README.md) | Sanskar Tiwari | 2026-11-21 | Sub 8 configs + 6 prompt edits (`sibling methods in the same file/class`, `__getattr__` proxies, `inline_snapshot`/`dirty_equals`, `PYTHONPATH=/workspace:/workspace/src` on Lines 25/30 but omitted on Line 27 `python3 -c`) (`7,692` B) | `28 calls · 8 min · 180s` | **`0.13`** (`8/58`, ~26h) | [`Screenshot`](submission_11/Screenshot%202026-11-22%20223926.png) |
| **12** | [`submission_12/README.md`](submission_12/README.md) | Sanskar Tiwari | 2026-11-22 | Sub 8 (`0.20`) 100% YAML parity (`out: 8192`) + 49/53 identical prompt lines; consistent `PYTHONPATH=/workspace:/workspace/src` across Lines 25/27/30 + Line 27 `python3 -c` fallback + `python3 -m py_compile` gate (`7,682` B, `100 KiB` output) | `28 calls · 8 min · 180s` | **`0.15`** (`9/58`) | [`Screenshot`](submission_12/Screenshot%202026-11-24%20082028.png) |
| **13** | [`submission_13/README.md`](submission_13/README.md) | Sanskar Tiwari | 2026-11-24 | Exact byte-for-byte copy of `0.2(BEST TILL NOW)/submission.zip` (`4,086` B, `234 KiB` output) for `0.20` A/A variance replication | `28 calls · 8 min · 180s` | **`0.13`** (`8/58`) | [`Screenshot`](submission_13/Screenshot%202026-11-27%20101911.png) |
| **14** | [`submission_14/README.md`](submission_14/README.md) | Sanskar Tiwari | 2026-11-25 | Second exact byte-for-byte copy of `0.2(BEST TILL NOW)/submission.zip` (`4,086` B, `92 KiB` output) | `28 calls · 8 min · 180s` | **`0.12`** (`7/58`) | [`Screenshot`](submission_14/Screenshot%202026-11-27%20101952.png) |
| **15** | [Attempt 15](submission_15/README.md) | Sanskar Tiwari | 2026-11-27 | Compact prompt and guarded edit recovery | 28 calls · 8 min · 180 s | **0.13** | [Score](submission_15/Screenshot%202026-11-29%20193729.png) |
| **16** | [Attempt 16](submission_16/README.md) | Sanskar Tiwari | 2026-11-28 | Byte-identical repeat of attempt 8 | 28 calls · 8 min · 180 s | **0.13** | [Score](submission_16/Screenshot%202026-11-30%20090257.png) |
| **17** | [Attempt 17](submission_17/README.md) | Sanskar Tiwari | 2026-11-30 | Shorter time and thinking budgets, 3/10 development passes | 28 calls · 5 min · 90 s | **0.13** | [Score](submission_17/Screenshot%202026-12-01%20163100.png) |
| **18** | [Attempt 18](submission_18/README.md) | Sanskar Tiwari | 2026-12-01 | Muhammed Idris's v24, 3/10 development passes | 28 calls · 8 min · 240 s | **Pending** | [Receipt 59204681](submission_18/result.json) |

---

## 4. Major Milestones, Important Discoveries, and Known Issues

### Major Project Milestones
1. **Milestone 1 — Initial Single-Agent Baseline (`Submission 1`, 2026-10-25, Score `0.13`)**: Removed the starter kit's 1-minute toy cap, `code_analyzer` sub-agent, and zero-weight LoRAs to solve `8/58` tasks.
2. **Milestone 2 — 6-Tool "Budget-Fit" Breakthrough (`Submission 5`, 2026-11-07, Score `0.15`)**: Undeclared the 3 code-graph tools in `agent.yaml` and standardized the `28 calls / 8 min` single-agent configuration, jumping `+0.07` (`+4` tasks) over Submission 4's multi-agent `0.08`.
3. **Milestone 3 — Batched Exploration & Heredoc Recovery (`Submission 7`, 2026-11-17, Score `0.17`)**: Added `;` command batching, parallel code-path updates, `write_file("/tmp")` protection, and `python3` heredoc fallback to reach `10/58` tasks.
4. **Milestone 4 — Verified `0.20` Tier-2 Peak (`Submission 8` / `0.2(BEST TILL NOW)`, 2026-11-18, Score `0.20`)**: Added `edit_file` argument order, mandatory 50–100 line read-before-edit, concise 1–4 sentence `<think>` discipline, and `docs_src/` multi-variant synchronization to reach `12/58` tasks (Top ~11% of 5,940 teams, within 2 tasks of the `0.24` global leaderboard ceiling).
5. **Milestone 5 — Post-`0.20` Forensics & A/A Variance Discovery (`Submissions 9–14`, 2026-11-19 to 2026-11-26)**: Audited why `submission_9` (`0.17`), `submission_10` (`0.17`), `submission_11` (`0.13`), and `submission_12` (`0.15`) dropped, and ran two exact byte-for-byte replications of `0.2(BEST TILL NOW)/submission.zip` (`submission_13`: `0.13` / `8/58` / `234 KiB`; `submission_14`: `0.12` / `7/58` / `92 KiB`), proving `submission_8`'s `8 min / 28 call` configuration carries wide variance and runs tight against the 12-hour Phase 1 edge.
6. **Milestone 6 — Optimized Release Candidate ([`submission_15`](submission_15/README.md), 2026-11-27)**: Engineered `submission_15/submission.zip` (`2,387` B, `sha256=507874ddba937d73...`) restoring 100% YAML parity with `submission_8` (`28 calls / 8 min / 180s`) alongside a compact 649-token (`3,307` B) `system.md`, `PYTHONPATH="/workspace:/workspace/src:$PYTHONPATH"`, adjusted-anchor + Python replacement fallback, and full audit/smoke reports.

7. **Attempt 18, December 1.** The team compared two agents on four Kaggle L4 GPUs and submitted the faster candidate with one additional verified fix. [Benchmark results](submission_18/RESULT.md)

### Important Technical Discoveries
1. **Why Undeclaring the 3 Graph Tools in `agent.yaml` Matters**: In `swegemma`, `_extract_declared_tools(agent)` inspects `agent.yaml` before building the initial user prompt. Removing `get_code_neighbors`, `search_similar_code`, and `get_code_subgraph` from `agent.yaml` suppresses Section 6 (`## Code Intelligence Tools`) from the user prompt and eliminates graph tool failures (including the 158 missing `AsyncFunctionDef` nodes in `swegemma` 0.2.7).
2. **The `write_file("/tmp/...")` Path-Stripping Trap**: `swegemma/tools/workspace.py` strips leading `/` on all file tool paths, so `write_file("/tmp/repro.py", ...)` writes `/workspace/tmp/repro.py` into the repository working tree (where `submit_patch`'s `git add -N .` includes it in the graded patch, while `run_command("python /tmp/repro.py")` fails with `FileNotFoundError`).
3. **Why `submission_8`'s 2-Strike `edit_file` Rule (`0.20`) Beats 1-Strike Heredoc Bans (`submission_7`, `9`, `10` [`0.17`])**: `swegemma`'s `edit_file` uses `adk-eval-core`'s 3-tier (`exact` / `flexible` whitespace-stripped line match with automatic baseline re-indentation / `regex`) replacement engine. Banning `edit_file` on the first `"mandatory input parameters are missing"` error (`submission_7`, `9`, `10`) forces complex docstrings/backticks into bash `python3` scripts (`s.count(old) == 1`) with zero indentation tolerance, costing `-2` tasks (`0.20 -> 0.17`). Allowing 2 `edit_file` attempts before switching to `python3` and `pathlib.Path` (`submission_8` & `submission_11`) preserves `0.20+` reliability.
4. **Why Plain-Text Progress Notes Outside `<think>` Fail (`submission_3` & `submission_9`)**: Instructing `gemma-4-31b-it` to write visible plain-text `STATE:` or progress lines outside `<think>` before tool calls causes the model to finish its turn after the plain text without emitting a `<|tool_call>` tag, burning turns and continuation nudges.

### Known Issues & Active Investigation (`submission_13`–`submission_15`)
1. **A/A Replication Variance & Release Optimization (`submission_13`: `0.13`, `submission_14`: `0.12`)**: Both [`submission_13`](submission_13/README.md) (`8/58`, `234 KiB` output) and [`submission_14`](submission_14/README.md) (`7/58`, `92 KiB` output) were byte-for-byte copies of `0.2(BEST TILL NOW)/submission.zip` (`submission_8`: `0.20`, `12/58`, `89 KiB`) and finished in 24–30h total Kaggle turnaround (queue wait + Phase 1/2). [`submission_15`](submission_15/README.md) preserves `submission_8`'s exact YAML configuration while trimming `prompts/system.md` from `7,295` B to `3,307` B (`649` tokens) and fixing `PYTHONPATH="/workspace:/workspace/src:$PYTHONPATH"` and edit-recovery defects.
2. **Legacy Path Constant in `submission_10/verify_submission.py`**: Line 13 of `submission_10/verify_submission.py` references `ROOT / "0.2" / "submission.zip"` (now named `ROOT / "0.2(BEST TILL NOW)" / "submission.zip"`). Per the historical source preservation rule, `submission_10/verify_submission.py` is preserved unmodified.

---

## 5. Central Documentation Links

- **[`SUBMISSION_COMPARISON.md`](SUBMISSION_COMPARISON.md)**: Master comparison table, file-level SHA-256 matrix, consecutive pairwise diffs (`1 vs 2` through `9 vs 10`), and statistical score progression analysis.
- **[`EXPERIMENT_EVOLUTION.md`](EXPERIMENT_EVOLUTION.md)**: Direct answers to all 16 forensic questions, the 4 architectural epochs, and team contribution tracking.
- **[`BEST_MODEL_ANALYSIS.md`](BEST_MODEL_ANALYSIS.md)**: 14-point deep investigation of our `0.20` Best Score (`0.2(BEST TILL NOW)/submission.zip` and `submission_8/submission.zip`).
- **[`ROOT_CAUSE_ANALYSIS.md`](ROOT_CAUSE_ANALYSIS.md)**: Quantitative 129-task hazard audit, 14-category issue-level failure breakdown, and forensic post-mortems of Submissions 3, 4, 6, and 9.
- **[`FUTURE_ROADMAP.md`](FUTURE_ROADMAP.md)**: Controlled single-variable experimental design (`EXP-00` through `EXP-07`) for the next submission.
- **[`RESEARCH_REFERENCES.md`](RESEARCH_REFERENCES.md)**: External research across 16+ verified public implementations, SWE-bench vs. `swegemma` differences, and Category A/B/C prioritization.

---

## 6. Permanent Documentation Update Policy (Mandatory for All Teammates)

This policy applies permanently to every future submission added by any teammate (`Sanskar Tiwari`, `Mridul Bansal`, `Srujan Satav`, or additional contributors):

1. **Create Dedicated Folder & Preserve Original Artifacts**: Place the new submission in `submission_<N>/` with its untouched `submission.zip` and evaluation screenshot (`Screenshot ... .png`). Never modify or delete any previous `submission_1/`..`submission_<N-1>/` or `0.2(BEST TILL NOW)/`.
2. **Inspect & Extract**: Inspect `submission_<N>/submission.zip` (size, SHA-256, member permissions, `agent.yaml`, `configs/sampling.yaml`, `eval_config.yaml`, `prompts/system.md`, skills, or adapters).
3. **Record Submitter, Date, and Score**: Record the exact submitter name, date, and score from the Kaggle screenshot. Never invent authorship; if unavailable, explicitly write `Unknown`.
4. **Create Mandatory `submission_<N>/README.md`**: Every submission folder must contain its own detailed `README.md` with both Technical and Simple explanations, exact diffs against `submission_<N-1>`, and lessons learned. **No submission may ever exist without its own `README.md`.**
5. **Update All Central Documentation Files**:
   - Update [`README.md`](README.md) (Submission table, milestones, and status).
   - Update [`SUBMISSION_COMPARISON.md`](SUBMISSION_COMPARISON.md) (Master table, pairwise diff `N-1 vs N`, and summary statistics).
   - Update [`EXPERIMENT_EVOLUTION.md`](EXPERIMENT_EVOLUTION.md) (Chronological narrative and team contribution table).
   - Update [`BEST_MODEL_ANALYSIS.md`](BEST_MODEL_ANALYSIS.md) (If `submission_<N>` exceeds `0.20`, update the best-model analysis while preserving the previous `0.20` baseline record and explaining why the new solution scored higher).
   - Update [`ROOT_CAUSE_ANALYSIS.md`](ROOT_CAUSE_ANALYSIS.md) (If new failure modes or regressions are discovered).
   - Update [`FUTURE_ROADMAP.md`](FUTURE_ROADMAP.md) (Record actual result of the tested `EXP-ID` and design the next controlled experiment).
   - Update [`RESEARCH_REFERENCES.md`](RESEARCH_REFERENCES.md) (If new external papers or repositories are referenced).
6. **Formatting Standard**: Maintain strict technical accuracy, verify every conclusion against actual source files, and include **zero emojis** anywhere in the repository documentation.
