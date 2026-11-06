"""Write SYNTHETIC ATIF-style traces for testing trajectories_to_sft.py.

These traces are hand-built from gold patches in tasks.jsonl. They exercise the
converter's parsing and filters; they are NOT training data (the tool outputs are
invented, nothing was run in a sandbox). Output layout mimics `swegemma eval
--results-dir`: <out>/run_a|run_b/{task_results.jsonl, traces/trace_<id>.json}.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sft_common import load_tasks, load_v3, parse_flat_yaml_numbers, reconstruct_user_prompt  # noqa: E402

OUT = Path(__file__).resolve().parent / "sample_data"


def first_hunk(patch: str):
    """(path, old_text, new_text, start_line) from the first hunk of a unified diff."""
    path, lines, start, in_hunk = None, [], 1, False
    for line in patch.splitlines():
        if line.startswith("+++ b/"):
            path = line[6:]
        elif line.startswith("@@"):
            if in_hunk:
                break
            in_hunk = True
            start = int(line.split()[1].split(",")[0].lstrip("-") or 1)
        elif in_hunk and line[:1] in (" ", "-", "+"):
            lines.append(line)
    old = "\n".join(l[1:] for l in lines if l[:1] in (" ", "-"))
    new = "\n".join(l[1:] for l in lines if l[:1] in (" ", "+"))
    return path, old, new, start


def pick_tasks(tasks, n=3):
    """Small single-file fixes whose first hunk replaces at least one line."""
    picks = []
    for t in sorted(tasks.values(), key=lambda t: len(t["patch"])):
        if t["patch"].count("+++ b/") != 1:
            continue
        path, old, new, _ = first_hunk(t["patch"])
        if path and old.strip() and old != new and "/test" not in path and len(old) < 1500:
            picks.append(t)
        if len(picks) == n:
            return picks
    raise SystemExit("not enough small tasks")


def ok(**fields):
    return json.dumps({"status": "ok", **fields})


class Trace:
    def __init__(self, system_prompt, user_prompt):
        self.steps = [
            {"step_id": 1, "source": "system", "message": system_prompt},
            {"step_id": 2, "source": "user", "message": user_prompt},
        ]
        self.n = 0

    def call(self, name, arguments, result, thought="", text=""):
        self.n += 1
        cid = f"c{self.n}"
        self.steps.append({
            "step_id": len(self.steps) + 1,
            "source": "agent",
            "reasoning_content": thought,
            "message": text,
            "tool_calls": [{"tool_call_id": cid, "function_name": name, "arguments": arguments}],
            "observation": {"results": [{"source_call_id": cid, "content": result}]},
        })

    def thought_only(self, thought):
        self.steps.append({"step_id": len(self.steps) + 1, "source": "agent",
                           "reasoning_content": thought, "message": ""})

    def final(self, text):
        self.steps.append({"step_id": len(self.steps) + 1, "source": "agent", "message": text})

    def dump(self, session_id):
        return {
            "schema_version": "ATIF-v1.7",
            "session_id": session_id,
            "agent": {"name": "swe_agent", "model_name": "openai/gemma-4-31b-it-qat-w4a16-ct"},
            "steps": self.steps,
            "extra": {"synthetic": True},
        }


def solve(trace, task, *, garble=False, extra_reads=0, edit_test=False, submit=True,
          repeat_garble=False, nudge=False):
    path, old, new, start = first_hunk(task["patch"])
    symbol = next((w for w in old.split() if w.isidentifier() and len(w) > 4), path.rsplit("/", 1)[-1])
    trace.call("run_command", {"command": f'git grep -n "{symbol}" -- "*.py" | head -20'},
               ok(stdout=f"{path}:{start}:    {symbol}", stderr="", exit_code=0),
               thought=f"The issue points at {symbol}; locate it.")
    for i in range(extra_reads):
        trace.call("run_command", {"command": f"ls -la {path.rsplit('/', 1)[0]} # look {i}"},
                   ok(stdout="...", stderr="", exit_code=0))
    trace.call("read_file", {"filepath": path, "start_line": start, "end_line": start + old.count("\n") + 5},
               ok(filepath=path, content=old, start_line=start, end_line=start + old.count("\n"),
                  total_lines=400, is_truncated=False))
    if nudge:  # text-only reply -> the harness sends a continuation nudge
        trace.final("I have found the code; next I will edit it.")
        trace.steps.append({"step_id": len(trace.steps) + 1, "source": "user",
                            "message": "Please continue your work using the available tools, or call "
                                       "submit_patch when you have completed and verified your changes."})
    target = "tests/test_synthetic.py" if edit_test else path
    if garble:
        for _ in range(3 if repeat_garble else 1):  # the same malformed call, resent unchanged
            trace.call("edit_file", {"filepath": target},
                       json.dumps({"status": "error", "error_type": "ValueError",
                                   "error_message": "mandatory input parameters are not present: old_string, new_string",
                                   "details": {}}),
                       thought="Apply the fix.")
        script = ("python3 - <<'EOF'\nfrom pathlib import Path\np = Path(%r)\ns = p.read_text()\n"
                  "old = %r\nassert s.count(old) == 1\np.write_text(s.replace(old, %r))\nEOF") % (target, old, new)
        trace.call("run_command", {"command": script}, ok(stdout="", stderr="", exit_code=0),
                   thought="The edit call was garbled; redo it with a python3 heredoc.")
    else:
        trace.thought_only("The fix is a small replacement in this hunk.")
        trace.call("edit_file", {"filepath": target, "old_string": old, "new_string": new},
                   ok(filepath=target, occurrences=1, strategy="exact", diff="(diff)", is_truncated=False))
    trace.call("run_command", {"command": f"python3 -m pytest -q -x {path.split('/')[0]} -k {symbol} 2>&1 | tail -5"},
               json.dumps({"status": "error", "error_type": "CommandError", "error_message": "exit 5",
                           "details": {"stdout": "no tests ran", "stderr": "", "exit_code": 5}}),
               thought="Quick targeted check.")
    if submit:
        trace.call("submit_patch", {}, ok(patch_size=len(task["patch"]), files_changed=1))
        trace.final("Fixed the issue and submitted the patch.")
    else:
        trace.final("Done.")


def main():
    v3 = load_v3()
    budget = parse_flat_yaml_numbers(v3["FILES"]["eval_config.yaml"])
    tasks = load_tasks()
    a, b, c = pick_tasks(tasks)
    plan = {
        # run, task, outcome, solve() options, why it is here
        "run_a": [
            (a, True, {}, "clean short success -> kept"),
            (b, True, {"garble": True}, "garbled edit then recovery -> kept, garbled turn weight 0"),
            (c, True, {"extra_reads": 26}, "29 budgeted calls -> rejected over_tool_call_budget"),
        ],
        "run_b": [
            (a, True, {"extra_reads": 2}, "longer success for task a -> kept as 2nd sample"),
            (b, False, {}, "unresolved -> rejected"),
            (c, True, {"submit": False}, "no submit_patch -> rejected"),
        ],
        "run_c": [
            (a, True, {"extra_reads": 4}, "3rd success for task a -> dropped by --per-task 2"),
            (b, True, {"edit_test": True}, "edits a test file -> rejected"),
            (c, True, {"garble": True, "repeat_garble": True, "nudge": True},
             "nudge -> 2 segments (no old thoughts after it); 2 repeated garbled calls cut"),
        ],
    }
    for run, entries in plan.items():
        run_dir = OUT / run
        (run_dir / "traces").mkdir(parents=True, exist_ok=True)
        rows = []
        for task, resolved, opts, why in entries:
            trace = Trace(v3["SYSTEM_PROMPT"], reconstruct_user_prompt(task, budget))
            solve(trace, task, **opts)
            data = trace.dump(f"{run}-{task['instance_id']}")
            data["extra"]["expected"] = why
            (run_dir / "traces" / f"trace_{task['instance_id']}.json").write_text(
                json.dumps(data, indent=1), encoding="utf-8")
            rows.append(json.dumps({"instance_id": task["instance_id"], "resolved": resolved}))
            print(f"{run}/{task['instance_id']}: {why}")
        (run_dir / "task_results.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")
    write_kit_sample(v3, budget, a)
    print("wrote", OUT)


def write_kit_sample(v3, budget, task):
    """One row in the public LoRA kit's call-level layout (request as served + reply),
    with an ADK compaction (summariser call, then a shortened history) and a string
    argument ending in a backtick. The system prompt is a stand-in for the kit's own."""
    system = {"role": "system", "content": "Kit system prompt (stand-in).\n\n\n"
                                           'You are an agent. Your internal name is "swe_agent".'}
    user = {"role": "user", "content": reconstruct_user_prompt(task, budget)}
    path, old, new, start = first_hunk(task["patch"])

    def reply(n, name, args, thought):
        return {"role": "assistant", "content": "", "reasoning": thought,
                "tool_calls": [{"id": f"k{n}", "type": "function",
                                "function": {"name": name, "arguments": json.dumps(args)}}]}

    def resent(msg):  # how the harness re-sends a reply in later histories
        out = {k: v for k, v in msg.items() if k != "reasoning"}
        out["reasoning_content"] = msg["reasoning"]
        return out

    def result(n, payload):
        return {"role": "tool", "tool_call_id": f"k{n}", "content": payload}

    steps, history = [], [system, user]
    script = [
        ("run_command", {"command": f"grep -rn 'def ' {path} | head -5"}, "Find the function.",
         ok(stdout=f"{path}:{start}: ...", stderr="", exit_code=0)),
        ("read_file", {"filepath": path, "start_line": start, "end_line": start + 20}, "Read it.",
         ok(filepath=path, content=old, start_line=start, end_line=start + 20, total_lines=300, is_truncated=False)),
        ("edit_file", {"filepath": path, "old_string": old, "new_string": new + "  # see `x`"},
         "Edit; this new_string ends in a backtick.", ok(filepath=path, occurrences=1, strategy="exact",
                                                          diff="(diff)", is_truncated=False)),
        "COMPACTION",
        ("run_command", {"command": f"python3 -c 'import {path.split('/')[0]}'"}, "Smoke test.",
         ok(stdout="", stderr="", exit_code=0)),
        ("submit_patch", {}, "Submit.", ok(patch_size=200, files_changed=1)),
    ]
    n = 0
    for entry in script:
        if entry == "COMPACTION":
            steps.append({"request": {"messages": [{"role": "user", "content":
                          "The following is a conversation history ... summarise it."}], "tools": []},
                          "response_message": {"role": "assistant", "content": "Summary: edited the file."}})
            history = [system, {"role": "user", "content": "Summary: located and edited the file."}] + history[-2:]
            continue
        n += 1
        name, args, thought, payload = entry
        msg = reply(n, name, args, thought)
        steps.append({"request": {"messages": json.loads(json.dumps(history)), "tools": KIT_TOOLS},
                      "response_message": msg, "turn": n})
        history = history + [resent(msg), result(n, payload)]
    row = {"id": "0123456789abcdef", "task_id": "synthetic__kit-1", "repository": "example/kit-repo",
           "resolved": True, "seed": 0, "sft_examples": steps}
    out = OUT / "run_kit"
    out.mkdir(parents=True, exist_ok=True)
    (out / "kit_sample.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    print("run_kit/kit_sample.jsonl: compaction -> 2 segments; backtick-ended new_string -> weight 0")


from sft_common import TOOL_SCHEMAS, declared_tools  # noqa: E402

KIT_TOOLS = [TOOL_SCHEMAS[n] for n in declared_tools(load_v3()["FILES"]["agent.yaml"])]


if __name__ == "__main__":
    main()
