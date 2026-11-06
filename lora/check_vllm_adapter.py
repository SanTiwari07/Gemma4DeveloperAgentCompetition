"""Check that a running vLLM server really applies a LoRA adapter, with the gemma4 parsers.

Run it in a Kaggle 4xL4 notebook (internet off) against a server started the way the
scorer starts it: the competition wheelhouse's adk_submission VllmServer with
discover_adapters(<submission root>) (pass the root, not the adapter folder). On a
rented GPU, --print-launch prints a plain `vllm serve` command with the scorer's flags.
Stdlib only.

Tests (all against the OpenAI-compatible API):
  models   /v1/models lists the base model and the adapter.
  effect   same prompt, temperature 0, base vs adapter: tokens or logprobs must differ.
           Identical output means the adapter is loaded but not applied (the silent-wipe
           bug in discussion 743508) or its lora_B is zero.
  tools    v3 system prompt + harness-style task prompt + the 9 tools, thinking on: the
           reply must come back as parsed tool_calls with JSON arguments, the reasoning in
           its own field, and no raw <|tool_call> / <|channel> markers in `content`.
  long     a ~20k-token prompt completes through the adapter (discussion 744331: with
           LoRA buffers oversized, long prompts waited forever).
  latency  wall time and decode speed, base vs adapter, for tool-call turns. Use the
           ratio to judge whether the 8-minute task cap still fits 12 hours.
Optional --server-log parses KV cache size and LoRA load lines from the vLLM log.

Example (Kaggle notebook cell, server already running on :8000):
  !python check_vllm_adapter.py --base-url http://127.0.0.1:8000/v1 --adapter main_lora \
      --server-log /kaggle/working/vllm.log --report /kaggle/working/adapter_check.json
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sft_common import (  # noqa: E402
    BASE_MODEL,
    TOOL_SCHEMAS,
    declared_tools,
    load_tasks,
    load_v3,
    parse_flat_yaml_numbers,
    reconstruct_user_prompt,
)

RAW_MARKERS = ("<|tool_call>", "<tool_call|>", "<|channel>", "<channel|>")


def http(method: str, url: str, body: dict | None = None, timeout: float = 120.0) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


class Checker:
    def __init__(self, args):
        self.args = args
        self.base_url = args.base_url.rstrip("/")
        self.results: dict[str, dict] = {}
        v3 = load_v3()
        self.system_prompt = v3["SYSTEM_PROMPT"]
        self.budget = parse_flat_yaml_numbers(v3["FILES"]["eval_config.yaml"])
        if args.tools_json:
            self.tools = json.loads(Path(args.tools_json).read_text(encoding="utf-8"))
        else:
            self.tools = [TOOL_SCHEMAS[n] for n in declared_tools(v3["FILES"]["agent.yaml"])]
        self.base_model = args.base_model

    def record(self, name, status, **details):
        self.results[name] = {"status": status, **details}
        print(f"[{status}] {name}: " + json.dumps(details, ensure_ascii=False)[:600])

    def chat(self, model, messages, timeout=None, **params):
        body = {"model": model, "messages": messages, **params}
        t0 = time.time()
        out = http("POST", f"{self.base_url}/chat/completions", body, timeout or self.args.timeout)
        return out, time.time() - t0

    # ------------------------------------------------------------------ tests

    def test_models(self):
        ids = [m["id"] for m in http("GET", f"{self.base_url}/models", timeout=30)["data"]]
        if not self.base_model:
            self.base_model = next((i for i in ids if i != self.args.adapter), ids[0] if ids else BASE_MODEL)
        ok = self.args.adapter in ids
        self.record("models", "PASS" if ok else "FAIL", served=ids, base=self.base_model,
                    hint=None if ok else "adapter not registered: check discover_adapters(<submission root>) "
                                         "and the adapter: line in agent.yaml")

    def test_effect(self):
        msgs = [{"role": "user", "content": "List the first ten prime numbers, comma separated."}]
        params = dict(temperature=0, max_tokens=24, logprobs=True, top_logprobs=1,
                      chat_template_kwargs={"enable_thinking": False})
        outs = {}
        for model in (self.base_model, self.args.adapter):
            resp, _ = self.chat(model, msgs, **params)
            choice = resp["choices"][0]
            lps = [t["logprob"] for t in ((choice.get("logprobs") or {}).get("content") or [])]
            outs[model] = (choice["message"].get("content") or "", lps)
        (bt, bl), (at, al) = outs[self.base_model], outs[self.args.adapter]
        n = min(len(bl), len(al))
        max_diff = max((abs(x - y) for x, y in zip(bl[:n], al[:n])), default=0.0)
        same = bt == at and max_diff < 1e-4
        self.record("effect", "FAIL" if same else "PASS", base_text=bt[:80], adapter_text=at[:80],
                    max_logprob_diff=round(max_diff, 6), compared_tokens=n,
                    hint="adapter output equals the base: weights not applied (see 743508) or lora_B is zero"
                    if same else None)

    def _task_messages(self):
        tasks = load_tasks()
        task = tasks.get(self.args.task_id) or next(iter(tasks.values()))
        return [{"role": "system", "content": self.system_prompt},
                {"role": "user", "content": reconstruct_user_prompt(task, self.budget)}]

    def _tool_params(self, max_tokens):
        params = dict(tools=self.tools, tool_choice="auto", temperature=0.2, top_p=0.95,
                      max_tokens=max_tokens, chat_template_kwargs={"enable_thinking": True})
        if self.args.thinking_token_budget:
            params["thinking_token_budget"] = self.args.thinking_token_budget
        return params

    def test_tools(self):
        names = {t["function"]["name"] for t in self.tools}
        for model in (self.base_model, self.args.adapter):
            resp, secs = self.chat(model, self._task_messages(), **self._tool_params(self.args.max_tokens))
            choice = resp["choices"][0]
            msg = choice["message"]
            calls = msg.get("tool_calls") or []
            problems = []
            if not calls:
                problems.append("no parsed tool_calls")
            for c in calls:
                if c["function"]["name"] not in names:
                    problems.append(f"undeclared tool {c['function']['name']}")
                try:
                    json.loads(c["function"].get("arguments") or "{}")
                except json.JSONDecodeError:
                    problems.append("arguments are not JSON")
            content = msg.get("content") or ""
            leaked = [m for m in RAW_MARKERS if m in content]
            if leaked:
                problems.append(f"raw markers in content: {leaked}")
            reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
            if not reasoning:
                problems.append("no reasoning field (thinking off, or reasoning parser not active)")
            status = "PASS" if not problems else ("WARN" if calls and not leaked and len(problems) == 1
                                                  and "reasoning" in problems[0] else "FAIL")
            self.record(f"tools[{model}]", status, problems=problems,
                        calls=[(c["function"]["name"], (c["function"].get("arguments") or "")[:120]) for c in calls],
                        finish_reason=choice.get("finish_reason"), reasoning_chars=len(reasoning),
                        seconds=round(secs, 1), usage=resp.get("usage"))

    def test_long(self):
        line = "def helper_{i}(value):\n    return value * {i} + len(str(value))  # filler\n"
        filler = "".join(line.format(i=i) for i in range(int(self.args.long_tokens / 22)))
        msgs = [{"role": "user", "content": "Here is a file:\n" + filler + "\nReply with the word OK."}]
        try:
            resp, secs = self.chat(self.args.adapter, msgs, timeout=self.args.long_timeout,
                                   temperature=0, max_tokens=8,
                                   chat_template_kwargs={"enable_thinking": False})
            self.record("long", "PASS", prompt_tokens=(resp.get("usage") or {}).get("prompt_tokens"),
                        seconds=round(secs, 1))
        except (urllib.error.URLError, TimeoutError) as exc:
            self.record("long", "FAIL", error=str(exc)[:200],
                        hint="long prompt did not finish: KV cache too small with LoRA (see 744331)")

    def test_latency(self):
        stats = {}
        for model in (self.base_model, self.args.adapter):
            secs, toks = [], []
            for _ in range(self.args.latency_runs):
                resp, s = self.chat(model, self._task_messages(), **self._tool_params(512))
                secs.append(s)
                toks.append((resp.get("usage") or {}).get("completion_tokens") or 0)
            stats[model] = {"mean_seconds": round(sum(secs) / len(secs), 2),
                            "tokens_per_second": round(sum(toks) / max(sum(secs), 1e-9), 1),
                            "mean_completion_tokens": round(sum(toks) / len(toks), 1)}
        base, lora = stats[self.base_model], stats[self.args.adapter]
        ratio = lora["mean_seconds"] / max(base["mean_seconds"], 1e-9)
        decode_ratio = base["tokens_per_second"] / max(lora["tokens_per_second"], 1e-9)
        status = "PASS" if ratio < 1.15 else "WARN"
        self.record("latency", status, per_model=stats, turn_time_ratio=round(ratio, 2),
                    decode_slowdown=round(decode_ratio, 2),
                    hint="adapter turns are >15% slower: an 8-min cap may push the run past 12 h; "
                         "consider package_lora_submission.py --budget lora-safe" if status == "WARN" else None)

    def parse_log(self):
        text = Path(self.args.server_log).read_text(encoding="utf-8", errors="replace")
        kv = re.findall(r"GPU KV cache size:\s*([\d,]+)\s*tokens", text)
        loaded = len(re.findall(r"Successfully loaded LoRA weights", text))
        missing = len(re.findall(r"No LoRA weights found", text))
        rank = re.findall(r"max[_-]lora[_-]rank[\"'=:\s]+(\d+)", text)
        kv_tokens = int(kv[-1].replace(",", "")) if kv else None
        status = "PASS" if kv_tokens and kv_tokens >= 24000 else "WARN"
        self.record("server_log", status, kv_cache_tokens=kv_tokens, lora_modules_loaded=loaded,
                    lora_modules_missing=missing, max_lora_rank=rank[-1] if rank else None,
                    hint="KV cache under ~24k tokens: long agent turns may stall" if status == "WARN" else None)


def print_launch(args):
    rank = args.max_lora_rank
    cmd = [
        "vllm", "serve", args.model_path, "--served-model-name", BASE_MODEL,
        "--tensor-parallel-size", str(args.tp), "--gpu-memory-utilization", "0.80",
        "--max-model-len", "32768", "--enable-auto-tool-choice",
        "--tool-call-parser", "gemma4", "--reasoning-parser", "gemma4",
        "--enable-lora", "--max-loras", "1", "--max-lora-rank", str(rank),
        "--lora-modules", f"{args.adapter}={args.adapter_path}", "--port", "8000",
    ]
    print(" ".join(shlex.quote(c) for c in cmd) + " 2>&1 | tee vllm.log")
    print("# Mirrors HARNESS_README 3.1 plus the forum-reported scorer value gpu_memory_utilization=0.80.")
    print("# The scorer also sets reasoning_config start/end strings <|channel> / <channel|>; on Kaggle,")
    print("# start the server through the wheelhouse's adk_submission VllmServer instead, so every flag")
    print("# (including LoRA sizing from discover_adapters) matches the scorer exactly.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    ap.add_argument("--adapter", default="main_lora")
    ap.add_argument("--base-model", help="served base model id (default: from /v1/models)")
    ap.add_argument("--tests", default="models,effect,tools,long,latency")
    ap.add_argument("--tools-json", help="real tools array captured from a harness request")
    ap.add_argument("--task-id", default="fastapi_15661")
    ap.add_argument("--max-tokens", type=int, default=4096)
    ap.add_argument("--thinking-token-budget", type=int, default=0,
                    help="send vLLM's thinking_token_budget (the harness forwards 4096)")
    ap.add_argument("--long-tokens", type=int, default=20000)
    ap.add_argument("--long-timeout", type=float, default=600)
    ap.add_argument("--latency-runs", type=int, default=3)
    ap.add_argument("--timeout", type=float, default=300)
    ap.add_argument("--server-log")
    ap.add_argument("--report")
    ap.add_argument("--print-launch", action="store_true", help="print a vllm serve command and exit")
    ap.add_argument("--model-path", default="/kaggle/input/gemma-4-31b-it-qat-w4a16-ct")
    ap.add_argument("--adapter-path", default="/kaggle/working/submission/adapters/main_lora")
    ap.add_argument("--max-lora-rank", type=int, default=16)
    ap.add_argument("--tp", type=int, default=4)
    args = ap.parse_args(argv)

    if args.print_launch:
        print_launch(args)
        return 0
    checker = Checker(args)
    tests = [t.strip() for t in args.tests.split(",") if t.strip()]
    if "models" not in tests:
        tests.insert(0, "models")
    unknown = [t for t in tests if not hasattr(checker, f"test_{t}")]
    if unknown:
        ap.error(f"unknown tests {unknown}")
    for name in tests:
        try:
            getattr(checker, f"test_{name}")()
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError, json.JSONDecodeError) as exc:
            checker.record(name, "FAIL", error=f"{type(exc).__name__}: {str(exc)[:300]}")
        if name == "models" and checker.results["models"]["status"] == "FAIL":
            break
    if args.server_log:
        checker.parse_log()
    if args.report:
        Path(args.report).write_text(json.dumps(checker.results, indent=2), encoding="utf-8")
    failed = [k for k, v in checker.results.items() if v["status"] == "FAIL"]
    print("RESULT:", "FAIL " + ", ".join(failed) if failed else "all checks passed (see WARN lines)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
