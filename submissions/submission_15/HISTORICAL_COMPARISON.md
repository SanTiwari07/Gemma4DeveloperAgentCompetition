# Historical comparison of Submissions 1–15

The highest observed public score was **0.20 on Submission 8**. The three locally archived copies associated with Submissions 8, 13 and 14 have identical SHA-256 digests, while their authenticated public scores were **0.20, 0.13 and 0.12**. Their displayed-score mean was **0.15**. This makes the best single result a poor estimate of the expected gain from any prompt edit.

## Scores and upload chronology

Upload times are Kaggle account API dates converted from UTC to India Standard Time (UTC+05:30), shown to the second. The release audit matched the 14 records in chronological order with the 14 local folders, scores, statuses, screenshots and available descriptions. The screenshots verify the displayed results. Their filenames supply observation times. Kaggle's records give upload times and status without a completion timestamp. Each bound below uses the earliest applicable observation described in the runtime report and rounds upper bounds **up** to the minute. Screenshot clocks are assumed to be local. All dates are in 2026. [Timing evidence and correlation analysis](RUNTIME_ANALYSIS.md)

| Submission | Kaggle ref | Uploaded (IST) | Public result | Turnaround evidence | Local ZIP bytes | UI size (KiB) |
|---|---:|---|---|---|---:|---:|
| [1](../submission_1/README.md) | 57631482 | Oct 25 18:56:08 | 0.13 | Visible by 27h31m in community poll | 2,884 | 79 |
| [2](../submission_2/README.md) | 57685354 | Oct 27 07:18:00 | 0.13 | Visible by 33h42m in community poll | 2,422 | 104 |
| [3](../submission_3/README.md) | 58012121 | Nov 05 11:38:07 | 0.12 | By 15d 23h18m | 3,400 | 87 |
| [4](../submission_4/README.md) | 58048701 | Nov 06 12:04:30 | 0.08 | By 14d 22h52m | 6,567 | 35 |
| [5](../submission_5/README.md) | 58096527 | Nov 07 20:51:42 | 0.15 | By 13d 14h06m | 2,920 | 117 |
| [6](../submission_6/README.md) | 58168592 | Nov 09 20:46:55 | Kaggle system error | Error visible by 11d 14h12m | 3,825 | — |
| [7](../submission_7/README.md) | 58454933 | Nov 17 09:21:06 | 0.17 | By 4d 1h38m | 3,688 | 105 |
| [8](../submission_8/README.md) | 58510502 | Nov 18 18:34:35 | **0.20** | By 64h25m | 4,086 | 89 |
| [9](../submission_9/README.md) | 58541779 | Nov 19 10:19:52 | 0.17 | By 48h41m | 5,039 | 98 |
| [10](../submission_10/README.md) | 58605929 | Nov 20 14:45:38 | 0.17 | Running at 20h16m, complete by 24h22m | 4,412 | 114 |
| [11](../submission_11/README.md) | 58661827 | Nov 21 15:46:41 | 0.13 | By 30h53m. Notes estimate 26h | 4,211 | 103 |
| [12](../submission_12/README.md) | 58734361 | Nov 22 23:16:36 | 0.15 | By 33h04m | 4,193 | 100 |
| [13](../submission_13/README.md) | 58807376 | Nov 24 08:20:09 | 0.13 | By 74h. Notes report >24h | 4,086 | 234 |
| [14](../submission_14/README.md) | 58883968 | Nov 25 16:55:40 | 0.12 | By 41h25m. Notes estimate 24–30h | 4,086 | 92 |
| 15, as received | — | Prepared Nov 27 | Unevaluated | — | 4,230 | — |
| 15, release | — | Built Nov 27 | Unevaluated | — | 2,387 | — |

The UI labels its KiB figure “Uploaded files.” Its sizes differ substantially from the local agent packages. There are no associated per-task diffs or trajectory logs in the submission folders to establish what contributed to the size of each artifact. The screenshots give two-decimal public scores. Task-level resolution counts and case identities are unavailable here.

## Reconstructed configuration

Every archived agent uses `gemma-4-31b-it-qat-w4a16-ct`, `top_p: 0.95` and `include_thoughts: true`. No historical submitted local package declares an adapter or skill. Each single-agent entry uses an LLM root. The six core tools are `run_command`, `read_file`, `edit_file`, `write_file`, `get_status` and `submit_patch`. “Nine” adds `get_code_neighbors`, `search_similar_code` and `get_code_subgraph`. In S4 the two scouts each have shell and file reading tools, with read-only behavior requested in their prompts. Its fixer declares all nine tools. The harness supplies the 32,768-token combined context ceiling. None of these bundles overrides the context window. Output and thinking budgets below are configured ceilings. The archives contain no token consumption observations. [Harness guide, sections 3 and 7](../../gemma-4-developer-agent/HARNESS_README.md)

| S | Agents / tools | Tool calls | Time (min) | Command (s) | Turns | Temp | Top-k | Output / thinking tokens | Prompt bytes | ZIP SHA-256 prefix |
|---:|---|---:|---:|---:|---:|---:|---|---|---:|---|
| 1 | Single, nine | 50 | 6 | 120 | 70 | .3 | 64 | 12288 / 4096 | 4,020 | `1ff226511621c623` |
| 2 | Single, nine | 50 | 6 | 120 | 70 | .3 | 64 | 8192 / 768 | 2,905 | `9b775df0b86d2b83` |
| 3 | Single, nine | 28 | 5 | 120 | 60 | .2 | unset | 6144 / 2048 | 5,160 | `d020eeb842f8511f` |
| 4 | Parallel scouts then fixer | 30 | 7 | 240 | 80 | .2 | unset | 4096 / 2048 per scout, 8192 / 4096 fixer | 1,277 + 1,842 + 5,251 | `01356f05b3f7e20b` |
| 5 | Single, core | 28 | 8 | 240 | 80 | .2 | unset | 8192 / 4096 | 4,531 | `60f8d46b14b6227e` |
| 6 | Single, core | 28 | 8 | 240 | 80 | .2 | unset | 8192 / 4096 | 6,803 | `4dae40b7fb61ea4a` |
| 7 | Single, core | 28 | 8 | 240 | 80 | .2 | unset | 8192 / 4096 | 6,410 | `227c7558ff31c3b3` |
| 8 | Single, core | 28 | 8 | 180 | 80 | .2 | unset | 8192 / 4096 | 7,295 | `9303f266cb8c258d` |
| 9 | Single, core | 28 | 8 | 180 | 80 | .2 | 64 | 6144 / 4096 | 9,528 | `eaf64576a222f470` |
| 10 | Single, core | 28 | 8 | 180 | 80 | .2 | unset | 8192 / 4096 | 8,154 | `b2c8096f3f417b04` |
| 11 | Single, core | 28 | 8 | 180 | 80 | .2 | unset | 8192 / 4096 | 7,692 | `fa8c667b5d99ea19` |
| 12 | Single, core | 28 | 8 | 180 | 80 | .2 | unset | 8192 / 4096 | 7,682 | `74334c3629dedc3d` |
| 13 | Single, core | 28 | 8 | 180 | 80 | .2 | unset | 8192 / 4096 | 7,295 | `9303f266cb8c258d` |
| 14 | Single, core | 28 | 8 | 180 | 80 | .2 | unset | 8192 / 4096 | 7,295 | `9303f266cb8c258d` |
| 15 original | Single, core | 22 | 5 | 120 | 50 | .2 | unset | 8192 / 4096 | 7,792 | `dcf45bc67239800a` |
| 15 release | Single, core | 28 | 8 | 180 | 80 | .2 | unset | 8192 / 4096 | 3,307 | `507874ddba937d73` |

S4 has 11 files. Each other historical package has four files. Local extracted sources for S10, S11, S12 and the original S15 matched every corresponding ZIP member byte for byte. S4 includes separate YAML and prompt files for the scouts and fixer. Archive member UNIX modes were 100666 (S1–3 and S5), 0600 (S6) and 100644 (all other packages). Extraction errors specific to file permissions are unobserved.

## Behavior in the submitted files

The middle column records instructions actually present in the archived files. The last column describes risks those instructions can introduce. The leaderboard scores cannot identify which instructions the model followed on a particular issue.

| S | Prompt and tool changes, patch strategy, recovery and validation | Risks and observed association |
|---:|---|---|
| 1 | Replaced starter analyzer/adapter with one maintainer. Locate by identifier or graph, inspect callers, reproduce when cheap, make small exact-string edits, reread after failure, run focused pytest, check status and submit. | No explicit limit on retries. Score 0.13 establishes an initial comparison point. |
| 2 | Compressed six steps to four. Locate in 4–5 calls, edit before reproducing, check one repro or test and edit by call 15. Retained reread-and-retry guidance. | Smaller thought/output allowances and earlier edit policy changed together. Score stayed at 0.13. |
| 3 | Required a contract and repro, per-call state summary, explicit edit justification, guarded replacement after two failures, at most one repro repair, optional focused test and compilation before submission. | `write_file` for an absolute scratch path conflicts with the tool's path contract. The downloadable 0.2.11 implementation rejects such paths. The historical binary and outcome are unknown. Reconciling many required steps with five minutes may crowd out implementation. Score 0.12. |
| 4 | Two concurrent scouts locate code and infer requirements, then a fixer verifies leads, batches searches, handles parallel paths and takes a shell fallback on malformed calls. Focused test or compile, then submit. | Extra model calls and rereads can draw from the same wall clock. The fixer exposes graph tools that its own prompt discourages. Score 0.08, lowest scored run. |
| 5 | Restored one agent, removed graph declarations, used exact grep, then a minimal edit or write, one targeted test, a correction and submit. Added first-edit and exploration cutoffs. | The instruction to make a best guess at the cutoff can target a wrong symbol. Recovery after an exact-edit failure is underspecified. Bundle scored 0.15. |
| 6 | Same three YAML payloads as S5. Required ordered edit arguments, a uniqueness guard and fallback after two failures. After a passing focused test, run its whole test file and print full diff. | Extra validation and full diff can add latency/context. The API and screenshot report a generic system error. Its cause remains unknown. |
| 7 | Same three YAML payloads as S5. Used distinctive title words, batched searches, checks of parallel implementations, small exact edits, shell fallback for missing arguments and explicit scratch hygiene. Used targeted tests and status. | Broad parallel-path guidance can extend scope. Score 0.17 followed S5's 0.15 with multiple simultaneous changes. |
| 8 | Versus S7, shortened the command timeout, added 1–4 sentence reasoning guidance, ordered edit arguments, mandatory 50–100-line rereads, a two-failure fallback and sync of documentation variants. Narrowed pytest to a keyword or test. | Fixed rereads can consume calls on unchanged files. Updating every similar variant can expand the patch beyond the issue. The 0.20 observation was followed by two lower scores from identical local ZIPs. |
| 9 | Versus S8, changed sampling and the prompt. Added progress text, a heredoc template, one-strike fallback even on match errors, caller searches, two-layout import path, plugin alternative, py_compile and intent-to-add. | Largest single-agent prompt. Additional turns or compulsory fallback can cost time and distract from diagnosis. Score 0.17. |
| 10 | S8 YAML. Eight prompt lines changed (19–21, 25–27, 30, 34). Distinguished missing parameters from match errors, expanded caller/naming instructions, used workspace-only imports, plugin fallback plus compile and forced intent-to-add for new files. | Source-layout packages can be missed by the flat path. Extra edits and force-adding an ignored file can widen scope. Score 0.17. |
| 11 | S8 YAML, six changed prompt lines. Added proxy/sibling examples, two-layout test imports and plugin-specific instructions. Retained S8's two-failure fallback. | Its collection fallback example omits the test invocation's import path. “Sibling methods” can encourage editing an unrelated implementation. Score 0.13. |
| 12 | S8 YAML. Four changed lines (25, 27, 30, 34). Added two-layout imports, behavior check when collection fails on an optional plugin, and compile before submit. Retained S8 editing and retry policy. | Syntax checks can succeed on a behaviorally wrong patch. One run scored 0.15, within the observed S8-repeat range. |
| 13 | The S8 package in full, including the same validation and recovery instructions. | Scored 0.13. No local source change explains the difference from S8. |
| 14 | The S8 package in full. | Scored 0.12. This further weakens attribution of small score differences to prompt wording. |
| 15 original | S8 agent/sampling files. Ten prompt lines changed (4, 19, 25, 27, 30, 38–42). Split structured edit recovery, shortened requested reasoning, added two-layout imports, plugin fallback and earlier cutoffs. All four evaluation limits decreased. | The original caps can interrupt a promising task. Its inline reproduction guidance omits the explicit import path on the heredoc branch. No leaderboard result or controlled live comparison. |

The net score movements coincide with bundled changes. The rise from S4 to S5 is consistent with avoiding scout overhead, while the fall from S8 to S9 is consistent with several alternative mechanisms. Removing a graph tool, shortening a prompt or changing a retry rule has no isolated score effect in this history. The archive identity check is stronger evidence than any one sequential comparison. S8, the preserved best copy, S13 and S14 all hash to `9303f266cb8c258da5cd1acd1c833e1d97357b1ad765bf6b75c1aa94822821a4`.

The optimized S15 is a separate unevaluated revision of the same entry. Its per-task caps return to 28 tools, 8 minutes, 180 seconds per command and 80 turns. The release manifest and before/after tests identify precisely which files ship. [Submission 15 architecture](README.md) · [Changes](CHANGELOG.md) · [Validation](VALIDATION_REPORT.md)
