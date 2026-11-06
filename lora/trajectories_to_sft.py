"""Convert agent trajectories into chat-format SFT records (stdlib only).

The unit of training is one model call: the exact input it was served plus the reply.
Calls whose inputs extend each other (input of call k+1 = input of call k + reply k +
tool results) are merged into one record, a "segment", with several trained replies.
A harness nudge (which drops earlier thoughts from the history), a compaction summary or a
history reset starts a new segment, so no record trains on a history the model never saw.

Inputs (any mix, repeatable):
  --kit-jsonl F       call-level rows as in the public LoRA kit (dmitriigluzdov, CC BY 4.0,
                      lora_native_resolved.jsonl): {id, task_id, repository, resolved,
                      sft_examples: [{request: {messages, tools, ...}, response_message}]}.
                      Best source: inputs are exactly what the server received.
  --results-dir DIR   `swegemma eval --results-dir`: traces/trace_<id>.json (ATIF-style)
                      + task_results.jsonl. Per-call inputs are rebuilt from the trajectory
                      (thoughts dropped after a nudge); compaction is not visible in ATIF, so
                      such records are flagged when they pass the compaction threshold.
  --messages-jsonl F  {"instance_id", "resolved", "messages", ["tools"], ["source"]}: a whole
                      trajectory in OpenAI chat format (e.g. from a teacher harness).

Output: <out>.jsonl, <out>.holdout.jsonl (with --holdout-repos), <out>.stats.json,
<out>.tools.json. Record: {"id", "instance_id", "repo", "source", "segment", "tools",
"messages", "meta"}; every assistant message has "weight": 1 (a trained reply) or 0
(context only). Render with the Gemma 4 chat template at training time and run the token
level prefix check there (LORA_PLAN.md section 2).

Cleaning (from the public kit work in fatu/gemma4-dev-agent and the forum):
  - a call repeated byte for byte right after it failed is cut from the trajectory and every
    later history (the first failure stays, the next different action follows it);
  - weight 0 for: tool errors (bad arguments, unknown tool, old_string not found...; a failing
    command or test is not one), schema violations, a string argument ending in a backtick
    (the gemma4 parser then drops an argument), write_file of a scratch/repro script into
    /workspace (the v3 prompt says scratch files go to /tmp);
  - rejected: unresolved, no submit_patch, over the call budget, a thought over the thinking
    budget, edits to test or runner-config files, too long.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sft_common import (  # noqa: E402
    FREE_TOOLS,
    SUMMARY_PROMPT,
    TASKS_PATH,
    TOOL_SCHEMAS,
    declared_tools,
    is_protected_path,
    load_tasks,
    load_v3,
    parse_flat_yaml_numbers,
    reconstruct_user_prompt,
    served_system_prompt,
)

ROLE_MAP = {
    "agent": "assistant", "assistant": "assistant", "model": "assistant",
    "user": "user", "human": "user", "system": "system",
    "tool": "tool", "environment": "tool", "observation": "tool",
}
# status "error" with one of these types is normal work (a repro failing before the fix).
NORMAL_ERROR_TYPES = {"CommandError", "TimeoutExceeded"}
GARBLED_PATTERNS = re.compile(  # fallback for non-JSON tool output
    r"mandatory input parameters|required positional argument|unexpected keyword argument|"
    r"is not a valid tool|unknown tool|Failed to parse tool", re.I)
SCRATCH_NAME = re.compile(r"^(repro|reproduce|debug|scratch|tmp|temp|check_|verify)", re.I)
COMPACTION_TOKENS = 14336  # EventsCompactionConfig.token_threshold (README 7.2)


# ------------------------------------------------------------------ message helpers

def text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "".join(text(p.get("text") if isinstance(p, dict) else p) for p in value)
    if isinstance(value, dict):
        return text(value.get("text") or value.get("content"))
    return str(value)


def args_json(arguments) -> str:
    if isinstance(arguments, str):
        try:
            return json.dumps(json.loads(arguments), ensure_ascii=False)
        except json.JSONDecodeError:
            return arguments
    return json.dumps(arguments or {}, ensure_ascii=False)


def reasoning_of(msg: dict) -> str:
    return text(msg.get("reasoning_content") or msg.get("reasoning"))


def normalise_assistant(msg: dict) -> dict:
    """OpenAI-style assistant message with reasoning_content and JSON-string arguments."""
    out = {"role": "assistant", "content": text(msg.get("content"))}
    if reasoning_of(msg):
        out["reasoning_content"] = reasoning_of(msg)
    calls = []
    for i, call in enumerate(msg.get("tool_calls") or []):
        fn = call.get("function") if isinstance(call.get("function"), dict) else {}
        calls.append({
            "id": call.get("id") or call.get("tool_call_id") or f"call_{i}",
            "type": "function",
            "function": {
                "name": fn.get("name") or call.get("function_name") or call.get("name"),
                "arguments": args_json(fn.get("arguments", call.get("arguments", {}))),
            },
        })
    if calls:
        out["tool_calls"] = calls
    return out


def normalise_message(msg: dict) -> dict:
    role = ROLE_MAP.get(str(msg.get("role", "")).lower(), msg.get("role"))
    if role == "assistant":
        return normalise_assistant(msg)
    out = {"role": role, "content": text(msg.get("content"))}
    if role == "tool":
        out["tool_call_id"] = msg.get("tool_call_id")
        if msg.get("name"):
            out["name"] = msg["name"]
    return out


def call_key(msg: dict):
    """What must match for two assistant messages to count as the same reply."""
    return (
        (msg.get("content") or "").strip(),
        reasoning_of(msg).strip(),
        tuple((c["function"]["name"], c["function"]["arguments"]) for c in msg.get("tool_calls") or []),
    )


def same_message(a: dict, b: dict) -> bool:
    if a.get("role") != b.get("role"):
        return False
    if a["role"] == "assistant":
        return call_key(a) == call_key(b)
    return (a.get("content") or "").strip() == (b.get("content") or "").strip() and \
        a.get("tool_call_id") == b.get("tool_call_id")


def is_mistake_result(content: str) -> bool:
    try:
        payload = json.loads(content)
    except (json.JSONDecodeError, TypeError):
        return bool(GARBLED_PATTERNS.search((content or "")[:500]))
    if not isinstance(payload, dict) or payload.get("status") != "error":
        return False
    return payload.get("error_type") not in NORMAL_ERROR_TYPES


def is_error_result(content: str) -> bool:
    try:
        payload = json.loads(content)
        return isinstance(payload, dict) and payload.get("status") == "error"
    except (json.JSONDecodeError, TypeError):
        return bool(GARBLED_PATTERNS.search((content or "")[:500]))


# ------------------------------------------------------------------ loading

def atif_to_messages(trace) -> list[dict]:
    """ATIF-style steps (or {"messages": [...]}) -> flat OpenAI chat messages."""
    if isinstance(trace, dict) and isinstance(trace.get("messages"), list):
        return [normalise_message(m) for m in trace["messages"]]
    steps = trace.get("steps") if isinstance(trace, dict) else trace
    if not isinstance(steps, list):
        raise ValueError("trace has no 'steps' or 'messages' list")
    messages: list[dict] = []
    counter = 0
    for step in steps:
        role = ROLE_MAP.get(str(step.get("source") or step.get("role") or "").lower())
        if role is None:
            continue
        content = text(step.get("message", step.get("content")))
        if role in ("system", "user"):
            messages.append({"role": role, "content": content})
            continue
        if role == "tool":
            messages.append({"role": "tool", "tool_call_id": step.get("tool_call_id") or step.get("source_call_id"),
                             "content": content})
            continue
        calls = []
        for call in step.get("tool_calls") or []:
            counter += 1
            calls.append({**call, "id": call.get("tool_call_id") or call.get("id") or f"call_{counter}"})
        msg = normalise_assistant({
            "content": content,
            "reasoning_content": step.get("reasoning_content") or step.get("thought") or step.get("thinking"),
            "tool_calls": calls,
        })
        prev = messages[-1] if messages else None
        if prev and prev["role"] == "assistant" and not prev.get("tool_calls"):
            # ADK may log a thought-only event before the event holding the call: merge.
            prev["content"] = (prev.get("content") or "") + msg.get("content", "")
            if msg.get("reasoning_content"):
                prev["reasoning_content"] = "\n".join(
                    x for x in (prev.get("reasoning_content"), msg["reasoning_content"]) if x)
            if msg.get("tool_calls"):
                prev["tool_calls"] = msg["tool_calls"]
            msg = prev
        else:
            messages.append(msg)
        observation = step.get("observation") or {}
        results = observation.get("results") if isinstance(observation, dict) else observation
        ids = [c["id"] for c in msg.get("tool_calls") or []]
        for i, res in enumerate(results or []):
            cid = res.get("source_call_id") or res.get("tool_call_id") or (ids[i] if i < len(ids) else None)
            messages.append({"role": "tool", "tool_call_id": cid, "content": text(res.get("content"))})
    return messages


def calls_from_messages(messages: list[dict]) -> list[dict]:
    """Rebuild per-call inputs from a flat trajectory. A user message after the task prompt
    is a harness nudge: it starts a new segment and earlier thoughts are not re-sent."""
    calls, history, events = [], [], []
    for msg in messages:
        if msg["role"] == "assistant":
            calls.append({"input": copy.deepcopy(history), "target": copy.deepcopy(msg), "events": events})
            events = []
        elif msg["role"] == "user" and any(m["role"] == "user" for m in history):
            events = events + ["nudge"]
            for m in history:
                if m["role"] == "assistant":
                    m.pop("reasoning_content", None)
        history.append(copy.deepcopy(msg))
    return calls


def calls_from_kit_row(row: dict, stats: Counter) -> list[dict]:
    calls, pending = [], []
    for step in row.get("sft_examples") or []:
        msgs = [normalise_message(m) for m in step["request"]["messages"]]
        if len(msgs) == 1 and msgs[0]["role"] == "user" and msgs[0]["content"].startswith(SUMMARY_PROMPT):
            pending.append("compaction")
            stats["kit_summariser_calls_skipped"] += 1
            continue
        calls.append({"input": msgs, "target": normalise_assistant(step.get("response_message") or {}),
                      "events": pending})
        pending = []
    return calls


def load_sources(args, stats) -> list[dict]:
    """Each trajectory: {instance_id, repo, resolved, source, tools, calls, flat}."""
    items = []
    for d in args.results_dir:
        resolved = {}
        results_file = d / "task_results.jsonl"
        if results_file.exists():
            for line in results_file.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    resolved[row.get("instance_id") or row.get("task_id") or row.get("id")] = row.get("resolved")
        for trace_path in sorted((d / "traces").glob("trace_*.json")):
            instance_id = trace_path.stem[len("trace_"):]
            trace = json.loads(trace_path.read_text(encoding="utf-8"))
            extra = (trace.get("extra") or {}) if isinstance(trace, dict) else {}
            items.append({"instance_id": instance_id, "task": instance_id, "repo": None,
                          "source": f"{d.name}/{trace_path.name}",
                          "resolved": resolved.get(instance_id, extra.get("resolved")), "tools": None,
                          "raw": trace, "kind": "atif"})
    for f in args.messages_jsonl:
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                row = json.loads(line)
                items.append({"instance_id": row["instance_id"], "task": row["instance_id"], "repo": row.get("repo"),
                              "source": row.get("source") or f"{f.name}:{n}", "resolved": row.get("resolved"),
                              "tools": row.get("tools"), "raw": {"messages": row["messages"]}, "kind": "messages"})
    for f in args.kit_jsonl:
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                row = json.loads(line)
                first = (row.get("sft_examples") or [{}])[0].get("request") or {}
                items.append({"instance_id": f"{row.get('task_id')}.{str(row.get('id', n))[:8]}",
                              "task": str(row.get("task_id")),
                              "repo": row.get("repository"), "source": f"kit:{f.name}:{n}",
                              "resolved": row.get("resolved"), "tools": first.get("tools"), "raw": row,
                              "kind": "kit"})
    return items


# ------------------------------------------------------------------ cleaning

def tool_results_map(calls: list[dict], flat: list[dict] | None) -> dict:
    results = {}
    pools = [c["input"] for c in calls] + ([flat] if flat else [])
    for pool in pools:
        for m in pool:
            if m["role"] == "tool" and m.get("tool_call_id"):
                results.setdefault(m["tool_call_id"], m.get("content") or "")
    return results


def cut_repeated_failures(calls: list[dict], results: dict, stats: Counter) -> list[dict]:
    """Drop a call identical to the previous one when the previous one failed, from the call
    list and from every later input (the first failure and its error stay)."""
    keep, cut_ids, prev = [], set(), None
    for call in calls:
        tc = call["target"].get("tool_calls") or []
        sig = tuple((c["function"]["name"], c["function"]["arguments"]) for c in tc)
        failed_prev = prev is not None and prev[0] == sig and sig and \
            all(is_error_result(results.get(i, "")) for i in prev[1]) and not call["events"]
        if failed_prev:
            cut_ids.update(c["id"] for c in tc)
            stats["repeated_failed_calls_cut"] += 1
            continue
        keep.append(call)
        prev = (sig, [c["id"] for c in tc])
    if cut_ids:
        for call in keep:
            call["input"] = [
                m for m in call["input"]
                if not (m["role"] == "tool" and m.get("tool_call_id") in cut_ids)
                and not (m["role"] == "assistant" and m.get("tool_calls")
                         and {c["id"] for c in m["tool_calls"]} <= cut_ids)
            ]
    return keep


def exclusion_reason(target: dict, results: dict, schemas: dict) -> str | None:
    for call in target.get("tool_calls") or []:
        name = call["function"]["name"]
        if name not in schemas:
            return "schema_violation"
        try:
            args = json.loads(call["function"]["arguments"] or "{}")
        except json.JSONDecodeError:
            return "schema_violation"
        params = schemas[name]["function"]["parameters"]
        if [p for p in params.get("required", []) if p not in args] or \
                [k for k in args if k not in params.get("properties", {})]:
            return "schema_violation"
        if any(isinstance(v, str) and v.rstrip().endswith("`") for v in args.values()):
            return "backtick_argument"
        if name == "write_file":
            path = str(args.get("filepath", "")).lstrip("/")
            path = path[len("workspace/"):] if path.startswith("workspace/") else path
            if is_protected_path(path):
                return "protected_file_write"  # a test-named scratch file or a runner config
            if SCRATCH_NAME.match(path.rsplit("/", 1)[-1]):
                return "scratch_write_in_workspace"
        if is_mistake_result(results.get(call["id"], "")):
            return "tool_error"
    return None


# ------------------------------------------------------------------ segments -> records

def build_segments(calls: list[dict]) -> list[list[int]]:
    segments, current = [], []
    for k, call in enumerate(calls):
        if current:
            prev = calls[current[-1]]
            n = len(prev["input"])
            extends = (not call["events"] and len(call["input"]) > n
                       and all(same_message(a, b) for a, b in zip(call["input"][:n], prev["input"]))
                       and same_message(call["input"][n], prev["target"]))
            if not extends:
                segments.append(current)
                current = []
        current.append(k)
    if current:
        segments.append(current)
    return segments


def segment_record(calls: list[dict], seg: list[int], excluded: dict) -> tuple[list[dict], int]:
    last = calls[seg[-1]]
    messages = copy.deepcopy(last["input"]) + [copy.deepcopy(last["target"])]
    for m in messages:
        if m["role"] == "assistant":
            m["weight"] = 0
    trained = 0
    for k in seg:
        pos = len(calls[k]["input"])
        messages[pos] = copy.deepcopy(calls[k]["target"])  # the reply as generated
        messages[pos]["weight"] = 0 if excluded.get(k) else 1
        trained += messages[pos]["weight"]
    trained_at = [i for i, m in enumerate(messages) if m["role"] == "assistant" and m["weight"]]
    if trained_at:
        messages = messages[: trained_at[-1] + 1]  # nothing after the last trained reply is needed
    return messages, trained


def est_tokens(messages: list[dict], tools: list, cpt: float) -> int:
    chars = sum(len(m.get("content") or "") + len(m.get("reasoning_content") or "")
                + sum(len(c["function"]["arguments"]) for c in m.get("tool_calls") or []) for m in messages)
    return int((chars + len(json.dumps(tools))) / cpt)


def convert(item, *, tasks, system_prompt, tools, budget, args, stats):
    """-> (list of segment records, "ok") or (None, rejection reason)."""
    if args.require_resolved and item["resolved"] is not True:
        return None, "not_resolved" if item["resolved"] is False else "resolved_unknown"
    try:
        if item["kind"] == "kit":
            calls, flat = calls_from_kit_row(item["raw"], stats), None
        else:
            flat = atif_to_messages(item["raw"])
            calls = calls_from_messages(flat)
    except (ValueError, AttributeError, TypeError, KeyError) as exc:
        return None, f"parse_error:{type(exc).__name__}"
    if not calls:
        return None, "no_calls"
    task = tasks.get(item["instance_id"], {})
    meta = {"system_prompt_replaced": 0, "user_prompt_reconstructed": False}

    # Prompts: train on the system message the model gets at inference (v3 + ADK suffix).
    for call in calls:
        msgs = call["input"]
        if args.system_prompt == "v3":
            if msgs and msgs[0]["role"] == "system":
                if msgs[0]["content"] != system_prompt:
                    meta["system_prompt_replaced"] += 1
                msgs[0] = {"role": "system", "content": system_prompt}
            else:
                msgs.insert(0, {"role": "system", "content": system_prompt})
        elif not (msgs and msgs[0]["role"] == "system"):
            return None, "no_system_prompt_in_trace"
        if len(msgs) < 2 or msgs[1]["role"] != "user":
            if not task:
                return None, "no_user_prompt_and_unknown_task"
            msgs.insert(1, {"role": "user", "content": reconstruct_user_prompt(task, budget)})
            meta["user_prompt_reconstructed"] = True
    user_prompt = calls[0]["input"][1]["content"]
    meta["user_prompt_has_turns_line"] = "Max loop iterations" in user_prompt

    results = tool_results_map(calls, flat)
    calls = cut_repeated_failures(calls, results, stats)
    schemas = {t["function"]["name"]: t for t in tools}

    n_budgeted, submitted, max_reasoning = 0, False, 0
    excluded = {}
    for k, call in enumerate(calls):
        tgt = call["target"]
        max_reasoning = max(max_reasoning, len(tgt.get("reasoning_content") or ""))
        for c in tgt.get("tool_calls") or []:
            name = c["function"]["name"]
            n_budgeted += name not in FREE_TOOLS
            submitted |= name == "submit_patch"
            try:
                path = str(json.loads(c["function"]["arguments"] or "{}").get("filepath", ""))
            except json.JSONDecodeError:
                path = ""
            if name == "edit_file" and is_protected_path(path):
                return None, "edits_test_or_config_file"  # changed an existing test/config file
        reason = exclusion_reason(tgt, results, schemas)
        if not reason and not tgt.get("tool_calls") and k < len(calls) - 1:
            reason = "no_tool_call_before_end"  # a text-only reply that only earned a nudge
        if reason:
            excluded[k] = reason
            stats[f"excluded_{reason}"] += 1
    if args.require_submit and not submitted:
        return None, "no_submit_patch"
    if n_budgeted > args.max_tool_calls:
        return None, "over_tool_call_budget"
    if max_reasoning > args.thinking_budget * args.chars_per_token:
        return None, "thinking_over_budget"

    records = []
    for s, seg in enumerate(build_segments(calls)):
        messages, trained = segment_record(calls, seg, excluded)
        tokens = est_tokens(messages, tools, args.chars_per_token)
        if tokens > args.max_est_tokens:
            return None, "too_long"
        records.append({
            "segment": s, "messages": messages,
            "meta": {"calls": len(seg), "trained_replies": trained, "est_tokens": tokens,
                     "events_before": calls[seg[0]]["events"],
                     "history_unverified": item["kind"] != "kit",
                     "past_compaction_threshold": item["kind"] != "kit" and tokens > COMPACTION_TOKENS},
        })
    if not any(r["meta"]["trained_replies"] for r in records):
        return None, "no_trainable_replies"
    seq = [c["function"]["name"] + c["function"]["arguments"]
           for call in calls for c in call["target"].get("tool_calls") or []]
    meta.update({
        "resolved": item["resolved"], "n_calls": len(calls), "n_budgeted_tool_calls": n_budgeted,
        "n_excluded_replies": len(excluded), "max_reasoning_chars": max_reasoning,
        "est_tokens": sum(r["meta"]["est_tokens"] for r in records),
        "call_signature": hashlib.sha1("\n".join(seq).encode()).hexdigest()[:16],
    })
    repo = item["repo"] or task.get("repo", "unknown")
    for r in records:
        r.update({"id": f"{item['instance_id']}#{item['source']}#s{r['segment']}",
                  "instance_id": item["instance_id"], "task": item["task"], "repo": repo, "source": item["source"],
                  "tools": tools, "meta": {**meta, **r["meta"]}})
    return records, "ok"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kit-jsonl", action="append", default=[], type=Path)
    ap.add_argument("--results-dir", action="append", default=[], type=Path)
    ap.add_argument("--messages-jsonl", action="append", default=[], type=Path)
    ap.add_argument("--tasks", type=Path, default=TASKS_PATH)
    ap.add_argument("--out", type=Path, required=True, help="output prefix, e.g. data/sft_v1")
    ap.add_argument("--tools-json", type=Path,
                    help="the real tools array (default: from the first kit row, else approximate schemas)")
    ap.add_argument("--system-prompt", choices=["v3", "trace"], default="v3",
                    help="v3: replace with the served v3 prompt; trace: keep the prompt the data was made with")
    ap.add_argument("--per-task", type=int, default=2, help="keep the N shortest successful trajectories per task")
    ap.add_argument("--max-tool-calls", type=int, help="default: max_tool_calls from v3 eval_config")
    ap.add_argument("--thinking-budget", type=int, help="default: thinking_budget from v3 sampling")
    ap.add_argument("--max-est-tokens", type=int, default=30000, help="per segment")
    ap.add_argument("--chars-per-token", type=float, default=3.2)
    ap.add_argument("--holdout-repos", nargs="*", default=[])
    ap.add_argument("--allow-unresolved", dest="require_resolved", action="store_false")
    ap.add_argument("--allow-no-submit", dest="require_submit", action="store_false")
    args = ap.parse_args(argv)

    v3 = load_v3()
    budget = parse_flat_yaml_numbers(v3["FILES"]["eval_config.yaml"])
    sampling = parse_flat_yaml_numbers(v3["FILES"]["configs/sampling.yaml"])
    args.max_tool_calls = args.max_tool_calls or budget["max_tool_calls"]
    args.thinking_budget = args.thinking_budget or sampling["thinking_budget"]
    stats: Counter = Counter()
    items = load_sources(args, stats)
    if not items:
        ap.error("no trajectories found")

    if args.tools_json:
        tools, tools_source = json.loads(args.tools_json.read_text(encoding="utf-8")), str(args.tools_json)
    elif any(i["kind"] == "kit" and i["tools"] for i in items):
        tools = next(i["tools"] for i in items if i["kind"] == "kit" and i["tools"])
        tools_source = "kit request (as served)"
    else:
        tools = [TOOL_SCHEMAS[n] for n in declared_tools(v3["FILES"]["agent.yaml"])]
        tools_source = "approximate (sft_common.TOOL_SCHEMAS)"
    tools_sha = hashlib.sha256(json.dumps(tools, sort_keys=True).encode()).hexdigest()[:16]
    declared = set(declared_tools(v3["FILES"]["agent.yaml"]))
    if {t["function"]["name"] for t in tools} != declared:
        print(f"WARNING: tool set {sorted(t['function']['name'] for t in tools)} != v3 agent.yaml {sorted(declared)}")

    tasks = load_tasks(args.tasks)
    system_prompt = served_system_prompt(v3)
    reasons = Counter()
    by_task = defaultdict(list)
    for item in items:
        records, reason = convert(item, tasks=tasks, system_prompt=system_prompt, tools=tools,
                                  budget=budget, args=args, stats=stats)
        reasons[reason] += 1
        if records:
            by_task[item["task"]].append(records)

    train, holdout = [], []
    for task_key, trajs in sorted(by_task.items()):
        trajs.sort(key=lambda rs: (rs[0]["meta"]["n_budgeted_tool_calls"], rs[0]["meta"]["est_tokens"]))
        seen, kept = set(), []
        for rs in trajs:
            sig = rs[0]["meta"]["call_signature"]
            if sig in seen:
                reasons["duplicate"] += 1
                continue
            seen.add(sig)
            kept.append(rs)
        reasons["over_per_task_limit"] += max(0, len(kept) - args.per_task)
        for rs in kept[: args.per_task]:
            (holdout if rs[0]["repo"] in args.holdout_repos else train).extend(rs)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    outputs = {Path(f"{args.out}.jsonl"): train}
    if args.holdout_repos:
        outputs[Path(f"{args.out}.holdout.jsonl")] = holdout
    for path, rows in outputs.items():
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    Path(f"{args.out}.tools.json").write_text(json.dumps(tools, indent=2), encoding="utf-8")

    def summary(rows):
        trajectories = {(r["instance_id"], r["source"]) for r in rows}
        return {
            "segments": len(rows), "trajectories": len(trajectories),
            "tasks": len({r["task"] for r in rows}),
            "repos": dict(Counter(r["repo"] for r in rows)),
            "trained_replies": sum(r["meta"]["trained_replies"] for r in rows),
            "est_tokens_total": sum(r["meta"]["est_tokens"] for r in rows),
            "segments_after_nudge_or_compaction": sum(1 for r in rows if r["meta"]["events_before"]),
            "segments_history_unverified": sum(r["meta"]["history_unverified"] for r in rows),
            "segments_past_compaction_threshold": sum(r["meta"]["past_compaction_threshold"] for r in rows),
            "user_prompt_reconstructed": len({r["source"] for r in rows if r["meta"]["user_prompt_reconstructed"]}),
            "user_prompt_without_turns_line": len({r["source"] for r in rows if not r["meta"]["user_prompt_has_turns_line"]}),
        }

    report = {
        "inputs": len(items),
        "outcomes": dict(reasons),
        "cleaning": {k: v for k, v in stats.items()},
        "filters": {"max_tool_calls": args.max_tool_calls, "thinking_budget": args.thinking_budget,
                    "max_est_tokens": args.max_est_tokens, "per_task": args.per_task,
                    "require_resolved": args.require_resolved, "require_submit": args.require_submit,
                    "system_prompt": args.system_prompt},
        "tools": [t["function"]["name"] for t in tools], "tools_source": tools_source, "tools_sha256_16": tools_sha,
        "train": summary(train), "holdout": summary(holdout) if args.holdout_repos else None,
    }
    Path(f"{args.out}.stats.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    for path in outputs:
        print("wrote", path)
    if tools_source.startswith("approximate"):
        print("NOTE: tool schemas are approximate; pass --tools-json, or include kit data, for the real ones.")
    if report["train"]["segments_past_compaction_threshold"]:
        print("NOTE: some ATIF-derived segments pass the compaction threshold; the served history may differ. "
              "Prefer per-call request logs.")
    return 0 if train or holdout else 1


if __name__ == "__main__":
    sys.exit(main())
