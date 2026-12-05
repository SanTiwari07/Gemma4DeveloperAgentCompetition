# Gemma 4 Developer Agent — Submission 15

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 58983393 | 2026-11-27 05:24:41 | Succeeded | 0.13 | 0.10 | No |

A shorter prompt kept the earlier agent settings and added guarded edit recovery. Kaggle scored the run on both splits.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 58983393 on December 5, 2026. SHA-256 `507874ddba937d7383735afa868d3812c5eca91f79948a3f4e9244f138d9bbba`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

**Official public score 0.13.** Kaggle recorded entry **58983393** on November 27, 2026. The release checks below describe how the ZIP was prepared. [Submitted ZIP](submission.zip) · [Score screenshot](Screenshot%202026-11-29%20193729.png) · [Pre-submission verdict](FINAL_VERDICT.md)

## What runs on Kaggle

One Gemma agent repairs one issue in a checked-out repository. It locates the affected public entry point with a literal search, reads the enclosing implementation, makes an anchored edit, checks the changed behavior and reviews the actual Git diff before calling the terminal submission tool. The prompt permits related edits when the same API contract requires them. It drops the original instruction to guess when a fixed call index is reached.

| Setting | Final value | Rationale |
|---|---|---|
| Model | `gemma-4-31b-it-qat-w4a16-ct` | Exact competition alias used in the team’s best-scoring submission |
| Sampling | Temperature 0.2, top-p 0.95, no explicit seed or top-k | Same settings as S8, S13 and S14 |
| Output and thinking | 8,192 maximum output tokens, 4,096 thinking budget, thoughts included | Existing generation configuration below the served 32,768-token context ceiling |
| Tools | `run_command`, `read_file`, `edit_file`, `write_file`, `get_status`, `submit_patch` | Six organizer-provided interfaces. The last two are exempt from the counted-tool limit |
| Task budget | 28 charged calls, 8 agent minutes, 180 seconds per command, 80 turns | Restores the ceilings of the three completed baseline runs. Easy tasks can submit earlier |
| Runtime dependencies | Stock toolkit in the competition sandbox | All four members are UTF-8 text. No custom executable, adapter, skill, external service or package installation is needed by the submitted agent |

The prompt asks for one adjusted anchor on an edit-match failure. A malformed call or second match failure switches to a guarded replacement. Python checks prepend both checkout layouts while preserving inherited import paths. A focused test or direct behavioral assertion checks the fix. If the runtime cannot execute it, syntax compilation is a fallback with a recorded limitation. Before a risky correction, the agent may save its working changes outside the repository. These instructions guide the model. Their adherence on hidden tasks has not been measured.

## Archive identity

**2,387 bytes compressed**, **3,765 bytes unpacked**. SHA-256 `507874ddba937d7383735afa868d3812c5eca91f79948a3f4e9244f138d9bbba`.

| Member | Bytes | SHA-256 prefix |
|---|---:|---|
| `agent.yaml` | 245 | `6ad913b0c0cb` |
| `configs/sampling.yaml` | 119 | `571a934e8991` |
| `eval_config.yaml` | 94 | `1643c1f28a19` |
| `prompts/system.md` | 3,307 | `698b343165f9` |

The first three members match the 0.20 baseline byte for byte. The complete pre-audit directory, including its 4,230-byte candidate and its original notebook, is in [backup_original.zip](backup_original.zip). The associated historical archive and the 14 previous submission directories remain intact.

## Using this release

Use [submission.zip](submission.zip) as the upload artifact. The one-cell [Kaggle notebook](kaggle_notebook.ipynb) can also write that archive in its working directory. The [backup](backup_original.zip) contains development files and serves only for recovery. Kaggle reported one available submission at the time of the November 27 check.

From this directory, Python 3.12 and PyYAML are enough for the first two checks. The optional third command uses the competition compiler, ADK and pytest as listed in the smoke test’s docstring.

```shell
python -B verify_submission.py
python -B test_release_mechanics.py
python -B test_harness_smoke.py
```

The verifier inspects the archive already on disk. It replays packaging only in temporary directories. To intentionally regenerate the release ZIP and notebook from [the four source files](files), run `python -B make_submission.py` before verification. The verifier pins the reviewed prompt digest so a coherent but unintended prompt rewrite is caught.

## Audit record

| Question | Record |
|---|---|
| Which configurations and scores were actually observed? | [Historical comparison](HISTORICAL_COMPARISON.md) |
| How did the prepared candidate differ from S8, S12, S13 and S14? | [Original Submission 15 audit](SUBMISSION_15_AUDIT.md) |
| Which failure mechanisms can the evidence support? | [Root cause analysis](ROOT_CAUSE_ANALYSIS.md) |
| Does shorter turnaround predict success? | [Runtime analysis](RUNTIME_ANALYSIS.md) |
| How reproducible are public 0.24 claims? | [External research](EXTERNAL_RESEARCH.md) |
| Which isolated changes have measured effects? | [Ablations](ABLATION_RESULTS.md) |
| What was actually executed? | [Validation report](VALIDATION_REPORT.md) |
| What changed at release? | [Changelog](CHANGELOG.md) |
