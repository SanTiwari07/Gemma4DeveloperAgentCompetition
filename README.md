# Team Chanakya at the Gemma 4 Developer Agent Competition

This was our first Kaggle hackathon. We built a coding agent that takes a Python issue, finds the relevant code, edits it and submits a tested patch. Our best run used one quantized Gemma 4 31B model, six tools and a budget of 28 tool calls per issue.

| Final rank | Final private score | Best public score | Public rank |
|---|---|---|---|
| **921 / 7,142 teams** | **0.17** | **0.20** | **722 / 7,142 teams** |

![Kaggle final leaderboard showing Chanakya at rank 921 with a private score of 0.17](docs/screenshots/chanakya-final-leaderboard.png)

[View the Kaggle leaderboard](https://www.kaggle.com/competitions/gemma-4-developer-agent/leaderboard) · [Inspect our best submission](submissions/submission_8/README.md) · [Browse all 19 runs](#submission-history)

## How the agent worked

Eight minutes per issue left little room for a search that went nowhere. Our best agent read the exact lines it planned to change, attempted a targeted edit, and ran a test for the behavior named in the issue. If an edit failed, the prompt gave it a fallback so it could still produce a patch within the call budget. [Configuration and prompt](docs/BEST_MODEL_ANALYSIS.md)

We tested a multi-agent design, varied the prompt and time limits, and compared two later configurations on the same ten Rich and FastAPI issues. On that development set the published v24 reference passed three issues and our alternative passed two. The reference earned 0.13 on both Kaggle leaderboards as submission 18. [Paired evaluation](submissions/submission_18/RESULT.md)

## Submission history

The numbers follow Kaggle's upload timestamps, oldest first. Each linked README records the entry ID, UTC time, both scores, outcome and SHA-256 of the submitted ZIP. All 19 archives were compared byte for byte with fresh downloads on December 5, 2026. Kaggle lists 17 scored entries before the deadline, one system error and one successful late upload. [Kaggle submissions](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

| Submission | Uploaded (UTC) | Public | Private | Run |
|---:|---|---:|---:|---|
| [1](submissions/submission_1/README.md) | 2026-10-25 | 0.13 | 0.10 | First single-agent baseline |
| [2](submissions/submission_2/README.md) | 2026-10-27 | 0.13 | 0.06 | Shorter prompt and thinking budget |
| [3](submissions/submission_3/README.md) | 2026-11-05 | 0.12 | 0.13 | Falsify Clock |
| [4](submissions/submission_4/README.md) | 2026-11-06 | 0.08 | 0.10 | Two scouts and a fixer |
| [5](submissions/submission_5/README.md) | 2026-11-07 | 0.15 | 0.12 | Single agent with six tools |
| [6](submissions/submission_6/README.md) | 2026-11-09 | — | — | System error, no scores |
| [7](submissions/submission_7/README.md) | 2026-11-17 | 0.17 | 0.13 | Batched searches and edit recovery |
| [8](submissions/submission_8/README.md) | 2026-11-18 | 0.20 | 0.17 | Selected · best public and final score |
| [9](submissions/submission_9/README.md) | 2026-11-19 | 0.17 | 0.13 | Prompt and sampling changes |
| [10](submissions/submission_10/README.md) | 2026-11-20 | 0.17 | 0.12 | Selected · revised edit fallback |
| [11](submissions/submission_11/README.md) | 2026-11-21 | 0.13 | 0.10 | Sibling-method and dependency checks |
| [12](submissions/submission_12/README.md) | 2026-11-22 | 0.15 | 0.17 | Consistent Python import paths |
| [13](submissions/submission_13/README.md) | 2026-11-24 | 0.13 | 0.12 | First check of how much the baseline score varied |
| [14](submissions/submission_14/README.md) | 2026-11-25 | 0.12 | 0.17 | Matched the baseline's best private score |
| [15](submissions/submission_15/README.md) | 2026-11-27 | 0.13 | 0.10 | Compact prompt |
| [16](submissions/submission_16/README.md) | 2026-11-28 | 0.13 | 0.13 | Restored the longer prompt after the compact-prompt trial |
| [17](submissions/submission_17/README.md) | 2026-11-30 | 0.13 | 0.12 | Five-minute agent |
| [18](submissions/submission_18/README.md) | 2026-12-01 | 0.13 | 0.13 | V24 reference agent |
| [19](submissions/submission_19/README.md) | 2026-12-02 | 0.13 | 0.15 | Post-deadline baseline check |

Submissions 8, 13, 14, 16 and 19 used identical ZIPs. Across those five uploads the public score ranged from 0.12 to 0.20. The final late upload earned 0.13 public and 0.15 private. Kaggle selected submissions 8 and 10 for final scoring.

![Kaggle submission history showing the late upload at 0.15 private and 0.13 public, followed by the v24 reference at 0.13 on both boards](docs/screenshots/final-two-uploads.png)

*Kaggle shows the newest upload first. The clock marks submission 19 as late. The row below is submission 18, our v24 reference run.*

## Inspect or reproduce an archive

The numbered folders contain the original uploads. For submission 18, use [submitted/submission.zip](submissions/submission_18/submitted/submission.zip). Its top-level ZIP is the alternative evaluated locally. To check the final upload from the repository root on Windows, run the following commands.

```powershell
Get-FileHash submissions/submission_19/submission.zip -Algorithm SHA256
python -m zipfile -t submissions/submission_19/submission.zip
```

The expected digest is in the [submission 19 record](submissions/submission_19/README.md). To reproduce a package from source, run `python make_submission.py` inside [submission 17](submissions/submission_17/). Its release test rebuilds the ZIP and exercises a scripted patch with the organizer's harness. [Build and test details](submissions/submission_17/REPORT.md)

## Engineering notes

- [Submission comparison](docs/SUBMISSION_COMPARISON.md) and [experiment history](docs/EXPERIMENT_EVOLUTION.md) track configuration changes, repeated runs and score differences.
- [Failure analysis](docs/ROOT_CAUSE_ANALYSIS.md) records issues seen in development and hypotheses about hidden evaluation behavior.
- [Research references](docs/RESEARCH_REFERENCES.md), [leaderboard research](docs/OSINT_RESEARCH_REPORT.md) and the [experiment roadmap](docs/FUTURE_ROADMAP.md) preserve the work behind the submissions.
- [Original project notes](https://github.com/SanTiwari07/Gemma4DeveloperAgentCompetition/blob/e5524e702bc1e4fe43ca5d74ef124a3f993790b7/README.md) preserve the pre-final directory guide, engineering milestones and submission workflow.
