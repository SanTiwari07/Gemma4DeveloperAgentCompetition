# LoRA post-training plan: Gemma 4 Developer Agent

Written 2026-11-06; updated the same day with fatu/gemma4-dev-agent `RESULTS.md`. Final
submission deadline is 2026-12-02 (26 days, 1 submission a day, 14–33 h scoring queue).
The plan assumes the v3 prompt bundle (`submissions/submission_3/submission.zip`) stays the base: same
prompt, same tools, same budgets.

Scorer stack: vLLM 0.19.1, swegemma 0.2.11, adk-submission 0.2.13 (wheelhouse). Use the
same versions locally.

## 0. Starting point and what others already learned

- **v3 prompt-only:** about 10/58 (0.17) on average. Public-leaderboard runs vary by about
  ±3 tasks, so one leaderboard number is weak evidence. The best public score is about 0.24.
- **The hidden test set is about 120 tasks from private repositories** (Data page). What
  can carry over is behaviour, not knowledge of the four public repos.
- **Where 31B fails** (fatu, LLM-judged root causes on the 129 local tasks):

  | Cause | Share | Fixable by behaviour training? |
  | :--- | :--- | :--- |
  | Hidden spec | 30% | No |
  | Budget or timeouts | 28% | Yes |
  | Wrong files | 16% | Yes |
  | Other | 26% | Mixed |

  `edit_file` calls fail 34% of the time. One cause is a parser bug: a string argument
  ending in a backtick makes the gemma4 parser drop an argument, and the model then resends
  the same broken call (once 9 times in a row).
- **Local is easier than the leaderboard.** fatu's 31B at a 7 min / 28 call setting solved
  51/129 local tasks in one pass. Their leaderboard-to-local ratio is about 0.7 for 31B.
- **LoRA results so far are negative or noise:**
  - fatu, small models: E4B/E2B adapters at r8–r32 (trained on the public kit or on about 65
    teacher trajectories) gave no gain or a self-copying loop. In the loop the next tool
    call equals the previous one in 65–85% of calls, against 2–8% for the base model.
    Held-out NLL barely moved, and a lower NLL did not predict agent behaviour.
  - A 20-step canary trained on teacher data without thoughts removed thinking entirely.
  - Forum, 31B: an r16 / alpha 32 adapter loads and scores (0.17 at 6 min / thinking 2048)
    but ran past 12 h at 8 min / 4096, because each step was about 29% slower (755677).
    Other 31B adapters matched or lost to the base model (750713). There, alpha/r = 2 caused
    loops, and training without thoughts while inferring with them caused huge thoughts.
- **Serving traps:**
  - An adapter that is listed but silently not applied (743508, fixed in wheelhouse v23 and
    later).
  - Oversized LoRA buffers that shrank the KV cache (744331; r16 now keeps about 27.7k
    tokens).
  - `adapter:` set in `agent.yaml` without `adapters/<name>/` fails every task with
    AdapterNotFoundError.
  - The official `sample_submission` adapter has every `lora_B` equal to zero, so it is a
    no-op. The packager rejects adapters like it.
- **Target 0.24–0.29 means +4 to +7 tasks** over the v3 mean. No public LoRA has shown a gain
  yet, so every stage has a gate, and a real no-adapter control is part of every
  comparison.

## 1. Data

### Rules (checked 2026-11-06)
- Discussion 742807, Kaggle staff: external models are fine "in accordance with their model
  license terms".
- Winner license: Apache 2.0. External data and models must be public at reasonable cost
  (2.6). Don't pass Competition Data to non-participants (2.4.b).
- So:
  - No outputs from closed, proprietary API models.
  - Open-weight permissive teachers only: check the exact checkpoint's license.
  - Self-host the teacher when it reads `tasks.jsonl` tasks.
  - CC BY 4.0 data is fine with attribution.

### Sources, in priority order
**A0. The public LoRA kit, native tier. Start here: it is free.**
- dmitriigluzdov's kit: 103 resolved Gemma 4 31B trajectories on 55 SWE-rebench tasks in
  52 repositories, none shared with the competition. CC BY 4.0: credit Dmitrii Gluzdov /
  Nebius / White Circle.
- Generated with the Budget-Fit configuration, which v3 is built on, on the official
  serving stack.
- Stored call by call: each step keeps the request exactly as served (messages, earlier
  thoughts, tools) plus the reply. That is the ideal training format.
- Ingest it with `trajectories_to_sft.py --kit-jsonl lora_native_resolved.jsonl`. The real
  tool schemas are read from its requests.
- Caveat: 67–78 of the 103 trajectories write repro or scratch scripts into the workspace,
  which v3's prompt forbids. Pick one way to handle it:
  - (a) train under v3's prompt, with those writes as weight-0 context (what the converter
    does now);
  - (b) port fatu's fuller fix: move those files to /tmp in every message, rewrite the
    writes as heredocs, and repair the patch-size answers;
  - (c) train and deploy with the kit's own prompt (`--system-prompt trace`).

  Option (a) is the cheapest first run.

**A. Rejection sampling from Gemma 31B on the 129 public tasks (on-policy data).**
- Run `swegemma eval` with the exact v3 bundle, 4–8 samples per task, temperature 0.2–0.9.
- Pass the same budgets the scorer prints: `--max-turns 80`, and `--max-time-minutes 8` as an
  integer. The local CLI otherwise leaves out the "Max loop iterations" line and prints a
  float time; the converter counts prompts without the turns line.
- Expected yield: with 51/129 solved in a single pass, 8 samples should cover roughly 70–85
  tasks (an estimate). 17 tasks have environment defects where even the gold patch fails.
- **Verify in the Docker sandbox** (the scorer image), not the subprocess sandbox. fatu found
  subprocess false positives: requests tasks imported the harness venv's own requests, and
  `pytest-httpbin` / `inline_snapshot` were missing. A wrong "resolved" label puts a wrong
  trajectory into training.
- Get per-call request logs, not just ATIF traces. fatu ran with a "trajectory log",
  `<run>/traj/*.jsonl`; find the matching swegemma 0.2.11 option, or log requests with a
  LiteLLM callback. ATIF traces can't show compaction, so ATIF-derived segments are flagged.

**B. Teacher trajectories in the same harness**, from an open-weight coder model registered
with `--models-yaml`, at the same 28-call / 8-minute budget. Keep teacher thoughts only when
every step is within 4096 tokens. Expect style drift: fatu's teacher-model data had 60% same-tool
consecutive calls against 40% for 31B.

**C. More mined tasks for repository diversity**, only after A0/A show a gain.

**Not recommended:** public SWE-agent/OpenHands trajectory sets. In one curated set of 1,427
Qwen trajectories, only 13 fit 28 calls. Also no gold-patch trajectories with invented tool
outputs.

### Hardware for generation
- **Kaggle L4×4:** the same stack as the scorer; about 15 h of quota a week at the 2× rate.
  Use it for checks and timing, not for bulk generation.
- **Rented GPU:** 1× H100 80GB or RTX PRO 6000 96GB plus a 16–32 vCPU host for Docker. fatu
  ran all 129 tasks with 31B in about 3.2 h at concurrency 3 on one RTX PRO 6000. 8 passes is
  about 25 GPU-hours, roughly $50–100.

### Step 0: before generating anything
- Run 3 tasks with a per-call request log.
- Confirm the system message is v3's prompt plus ADK's suffix,
  `\n\n\nYou are an agent. Your internal name is "swe_agent".`
  (`sft_common.served_system_prompt`).
- Confirm the first user message matches the scorer's format.
- Confirm a nudge drops earlier thoughts.
- Save the real tools array as `tools.json`, or take it from the kit.

## 2. Training setup

- **Unit = one model call:** the exact input it was served plus the reply.
  - The converter merges calls whose inputs extend each other into one segment.
  - A nudge (which drops old thoughts), a compaction or a history reset starts a new
    segment.
  - Trained replies have `weight: 1`. History, tool errors, schema violations,
    backtick-ended arguments, scratch writes and text-only replies that drew a nudge have
    `weight: 0`.
  - A failed call resent byte for byte is cut from the trajectory.
- **Token-level prefix check before packing a segment** (fatu's render findings):
  - The template closes a thought with `\n<channel|>`, and 171/411 generated thoughts lacked
    the newline.
  - A text+tool reply, or a reply without thought after a tool response, re-renders
    differently in later histories.
  - When the prefix property fails at token level, fall back to one sequence per call.
  - Labels end with the stop token the server emitted: `<|tool_response>` after tool calls,
    `<turn|>` after text.
  - Check that `apply_chat_template(messages, tools=tools)` matches vLLM's rendering of the
    same request.
- **Base weights:** dequantize the official `-ct` checkpoint to bf16. fatu confirmed
  transformers' decompression equals a manual int4 unpack bit for bit.
- **Wrapper:** PEFT has to target the `.linear` inside `Gemma4ClippableLinear`. The packager
  strips `.linear` from names on export.
- **Method:** QLoRA (frozen NF4 base, bf16 adapter) on 1× H100 80GB first; bf16 LoRA on an
  H200 or RTX PRO 6000 96GB later.
- **Targets:** `q,k,v,o,gate,up,down` on language-model decoder layers only. Some 31B layers
  have no `v_proj` (k = v), so expect about 410 modules, not 420.
- **Rank 16, lora_alpha = r** (scale 1.0). Sweep scale 0.5 with `--lora-alpha` at packaging
  time; never ship scale 2.0.
- **Thinking:** train only on replies with native thoughts, in the format the server re-sends
  them. Never train without thoughts while inferring with thinking on.
- **Against copy loops:**
  - Use on-policy data (A0/A).
  - Keep the LR low: 2e-5–5e-5. fatu's r32 at 3e-5 on 65 off-policy trajectories still
    looped.
  - Train 1–2 epochs and keep each epoch's adapter.
  - Run an agent eval during training (10 tasks every N steps). Watch the identical
    consecutive tool-call rate: 2–8% is healthy, 65–85% means a loop.
- **Other hyperparameters:** effective batch 8–16 segments, `max_length` 32768, drop rather
  than truncate.
- **Cost:** about 450K label tokens for the kit alone (fatu's count). One QLoRA run is a few
  GPU-hours, about $10–30.
- **Reference toolchain:** fatu's repo has `dequant_ct.py`, `render.py` (prefix check,
  packing), `parser_check.py` (vLLM gemma4 parsers), `sft_lora.py` and `lora_probe.py`. I
  saw no license file there, so treat it as reference and ask the author before copying code.

## 3. Packaging and the vLLM loading check

1. `python package_lora_submission.py --adapter-dir <adapter> --out submission_lora.zip`
   - Takes v3's files byte for byte, adds `adapter: main_lora`, and checks rank, dtype, A/B
     pairs, dimensions against the sample adapter, all-zero `lora_B`, NaN/Inf, extensions
     and the size limit.
   - Normalizes tensor names and re-reads the zip after writing it.
2. On Kaggle L4×4 with the latest wheelhouse, start the server through adk_submission
   `VllmServer` with `discover_adapters(<submission root>)`. Then run
   `check_vllm_adapter.py`, which tests: models, effect, tool and reasoning parsing, a 20k
   prompt, base-vs-adapter latency, and KV cache tokens from the log.
3. Run a 10-task smoke test with the zip. Confirm in the traces that requests went to the
   adapter, and compute the identical-consecutive-call rate.
4. 12-hour check: 120 tasks × median task time + setup must stay under about 10 h. Otherwise
   package with `--budget lora-safe` (6 min, thinking 2048).

## 4. Evaluation gates

- **Every comparison needs a real no-adapter control**: the same bundle, the same server and
  the same time window, so GPU speed doesn't bias the time cap. Run at least 2 passes each.
  fatu's rule: the LoRA counts only if both its passes beat both control passes by more
  than the controls differ from each other.
- **Gate 1 (local, held out):**
  - Kit-only adapter: the 129 public tasks are themselves held out, since the kit shares no
    repository with them.
  - Adapters that use the public tasks: leave-repo-out (train without rich, evaluate on all
    48 rich tasks, and the reverse).
  - Pass: at least +3 tasks out of 48 on the mean, no rise in timeouts, a copy rate under
    10%.
- **Gate 2 (leaderboard):** act only on a difference of 3 or more tasks, or confirm with a
  second submission.
- **Final selection:** the best LoRA bundle plus the best prompt-only bundle.

## 5. Timeline

| Dates | Work |
| :--- | :--- |
| Nov 6–8 | Step 0; convert the kit (A0); dequantize; template parity check; start rejection sampling (A) |
| Nov 9–12 | First QLoRA run on the kit; Gate 1 with control; alpha 0.5r / epoch-1 variants |
| Nov 13–16 | Add on-policy A data; Kaggle L4×4 check and timing; first LoRA leaderboard submission |
| Nov 17–25 | Iterate (B, C if Gate 1 passed). Team-merge deadline Nov 25 |
| Nov 26–Dec 2 | Pick the 2 final submissions |

## 6. Files in this folder

| File | What it does | Tested here |
| :--- | :--- | :--- |
| `sft_common.py` | v3 prompt and files without building a zip; served system prompt (with ADK suffix); tool schemas; prompt fallback; protected-path rule | yes |
| `trajectories_to_sft.py` | Kit call-level rows, swegemma ATIF traces or OpenAI-format JSONL → segment records with loss weights, cleaning, per-task selection, holdout split | yes, on synthetic traces and a synthetic kit row |
| `package_lora_submission.py` | Adapter checks, name normalization, alpha override, v3 bundle + `adapter: main_lora`, zip | yes, on synthetic and official adapters |
| `check_vllm_adapter.py` | Load, effect, parser, long-context and latency checks against a live vLLM server | against a mock server only; needs 4×L4 |
| `make_sample_traces.py`, `make_sample_adapter.py` | Write SYNTHETIC test inputs to `sample_data/`. Never train on or submit these | yes |

Quick start on sample data:
```
python make_sample_traces.py
python trajectories_to_sft.py --results-dir sample_data/run_a --results-dir sample_data/run_b --results-dir sample_data/run_c --kit-jsonl sample_data/run_kit/kit_sample.jsonl --out sample_out/sft_sample
python make_sample_adapter.py
python package_lora_submission.py --adapter-dir sample_data/fake_adapter_r16 --out sample_out/TEST_ONLY_submission_fake_lora.zip
```

## 7. Open risks

- **Converter not run on real data.** The real kit file and real swegemma traces haven't
  been through it yet; its kit reader follows fatu's `convert_kit.py`. Step 0 and the first
  kit conversion settle this.
- **Copy loops may appear on 31B too.** The small models looped with every recipe tried so
  far.
- **Most failures may not be trainable.** Hidden spec (30% of 31B failures) can't be fixed
  by behaviour training; the reachable levers are budget/timeouts (28%) and edit-call
  failures.
- **Slowdown.** The 29% adapter slowdown can cancel a gain; time the adapter before spending
  a submission on it.
- **Scorer changes.** The wheelhouse has had several LoRA fixes; re-check on the latest
  version before each LoRA submission.
