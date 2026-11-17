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
| `submission_6/` | v6: v5 base + v3 prompt fixes + `/tmp` `write_file` fix + `git status` check | 28 calls · 8 min · 240 s | next to submit |

Other folders:

- `gemma-4-developer-agent/`: competition data (tasks, harness README, wheels). Not in git: download it from the Kaggle Data page.
- `lora/`: LoRA fine-tuning pipeline (see `lora/LORA_PLAN.md`).

## Rebuilding a zip

`submission_3/`, `submission_4/`, and `submission_6/` also contain:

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
