# Gemma 4 Developer Agent — Submissions & Research Pipeline

Kaggle competition: https://www.kaggle.com/competitions/gemma-4-developer-agent

Every submission folder holds a competition-compliant `submission.zip` (`agent.yaml` at the root, `0o100644` permissions, zero stray braces in prompts). Upload that file directly or run `kaggle_notebook.ipynb` / `make_submission.py`.

## Submission Progression & Leaderboard Results

| Folder | Description & Key Architectural Changes | Per-Task Budget | Public LB Score |
|---|---|---|---|
| `submission_1/` | v1, "First submission" (2026-10-25): 9 tools (incl. graph tools), `temp: 0.3`, `out: 12288`, `think: 4096` | 50 calls · 6 min · 120 s | **0.13** (8/58) |
| `submission_2/` | v2, "Second Submission" (2026-10-27): 9 tools, `thinking_budget: 768` | 50 calls · 6 min · 120 s | **0.13** (8/58) |
| `submission_3/` | v3 **safe**: public Budget-Fit config + prompt fixes (still 9 tools) | 28 calls · 8 min · 240 s | not submitted |
| `submission_4/` | v4 **gamble**: `SequentialAgent` + `ParallelAgent` (2 read-only scouts + fixer) | 30 calls · 7 min · 240 s | **0.08** (5/58) |
| `submission_5/` | v5: Budget-Fit base with **6 core tools** (3 broken/high-latency graph tools removed), `temp: 0.2` | 28 calls · 8 min · 240 s | **0.15** (9/58) |
| `submission_6/` | v6: v5 base + `;` command batching + `/tmp` `write_file` warning + `git status --short` | 28 calls · 8 min · 240 s | **0.17** (10/58) |
| `submission_friend/` | Friend's `sub_v5_chanakya_31b` (2-stage full-file pytest, no batching, `0o600` zip mode) | 28 calls · 8 min · 240 s | **Kaggle Error** (>12h timeout) |
| `submission_7/` | v7: v6 base + `edit_file` arg order (`filepath, old_string, new_string`) + read-before-edit (50–100 lines) + concise thinking (1–4 sentences) + multi-variant `docs_src` + `timeout_seconds: 180` | 28 calls · 8 min · 180 s | **0.20** (12/58, verified 2026-11-18) |
| `submission_8_v1_backup/` | Preserved backup of initial v8 draft (prose 1-strike fallback, flat-only `PYTHONPATH=/workspace`, `max_output_tokens: 6144`, `temp: 0.2`) | 28 calls · 8 min · 180 s | preserved backup |
| `submission_8/` | **v8 (Improved Research-Driven Primary — Recommended)**: v7 (`0.20` LB) + **exact 6-line `python3 - <<'PY'` heredoc fallback template** (`assert s.count(old) == 1` + `py_compile`) + **dual-layout `PYTHONPATH=/workspace:/workspace/src`** (fixes both `.pth` `/root/repo` shadowing on 89.1% flat repos and `site-packages` shadowing on 10.9% `src/` repos) + **coupled multi-file & helper call-site propagation** + **repo naming convention matching** (`openapi_*`, warning templates) + **1-line compaction-safe progress note** + `get_status` `patch_size: 0` awareness + `inline_snapshot`/`dirty_equals` fallback + `git add -N -f` new-file gate + `max_output_tokens: 6144`, `top_k: 64`, `temp: 0.2` | 28 calls · 8 min · 180 s | **Ready to submit (Target: 0.24–0.25+)** |
| `submission_9/` | **v9 (Controlled `T=1.0` Ablation Twin)**: v8 initial prompt with `muhammedidris28` `v24` sampling (`temperature: 1.0, top_p: 0.95, top_k: 64`) | 28 calls · 8 min · 180 s | preserved (`temp: 1.0` variant) |

## Repository Structure

- `OSINT_RESEARCH_REPORT.md`: Comprehensive technical report covering 195+ GitHub repositories, 130+ Kaggle notebooks, the Nov 17, 2026 5,940-team Leaderboard census, Paper Track empirical studies (`M4-on-Github` `EXP-001..083`, `kapch1980` `v8b` `0.24` LB, `SebAustin` `sound71`, `Aeterna` 1,350-episode study, `lspecian` 6,000-episode study, `arXiv:2611.16485v1`), comparative matrices of Submissions 7, 8, and 9, adopted vs. rejected techniques, 129-task benchmark audits, and the roadmap beyond `0.25`.
- `submission_8/make_submission.py`: Self-contained reproducible builder and validator for the improved Submission 8 (`submission_8/submission.zip`, `5,039` bytes, `sha256=eaf64576a222f470...`).
- `submission_8/verify_submission.py`: Automated verification suite that validates archive structure, permissions (`0o644`), ADK schema rules, and audits hazard coverage across all 129 benchmark tasks in `gemma-4-developer-agent/tasks.jsonl`.
- `submission_8/kaggle_notebook.ipynb`: Single-cell offline CPU notebook ready to import and run on Kaggle.
- `gemma-4-developer-agent/`: Competition dataset (`tasks.jsonl`, `HARNESS_README.md`, `graphs/`, `embeddings/`, `wheels/`, `sandbox/`).
- `lora/`: LoRA fine-tuning pipeline and architectural plan (`lora/LORA_PLAN.md`).

## Rebuilding & Verifying `submission_8/submission.zip`

```powershell
python submission_8/make_submission.py
python submission_8/verify_submission.py
```
