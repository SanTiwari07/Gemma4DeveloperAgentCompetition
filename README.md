# Gemma 4 Developer Agent — submissions

Kaggle competition: https://www.kaggle.com/competitions/gemma-4-developer-agent

Every folder holds a `submission.zip` with exactly the name the competition
requires (`agent.yaml` at the zip root). Upload that file as it is.

| Folder | What it is | Budget per task | Public score |
|---|---|---|---|
| `submission_1/` | v1, "First submission" (2026-10-25) | 50 calls · 6 min · 120 s | 0.13 (8/58) |
| `submission_2/` | v2, "Second Submission" (2026-10-27); `files/` holds the unzipped contents | 50 calls · 6 min · 120 s, thinking 768 | 0.13 (8/58) |
| `submission_3/` | v3 **safe**: public Budget-Fit config + prompt fixes | 28 calls · 8 min · 240 s | not submitted |
| `submission_4/` | v4 **gamble**: two read-only scouts in parallel, then a fixer | 30 calls · 7 min · 240 s | 0.08 (5/58) |
| `submission_5/` | v5: Budget-Fit base with 6 core tools (graph tools removed) | 28 calls · 8 min · 240 s | 0.15 (9/58) |
| `submission_6/` | v6: v5 base + v3 prompt fixes + `/tmp` `write_file` fix + `git status` check | 28 calls · 8 min · 240 s | 0.17 (10/58) |
| `submission_friend/` | Friend's `sub_v5_chanakya_31b` (2-stage full-file pytest, no batching, `0o600` zip mode) | 28 calls · 8 min · 240 s | Kaggle Error (>12h timeout) |
| `submission_7/` | v7: v6 base + `edit_file` arg order + read-before-edit & concise thoughts (anti-compaction) + multi-variant `docs_src` + 180s cmd timeout | 28 calls · 8 min · 180 s | ready |
| `submission_8/` | **v8 (OSINT Primary — Recommended)**: v7 base + 1-strike `python3 - <<'PY'` heredoc recovery + `PYTHONPATH=/workspace` `.pth` shadowing fix + `inline_snapshot` collection-error fallback + `git add -N -f` untracked new file gate + `max_output_tokens: 6144` (+2,048 prompt token headroom) | 28 calls · 8 min · 180 s | **next to submit (high-floor `temp: 0.2`)** |
| `submission_9/` | **v9 (OSINT High-Ceiling `v24` Sampling)**: identical to v8 with `muhammedidris28` `v24` (`0.24` LB) sampling (`temperature: 1.0, top_p: 0.95, top_k: 64`) to break greedy repeat loops | 28 calls · 8 min · 180 s | **ready (high-ceiling `temp: 1.0`)** |

Other files and folders:

- `OSINT_RESEARCH_REPORT.md`: full OSINT & source-code research report across 52 GitHub repos, 121 Kaggle notebooks, 5,003-team LB dump, and `arXiv:2611.16485v1`.
- `gemma-4-developer-agent/`: competition data (tasks, harness README, wheels). Not in git: download it from the Kaggle Data page.
- `lora/`: LoRA fine-tuning pipeline (see `lora/LORA_PLAN.md`).

## Rebuilding a zip

`submission_3/`, `submission_4/`, `submission_6/`, `submission_7/`, `submission_8/`, and `submission_9/` also contain:

- `make_submission.py`: builds `submission.zip` next to itself. On Kaggle it
  writes `/kaggle/working/submission.zip` instead.
- `kaggle_notebook.ipynb`: the same script as a one-cell notebook. Import it
  into Kaggle (File → Import Notebook), run it on CPU with internet off, and
  submit its output.

## Things to remember

- The public leaderboard is 58 tasks; one task is about 0.017. Identical zips
  swing by about ±3 tasks between runs, so one score does not rank two configs.
- One submission per day, and no new submission while one is still scoring.
- A run longer than 12 hours errors the whole submission.
