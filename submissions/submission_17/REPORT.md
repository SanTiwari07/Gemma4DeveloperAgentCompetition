# Submission 17 evaluation report

## Measured outcome on November 30

**The submitted ZIP resolved 3 of 10 public development issues (0.30) in one private Kaggle session on four L4 GPUs.** Nine tasks produced a patch. The official harness recorded three passes, three behavioral failures, three unresolved FastAPI tasks whose tests could not collect because `inline_snapshot` was missing, and one empty patch. All ten attempts count in the 0.30. S16 did not run on this subset, so the benchmark cannot establish an improvement over S16.

Generation, including per-task setup, averaged **3 min 19 s** (median 2 min 48 s, longest 5 min 7 s). Across the ten tasks, generation took 33 min 9 s and the evaluation loop including verification took 33 min 36 s. The notebook log ended at **41 min 47 s**, including wheel installation, model startup and output export. This used one free GPU session within the two-hour authorization. The benchmark ran on Kaggle. The RTX 5060 ran no inference.

At the observed average, 120 tasks would take **6 h 38 min** for generation. Adding this notebook's roughly 8-minute startup and the host's rough 2-hour validation estimate gives **about 8 h 46 min plus queue and publication**. If the hidden tasks average a minute longer, that adds two hours. The 120-task count, transfer of the measured mean, and validation estimate are assumptions. Three tasks reached the five-minute agent timeout. This timing result supports the candidate as a budgeted choice. Kaggle subsequently recorded a public score of 0.13.

| Development issue | Generation seconds | Counted tool calls | Result |
|---|---:|---:|---|
| rich_3675 | 135.0 | 18 | Behavioral test failed |
| fastapi_14361 | 269.2 | 20 | Verification blocked by missing dependency |
| rich_3894 | 110.5 | 16 | Passed |
| rich_3518 | 84.8 | 22 | Passed |
| rich_3472 | 186.7 | 28 | Empty patch at budget limit |
| fastapi_14266 | 307.0 | 28 | Verification blocked by missing dependency |
| fastapi_13207 | 307.3 | 25 | Verification blocked by missing dependency |
| rich_3471 | 303.9 | 22 | Behavioral test failed |
| fastapi_14463 | 148.7 | 16 | Passed |
| fastapi_14487 | 136.3 | 28 | Behavioral test failed |

The three passing patches corrected Rich inspection of unusual qualified names, Rich table column highlighting, and FastAPI OpenAPI response schema duplication. The three behavioral failures missed a TTY flag expectation, a text-range boundary, and an expected validation response. The three blocked verifications leave patch correctness unknown. The 0.30 estimate is sensitive to one task (0.10), and the fixed sample covers two repositories. An illustrative 95% Wilson interval on 3/10 spans 0.11 to 0.60 even before considering the difference between development and hidden tasks. A probability calibrated to the hidden leaderboard is unavailable. [Raw task records](s17-results.jsonl) · [Private benchmark, version 1](https://www.kaggle.com/code/santiwari07/s17-gemma-ten-task-benchmark)

## Configuration rationale

Submission 17 is a runtime experiment. It gives the agent five minutes per issue, preserves its ability to make up to 28 tool calls, and cuts its maximum reasoning allowance from 4,096 to 2,048 tokens per response. Its score target is a public 0.24. The ZIP has SHA-256 `c0e573d20a1deba16141e7e12429e505332e068bd21701168d8fa0b6e25021f4`.

| Control | Submission 16 | Submission 17 |
|---|---:|---:|
| Model | Gemma 4 31B QAT | Gemma 4 31B QAT |
| Agent time per task | 8 min | 5 min |
| Individual command timeout | 180 s | 90 s |
| Thinking budget per response | 4,096 | 2,048 |
| Output token ceiling / tool calls / turns | 8,192 / 28 / 80 | 8,192 / 28 / 80 |

S17 uses the shorter S15 prompt. It tells Gemma to reuse a file excerpt it already has, locate the entry point, make a small edit, and check the reported behavior. If pytest collection breaks, it can run a focused assertion using the checkout. These instructions can save calls spent rereading or repairing unrelated test infrastructure. S15 already scored 0.13 with this prompt. The new experiment tests whether shorter reasoning and command budgets preserve sufficient time for useful edits. A five-minute deadline can also cut off a difficult fix. S3 scored 0.12 with a five-minute limit and a different prompt and tool set.

## Timing

At 120 serial tasks, five minutes of agent time per task totals ten hours before setup. An average of 30 seconds of setup adds an hour. With two hours of validation that gives about 13 hours before queue delay. To target a 12-hour result with that same setup and validation, the agent must actually average about 4 minutes 30 seconds per task. Setup counts toward the competition's 12-hour generation allowance. Validation occurs afterward. Kaggle staff's two-hour validation estimate is approximate. Queue, startup and publication can extend elapsed time. [Competition scoring](https://www.kaggle.com/competitions/gemma-4-developer-agent) · [Staff estimate](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743663)

## Ten local release replays

The standalone packaging notebook produced the reviewed ZIP. Each pass read the previous pass's rebuilt ZIP, checked its identity and configuration, compiled it with the organizer's libraries, applied a scripted edit in a fresh checkout, and verified a failing test turned green after patch application in a clean clone. All ten passed. They use the same known fix and check packaging, tool dispatch and patch delivery. Gemma must choose the fix itself in a performance benchmark. [Replay log](replay-results.txt) · [Reproduction script](test_release.py)

## Ratings of prior submissions

The table rates observed public scores against the requested target. The rating is 10 times displayed score divided by 0.24, rounded to one decimal. Timing has no rating because the account records have no verified completion timestamps. Grouped submissions have the same displayed result. [Account submissions](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

| Submission numbers | Public score | Score rating out of 10 |
|---|---:|---:|
| 8 | 0.20 | 8.3 |
| 7, 9, 10 | 0.17 | 7.1 |
| 5, 12 | 0.15 | 6.3 |
| 1, 2, 11, 13, 15, **16** | **0.13** | **5.4** |
| 3, 14 | 0.12 | 5.0 |
| 4 | 0.08 | 3.3 |
| 6 | System error | Unrated |

Submission 16 was the same uploaded file as S8, S13 and S14. Those four runs scored 0.20, 0.13, 0.12 and 0.13. The mean displayed score was 0.145. Its empirical frequencies were 25% at 0.12, 50% at 0.13, and 25% at 0.20. Four repeats are a small sample. The account history provides no observed example at 0.24.

## Score probabilities

The public score increments are consistent with 58 tasks and truncation to two decimals. In that interpretation 14 solves display 0.24 and 15 display 0.25. The following sensitivity analysis uses a binomial distribution with 58 independent trials and a common assumed solve probability. The first row uses the inferred 35 solves in 232 task attempts across the four S16-equivalent runs. The other rows illustrate improved solve rates. The same hidden tasks recur, differ in difficulty and can have correlated outcomes. These figures are conditional illustrations. An S17-specific probability requires repeated evidence that transfers to the hidden repositories. [Public split analysis](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743506)

| Assumed per-task solve rate | Score ≤0.12 | 0.13–0.18 | 0.20–0.22 | Exactly 0.24 | Above 0.24 | At least 0.24 |
|---|---:|---:|---:|---:|---:|---:|
| 15.1% (S16 repeat average, before truncation) | 33.6% | 50.8% | 10.9% | 2.4% | 2.3% | 4.7% |
| 20% | 8.4% | 41.6% | 24.0% | 9.0% | 17.0% | 26.0% |
| 24% | 1.9% | 21.3% | 22.7% | 12.2% | 41.9% | 54.1% |

## Reproduction

Run `python -B make_submission.py` in this folder to rebuild the deliverable. Run `python -B test_release.py` with the Python 3.12 organizer-harness environment described in the project's [replay fixture](../submission_15/test_harness_smoke.py). The scored archive contains only the four agent files. The benchmark, test drivers and report live outside it.

## Private Gemma benchmark

The reviewed archive was embedded byte-for-byte in version 1 of a private Kaggle notebook derived from the organizer's starter. The session requests four L4 GPUs, offline model serving and a 110-minute timeout. It samples five Rich and five FastAPI public development tasks with a fixed seed of 17. It records time from task start to official verification, time through verification, patch size, tool calls, exit code and resolution for each task. This is a two-repository development sample. The hidden leaderboard uses other repositories. [Private benchmark](https://www.kaggle.com/code/santiwari07/s17-gemma-ten-task-benchmark) · [Organizer starter](https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent)
