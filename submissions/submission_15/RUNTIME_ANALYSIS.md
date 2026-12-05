# Evaluation time and patch throughput

**The team's records do not establish that a 12–14-hour turnaround predicts a better score.** For the best run, the API records submission at 18:34:35 IST on November 18. Its 0.20 score was visible by 10:59:14 IST on November 21. That gives an upper bound of 64h25m. Both a 13-hour finish and a 30-hour finish fit that evidence. The two later runs with the same local ZIP scored 0.13 and 0.12, but each lacks an exact finish time. [All 14 API records and observation bounds](HISTORICAL_COMPARISON.md)

## What can be measured for this team

The authenticated Kaggle records give an upload timestamp, status and score for every evaluated entry. The screenshot filenames date the observations. Treating capture time as completion would inflate durations, especially for the initial screenshots taken together on November 21. ZIP member times reflect file creation or deterministic packaging. Many are set to January 1, 1980. The recovered records have no paired exact upload and completion times.

| Evidence | Inference |
|---|---|
| S10 uploaded Nov 20 at 14:45:38 IST. The overview still showed its top entry running at Nov 21 11:02:33. The Nov 21 15:06:51 detail showed 0.17. | Given its chronological match, S10 took over 20h16m and at most 24h22m. The historical “~25h” is a rough recollection. [Overview screenshot](../Screenshot%202026-11-21%20110233.png) · [Result](../submission_10/Screenshot%202026-11-21%20150651.png) |
| S11 and S12 scored 0.13 and 0.15 and were seen by 30h53m and 33h04m after upload. S11 notes estimate 26h. S13 and S14 notes report >24h and 24–30h. | Approximate recollections lack independent completion timestamps. Averaging their interval midpoints with exact elapsed times would create spurious precision. [S11 notes](../submission_11/README.md) · [S13 notes](../submission_13/README.md) · [S14 notes](../submission_14/README.md) |
| S1 and S2 match the public tracker on API submit time to the second, public score and chronological submission count. Earliest matches were Oct 26 16:57:01 UTC and Oct 28 11:29:06 UTC. | The two 0.13 runs were publicly visible by 27h31m and 33h42m. S1 reappears on a second team ID with the same timestamp and score, so the earliest match is used. The snapshot ends Nov 1, before S3–14. [Pinned tracker data](https://github.com/kawchar85/gemma4-agent-leaderboard/blob/f65b3cbeee99280f5ed11a159e91bd80aa8dd305/docs/data/leaderboard.json) |
| S6 has a generic system error in both the API error description and screenshot. | Host timeout, scheduler failure, worker failure and submission-specific causes remain unresolved. [S6 screenshot](../submission_6/Screenshot%202026-11-21%20105802.png) |

A Pearson or Spearman coefficient for this team would require replacing most durations with guesses. There are **zero exact upload-to-completion intervals** and no confirmed 12–14h positive group with which to test the observation.

## Public comparison with a different outcome measure

A separate analysis tested whether the observation generalizes to **public result visibility**. The community tracker records when it first sees a team's public leaderboard entry. Its last available snapshot covers October 1 through November 1, 2026. Among 4,497 updates from 2,338 teams with a strictly improved displayed score, a later submission timestamp and a count increase of exactly one, the correlation of hours-to-first-observation with displayed score was **Pearson +0.251**, **Spearman +0.312**. The mean score for 281 updates observed in [12, 14) hours was 0.115. For 3,878 observed at 14 hours or later it was 0.150. These are descriptive summaries of selected leaderboard improvements. [Tracker method](https://github.com/kawchar85/gemma4-agent-leaderboard/tree/f65b3cbeee99280f5ed11a159e91bd80aa8dd305) · [Data snapshot](https://github.com/kawchar85/gemma4-agent-leaderboard/blob/f65b3cbeee99280f5ed11a159e91bd80aa8dd305/docs/data/leaderboard.json)

The tracker measures submission-to-first-poll delay. It omits failed or invisible runs, while selecting strict improvements excludes successful repeats at the same score and regressions. Teams can contribute repeatedly. Queue load, competition date, team skill, model budgets, publication delay and polling cadence are confounded. The median interval between distinct recorded observation times was **267 minutes**. Consequently the narrow 12–14h band is particularly sensitive to polling. Restricting to updates with a preceding recorded observation within 180 minutes left **464 updates from 416 teams**, with Pearson **+0.284** and Spearman **+0.378**. No qualifying update had such a gap of one hour or less. These associations supply no execution target for this release.

To reproduce the calculation, use the linked JSON with SHA-256 `0f78f60ddcf1492fc424d5171856e9f8e451ed176ef0c1b51c07cfb5d6806a71`. Iterate each team's ordered `history` in adjacent pairs. Retain non-baseline later rows with nonnegative `observed_minutes`, strictly increasing `submitted_at`, numeric scores, a score increase, and `later.submission_count == earlier.submission_count + 1`. Compute ordinary Pearson and tied-rank Spearman over `observed_minutes / 60` and the later score. For the sensitivity calculation, sort the unique `first_seen_at` times across all histories and compute each retained row's gap to the previous distinct time.

## Where time goes

Kaggle allows 12 hours to generate patches across all tasks, including sandbox setup. Official patch validation occurs outside that allowance. Kaggle staff estimated roughly two hours of validation if every task receives a patch. A task with no submitted patch skips its validation and earns zero. Faster public results can therefore also occur when an agent produces fewer patches. These staff estimates are descriptive and do not measure any of the team's runs. [Official scoring rules](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview) · [Kaggle staff on validation](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743663)

| Component | Boundary and evidence required | Historical measurement |
|---|---|---|
| Queue and notebook scheduling | Upload → worker/job start | No worker-start timestamp |
| Sandbox initialization | Container creation, snapshot load, installation before agent clock | No per-task setup spans. Counts against the global generation limit |
| Agent loop | First agent turn → submission, automatic extraction or termination | No session spans. Per-task limits only |
| Model inference | Prompt prefill, decoding, retries and waiting for responses inside the loop | No API traces, token counts or inference timings |
| Tool execution | File reads, shell, edits, patch generation | No tool spans. Agent-run tests are a subset of shell time |
| Agent-run tests | Reproduction scripts and focused pytest inside the generation sandbox | No command logs, exit codes or timing data from live runs |
| Official patch validation | Fresh sandbox applying diff and verifier tests after generation | No per-patch timings or result breakdown |
| Infrastructure/publication | Worker startup, service interruption, restarts, teardown or score publication | No scheduler or publication telemetry |

No component durations can be recovered by subtracting a guessed queue delay. Within the loop, tool and inference costs form part of the elapsed agent time. Adding them to the full loop time would double count. [Harness guide, sections 4–7](../../gemma-4-developer-agent/HARNESS_README.md)

## Budget and bottleneck decisions

For a serial scenario with 120 tasks, an average of **6 minutes per task including setup** would consume 12 hours. At the original S15 five-minute agent cap, five minutes on each of 120 tasks would use ten hours of agent time and leave two hours for all other counted work. At 129 tasks the corresponding figures are 10h45m and 1h15m. These are illustrations, conditional on task count and accounting. The old “1.5h setup” assumption was unmeasured. For the final eight-minute ceiling at 120 tasks, using the full allowance on every task would consume 16 hours before setup. Early finishes are necessary under that scenario. Neither budget guarantees completion.

The final entry restores S8's available 8 minutes, 28 tool calls, 180-second individual command cap and 80 turns. The turn limit is the harness control closest to a model-call limit. Transient model retries and context management can introduce additional requests. A YAML cap for total tokens or a separate allocation pool across tasks is absent from the supplied guide. The final prompt varies actual work by task, directs easy cases to finish promptly and reserves a focused check for harder cases. This is a prompt instruction. Its adherence and effect on resolution remain unmeasured. [Harness budget definitions](../../gemma-4-developer-agent/HARNESS_README.md) · [Final prompt](files/prompts/system.md)

| Possible cause of longer execution | What the archives show | Final decision |
|---|---|---|
| Repeated searches, reasoning or large reads | S8 required 50–100 lines immediately before an edit. S3 and S9 added state narration. S9's prompt alone spans 9,528 bytes. There are no actual retry or token counts. | Bounded literal searches, small excerpts, reuse earlier reads and change an unsuccessful query. |
| Deterministic edit failures | S8 allows two failed edits per file. A fuzzy match or missing argument can lead to wrong or fruitless edits. | One adjusted anchor for a match failure. Use an exactly-once guarded replacement when arguments are dropped or the adjusted edit fails. |
| Full tests or logs | S6 explicitly requested a full target file after a passing focused test and a full diff. This could be costly but the Kaggle error is nonspecific. | Run a focused test or direct assertion. Review the actual diff for intended paths with bounded output. |
| Invalid patches or wrong implementation | Similar functions, wrong import roots and syntax-only success can make a patch look complete. | Verify the enclosing symbol and public behavior, prioritize the checkout for imports, and preserve the last useful edit before a risky follow-up. |
| Subagents and compaction | Only S4 explicitly configures two scouts. More calls, added context and duplicated reads are plausible. Local guide shows 32,768 combined tokens, 5,000-character shell output and 150 lines/10,000 characters per file read. | Use one agent and six tools. Keep tool results relevant and omit compulsory narrative turns. |
| Failure to finish or premature end | S15 originally demanded a guess by call 10 and cut exploration off by call 16. Incomplete edits at timeout are possible. Some completions can use the harness's fallback diff extraction. | Reserve time for validation and one explicit submission. Use remaining budget when a concrete uncertainty remains. |

Resolved tasks per hour of counted generation time would measure the desired throughput. Its numerator requires individual resolution outcomes and its denominator requires measured setup plus agent time on the same tasks. Neither is available for a live paired comparison of the final archive. The release's measured evidence is recorded separately. [Validation report](VALIDATION_REPORT.md) · [Ablation results](ABLATION_RESULTS.md)
