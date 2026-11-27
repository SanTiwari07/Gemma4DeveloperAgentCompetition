# Final verdict — 27 November 2026

**GO for manual submission of the [optimized Submission 15 archive](submission.zip).** Prefer it over the original Submission 15. It passes the organizer’s compiler, restores a tested budget envelope and corrects reproducible defects in import handling and release verification. Its advantage over the 0.20 baseline on real tasks remains unknown.

| Decision | Evidence |
|---|---|
| Is the release ready? | Yes for manual upload. The final archive contains exactly four reviewed files and reproduces from both packagers. The compiler resolved the model configuration, includes and tools. A scripted ADK run delivered a patch that passed a test in a fresh checkout. |
| What improved measurably? | The reviewed system prompt uses 649 tokens, versus 1,874 for the prepared candidate and 1,751 for the baseline. Local checks preserve an inherited import dependency. The official gate admits a 23rd counted operation. The final verifier rejects deliberately damaged or stale releases while preserving its input. |
| Which changes are promising but unproven? | Reusing relevant context, checking the enclosing symbol, bounding recovery, reviewing the actual diff and permitting harder tasks more time could improve correct patches per hour. A scripted model cannot test these decisions. |
| Is it stronger than the 0.20 submission? | Engineering improvements over the baseline are observable. Score superiority is undetermined. S8, S13 and S14 are locally byte-identical and scored 0.20, 0.13 and 0.12. The mean of their displayed scores is 0.15; none is an estimate of this final candidate’s score. |
| Does the evidence support 0.24 or 0.26? | These remain targets. There were zero paired autonomous Gemma holdout tasks and no Kaggle run of either version of Submission 15. External 0.24 reports do not provide a transferable success rate. |
| What could still go wrong? | The shorter prompt may omit a cue that helped a particular issue. A model can still choose the wrong target, produce an invalid edit or stop early. Eight-minute ceilings leave room for useful late work but could exceed the overall generation allowance if too many tasks run long. Validation can fail for environment or behavioral reasons. |
| Why stop now? | All available release and compatibility checks passed. Additional runtime agents, tools, prompt rules or sampler changes would introduce unmeasured differences on the last planned entry. |

**Artifact:** 2,387 bytes, SHA-256 `507874ddba937d7383735afa868d3812c5eca91f79948a3f4e9244f138d9bbba`. Kaggle reported one submission available on the November 27 check. No upload was performed. The original candidate is recoverable from the [complete backup](backup_original.zip). [Validation report](VALIDATION_REPORT.md) · [Ablations](ABLATION_RESULTS.md) · [Runtime evidence](RUNTIME_ANALYSIS.md)
