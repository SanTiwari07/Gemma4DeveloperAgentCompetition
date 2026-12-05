# Attempt 18

Kaggle accepted submission **59204681** from **S18 V24 Reference Agent – Version 1** on December 1 at 5:28 p.m. IST. The exact submitted files are in [submitted](submitted/). The top-level ZIP is the other candidate tested. The submission receipt and latest observed official score are in [result.json](result.json). [Kaggle submission history](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions)

## Which agent was submitted

The submitted ZIP contains the unmodified v24 configuration published by Muhammed Idris under Apache 2.0. It runs Gemma 4 31B QAT with six tools, temperature 1.0, top-p 0.95, top-k 64, a 4,096-token thinking budget, 28 tool calls and an eight-minute limit per issue. The prompt tells the model to extract the behavioral contract, edit by call 12 and finish after a focused check and one repair. The author records one official public score of 0.24 for v24. [Published configuration and scores](https://www.kaggle.com/datasets/muhammedidris28/gemma4-agent-runs) · [Private packaging notebook](https://www.kaggle.com/code/santiwari07/s18-v24-reference-agent)

## Comparison on ten public development issues

Both agents ran under the organizer's harness on four Kaggle L4 GPUs, on the same five Rich and five FastAPI issues used in attempt 17's benchmark.

| Agent | Issues passed | Nonempty patches | Mean generation time including setup |
|---|---:|---:|---:|
| Published v24, submitted | 3/10 (30%) | 8/10 | 3 min 40 s |
| New attempt 18 candidate | 2/10 (20%) | 7/10 | 4 min 7 s |
| Earlier attempt 17, historical run | 3/10 (30%) | 9/10 | 3 min 19 s |

Both new runs passed rich_3894 and fastapi_14463. V24 also passed rich_3518. Three FastAPI verifications on each run stopped at test collection because inline_snapshot was missing. All ten issues count in the denominator. Attempt 17 previously passed the same three issues as v24 and scored 0.13 officially. These results support the choice between the two tested candidates but give little precision about the leaderboard score. [V24 task records](v24-results.jsonl) · [Alternative task records](s18-results.jsonl) · [Attempt 17 task records](../submission_17/s17-results.jsonl)

The Hugging Face paper informed the decision to compare actual tool use, patches and verifier outcomes inside the target harness. Its published adapters target Qwen3.8-27B. Both candidates used the competition's Gemma model without an adapter. No RL training was performed. [Hugging Face experiment](https://huggingface.co/blog/harness-adapters-at-scale)

The organizer's compiler and a scripted failing-to-passing patch replay succeeded for both ZIPs. The downloaded Kaggle packaging output matched the selected local ZIP byte for byte. Submitted SHA-256 is `56f825593cc14e2078bc64f77cbbd156908d0659b1747d9c459b1e8277e43ecb`.
