# Submission 19 · Late baseline rerun

## Kaggle result

| Entry | Uploaded (UTC) | Status | Public | Private | Selected |
|---|---|---|---:|---:|---|
| 59263171 | 2026-12-02 16:59:59 | Succeeded after deadline | 0.13 | 0.15 | No |

We repeated submission 8 after the deadline. The late run earned 0.13 public and 0.15 private.

The [archived ZIP](submission.zip) matches the file downloaded for Kaggle entry 59263171 on December 5, 2026. SHA-256 `9303f266cb8c258da5cd1acd1c833e1d97357b1ad765bf6b75c1aa94822821a4`. [Team submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

Sanskar Tiwari uploaded the archive on December 2 with the description “last try :)”. Kaggle marked it as a successful late submission. The team's final placement came from submission 8.

## What ran

We returned to the single Gemma 4 31B QAT agent from submission 8. All four files match that upload byte for byte. The agent has six tools, eight minutes and 28 tool calls per issue. It reads the lines around a proposed edit, makes the change, runs a focused test and submits the patch. [Original implementation](../submission_8/README.md)

Compared with the v24 agent in submission 18, the model and tool list stayed the same. Temperature went from 1.0 to 0.2, the command timeout went from 240 to 180 seconds, and the system prompt reverted to the team's November 18 version. [Previous upload](../submission_18/README.md)

## What we learned

This exact ZIP earned public scores of 0.20, 0.13, 0.12, 0.13 and 0.13 on attempts 8, 13, 14, 16 and 19. The private scores were 0.17, 0.12, 0.17, 0.13 and 0.15. Repeating the upload showed how much the measured result could vary with the configuration held fixed. Kaggle's aggregate scores do not identify which hidden issues changed outcome.
