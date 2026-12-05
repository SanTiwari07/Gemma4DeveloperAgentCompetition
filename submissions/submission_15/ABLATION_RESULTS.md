# Controlled comparisons and ablations

**The final prompt is 1,225 tokens smaller than the prepared candidate, and the official tool gate admits six additional charged calls.** No experiment measured a higher Gemma task-resolution rate. The studies below use deterministic controls to isolate properties that can be verified on this machine.

## Same fixture, same scripted actions

The three releases were compiled separately with the organizer’s released compiler. Each used a fresh copy of the same tiny Git repository and identical scripted tool choices. The task was to make the public increment function add one. In the independent clone, its focused test failed before the change. The extracted patch applied cleanly, pytest passed afterward and the organizer’s JUnit checker confirmed the expected outcome. The finite script supplies the desired actions to every candidate. This establishes integration parity on the fixture. [Runnable comparison](test_harness_smoke.py)

| Outcome on the one scripted task | S8 baseline | Prepared S15 | Final S15 |
|---|---:|---:|---:|
| Standalone system prompt, UTF-8 bytes | 7,295 | 7,792 | 3,307 |
| Standalone system prompt, tokenizer IDs | 1,751 | 1,874 | 649 |
| Scripted function calls / charged calls | 5 / 3 | 5 / 3 | 5 / 3 |
| Nonempty patch / passes fresh-clone test | Yes / yes | Yes / yes | Yes / yes |
| Patch bytes | 172 | 172 | 172 |
| Syntax error / session timeout | None observed | None observed | None observed |
| Elapsed seconds, one local replay including boundary probe and JUnit checks | 1.709 | 1.501 | 1.605 |
| Actual Gemma inference requests | 0 | 0 | 0 |

All three patch digests were `0344e06ba42a9ac24f63aaf6221504a0c5e9daee6b9ea55d49c49618683b2a9a`. The scripted model emits five function-call responses and the runner stops at submission. The timing includes local subprocess and filesystem costs. The samples are sequential single observations and cannot rank inference speed. No hidden test, historical task outcome or reference patch generated this fixture.

## Changes tested individually

| Change under test | Control → intervention | Observed result | What remains unknown |
|---|---|---|---|
| Charged-call cap | Change only 22 → 28 in the official gate; keep a five-minute timer and time remaining | On read 23, original returned `BudgetExceeded`; baseline and final succeeded. Count remained at 22 on rejection. | How often an additional call produces a correct patch, or consumes time needed by another task |
| Standing instructions | Encode each ZIP’s exact prompt with the selected checkpoint’s tokenizer, with special tokens disabled | Final saves 1,225 IDs (65.4%) vs original and 1,102 (62.9%) vs S8. Model, tool list and generation settings match. | Actual conversation size, cache hits, reasoning tokens, latency and correct edits |
| Python import paths | Flat and src checkout plus one dependency available only on a pre-existing path | Replacing the path lost the dependency; prepending the checkout retained it and passed the assertion. An installed-only layout could not satisfy the checkout test. | How often the hosted sandbox has this conflict |
| Symbol-aware validation | Same two classes and same-length edit; modify the wrong class or the intended one | Compilation accepted both edits. The behavior assertion failed on the wrong class and passed on the intended class. An ambiguous one-line anchor occurred twice. | Whether Gemma chooses the correct target unaided |
| Focused test selection | Same two-test fixture, same options, omit or include the exact pytest node | Omitted node ran both tests (one unrelated failure); named node ran the intended test (one pass). | Time saved in a real repository; the original S15 already encouraged focused tests |
| Reviewing a necessary new file | Compare `git diff HEAD` before and after intent-to-add in the same fresh repository | Only the second diff showed the new contents. | Frequency of new-file issues or ignored files |
| Archive integrity | Inject an extra member, then invoke the original or final verifier on a copy | Original returned success after overwriting the ZIP; final rejected the supplied artifact and preserved its bytes. | This gate protects packaging and has no direct effect on model decisions |
| Pin the reviewed prompt | Rebuild source, ZIP and notebook together with a blank prompt | Pre-pin verifier accepted the coherent empty release. The final verifier rejected the same case. | The pin identifies the reviewed text; it cannot assess the quality of a newly reviewed prompt |

For the tokenizer comparison use `tokenizers==0.23.3`, load the checkpoint’s `tokenizer.json` with `Tokenizer.from_file`, decode `prompts/system.md` as UTF-8 from each ZIP and count `len(tokenizer.encode(text, add_special_tokens=False).ids)`. The tokenizer file SHA-256 is `cc8d3a0ce36466ccc1278bf987df5f71db1719b9ca6b4118264f45cb627bfe0f`. These counts exclude tool schemas, chat wrappers and host-injected instructions. [Google checkpoint file at the measured revision](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct/blob/52f3f65bc7a02d555763bc923bd1d9094898219d/tokenizer.json) · [Local mechanics tests](test_release_mechanics.py)

## Limits on inference

The held-out Gemma task count for each candidate is **zero**. Actual correct-patch rate, regression rate, empty-patch rate, syntax-error rate, timeout rate, mean model/tool calls, total tokens, per-task inference time and resolved tasks per generation hour are all **unmeasured**. The single scripted example and its negative controls are deliberately designed fixtures. They have no statistical power to compare autonomous performance. The local host had an 8,151 MiB RTX 5060 Laptop GPU, no loaded competition model or equivalent inference endpoint, and no running Docker Linux engine. The official compiler and model-free ADK dispatch could run locally.

The eight-minute session cap, 180-second command cap and 80-turn limit revert to the previously scored configuration. Their independent score contributions were not measured. No new sampler settings, runtime agents, graph tools, memory system or adapter were added. The global budget still applies. [Runtime analysis](RUNTIME_ANALYSIS.md)
