# Submission 18

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 59204681 | 2026-12-01 11:58:54 | Succeeded | 0.13 | 0.13 | No |

Muhammed Idris’s v24 reference passed three of ten development issues versus two for our alternative. Kaggle graded the reference archive in the submitted folder.

The [archived ZIP](submitted/submission.zip) matches the file downloaded for Kaggle entry 59204681 on December 5, 2026. SHA-256 `56f825593cc14e2078bc64f77cbbd156908d0659b1747d9c459b1e8277e43ecb`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

Sanskar Tiwari submitted **S18 V24 Reference Agent – Version 1** on December 1, 2026 at 5:28 p.m. IST. Kaggle accepted `submission.zip` as entry **59204681**. The screenshot shows the notebook running. Kaggle subsequently scored the upload 0.13 on both boards. [Submission receipt and latest status](result.json) · [Kaggle screenshot](kaggle-running.png)

**The submitted agent passed 3 of 10 development issues (30%).** The alternative built for this attempt passed 2 of 10 (20%). V24 finished 27 seconds faster per issue on average. Attempt 17 also passed 3/10 and scored 0.13 officially. This sample does not support a reliable probability of reaching 0.24.

| File | Purpose |
|---|---|
| [Submitted ZIP](submitted/submission.zip) | Exact 2,404-byte archive sent for grading |
| [Submitted notebook](submitted/kaggle_notebook.ipynb) | Reproduces that archive |
| [Alternative ZIP](submission.zip) | Earlier candidate from the comparison |
| [Evaluation report](RESULT.md) | Per-task evidence, timing, source credit and validation |

## Changes from attempt 17

| Setting | Attempt 17 | Attempt 18 as submitted |
|---|---:|---:|
| Temperature | 0.2 | 1.0 |
| Top-k | Unspecified | 64 |
| Thinking tokens per response | 2,048 | 4,096 |
| Time per issue | 5 min | 8 min |
| Individual command timeout | 90 s | 240 s |
| Counted tool calls / maximum turns | 28 / 80 | 28 / 80 |

Both use Gemma 4 31B QAT, the same six tools, top-p 0.95 and an 8,192-token output limit. The new prompt asks the model to identify the exact behavior, make a source edit by call 12 and finish after a focused check and one repair. Muhammed Idris published this configuration as v24 and recorded one 0.24 public score with it. “S18” is our attempt number, “V24” identifies the author's configuration, and “Version 1” identifies the saved Kaggle notebook. [Author's configuration and scores](https://www.kaggle.com/datasets/muhammedidris28/gemma4-agent-runs)
