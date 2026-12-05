"""Shared helpers for the LoRA pipeline (stdlib only, Python 3.10+).

- load_v3(): reads the preserved attempt 3 archive or a supplied Python bundle.
- TOOL_SCHEMAS: OpenAI-style function schemas for the 9 harness tools, written
  from the signatures in HARNESS_README.md section 6. They are an
  approximation: ADK builds the real ones from the tool docstrings. Capture the
  real `tools` array once (see LORA_PLAN.md, step 0) and pass it with
  --tools-json so training sees exactly what inference sees.
- reconstruct_user_prompt(): fallback for traces that lack the first user
  message. It follows README section 5.2, but the "Standard Instructions" and
  "Workspace Layout" text is not public, so records built with it are flagged.
"""

from __future__ import annotations

import ast
import json
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
V3_PATH = PROJECT_ROOT / "submissions" / "submission_3" / "submission.zip"
COMPETITION_DIR = PROJECT_ROOT / "gemma-4-developer-agent"
TASKS_PATH = COMPETITION_DIR / "tasks.jsonl"
SAMPLE_ADAPTER = COMPETITION_DIR / "sample_submission" / "adapters" / "main_lora"
BASE_MODEL = "gemma-4-31b-it-qat-w4a16-ct"

# submit_patch and get_status do not count toward max_tool_calls (README 6.1).
FREE_TOOLS = {"submit_patch", "get_status"}

# ADK appends this to every LlmAgent instruction; the served system message is
# instruction + suffix (seen in the public LoRA kit's requests, fatu/gemma4-dev-agent).
ADK_SUFFIX_TEMPLATE = '\n\n\nYou are an agent. Your internal name is "{name}".'
# First words of ADK's compaction (summariser) request: not an agent call.
SUMMARY_PROMPT = "The following is a conversation history"


def agent_name(agent_yaml: str) -> str:
    match = re.search(r"^name:\s*(\S+)\s*$", agent_yaml, re.M)
    return match.group(1) if match else "swe_agent"


def served_system_prompt(v3: dict) -> str:
    """The system message the model actually receives for the v3 bundle."""
    return v3["SYSTEM_PROMPT"] + ADK_SUFFIX_TEMPLATE.format(name=agent_name(v3["FILES"]["agent.yaml"]))


def load_v3(path: Path = V3_PATH) -> dict:
    """Load the prompt and text assets from the archive or a legacy Python bundle."""
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            files = {name: archive.read(name).decode("utf-8") for name in archive.namelist()}
        return {"SYSTEM_PROMPT": files["prompts/system.md"], "FILES": files}

    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    wanted = {"SYSTEM_PROMPT", "FILES"}
    body = [
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id in wanted for t in node.targets)
    ]
    namespace: dict = {}
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), "exec"), namespace)
    missing = wanted - namespace.keys()
    if missing:
        raise RuntimeError(f"{path} does not define {sorted(missing)}")
    return {"SYSTEM_PROMPT": namespace["SYSTEM_PROMPT"], "FILES": dict(namespace["FILES"])}


def parse_flat_yaml_numbers(text: str) -> dict:
    """Read `key: number` pairs from a small YAML file without PyYAML."""
    out = {}
    for match in re.finditer(r"^\s*([A-Za-z_]+):\s*([0-9.]+)\s*$", text, re.M):
        value = match.group(2)
        out[match.group(1)] = float(value) if "." in value else int(value)
    return out


def declared_tools(agent_yaml: str) -> list[str]:
    """Tool names listed under `tools:` in a flat agent.yaml."""
    tools, inside = [], False
    for line in agent_yaml.splitlines():
        if re.match(r"^tools:\s*$", line):
            inside = True
            continue
        if inside:
            item = re.match(r"^\s+-\s+([A-Za-z_]+)\s*$", line)
            if item:
                tools.append(item.group(1))
            elif line and not line.startswith(" "):
                inside = False
    return tools


def load_tasks(path: Path = TASKS_PATH) -> dict:
    tasks = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                row = json.loads(line)
                tasks[row["instance_id"]] = row
    return tasks


def _fn(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required},
        },
    }


TOOL_SCHEMAS = {
    "run_command": _fn(
        "run_command",
        "Executes a shell command in /bin/bash -c inside /workspace.",
        {"command": {"type": "string"}},
        ["command"],
    ),
    "submit_patch": _fn(
        "submit_patch",
        "Stages untracked file intents (git add -N .) and captures git diff HEAD from /workspace.",
        {},
        [],
    ),
    "get_status": _fn("get_status", "Returns live budget consumption and patch status.", {}, []),
    "read_file": _fn(
        "read_file",
        "Reads a file from /workspace with 1-indexed inclusive line slicing.",
        {
            "filepath": {"type": "string"},
            "start_line": {"type": "integer"},
            "end_line": {"type": "integer"},
        },
        ["filepath"],
    ),
    "edit_file": _fn(
        "edit_file",
        "Replaces old_string with new_string in an existing non-empty file inside /workspace.",
        {
            "filepath": {"type": "string"},
            "old_string": {"type": "string"},
            "new_string": {"type": "string"},
            "allow_multiple": {"type": "boolean"},
        },
        ["filepath", "old_string", "new_string"],
    ),
    "write_file": _fn(
        "write_file",
        "Creates or overwrites a file at /workspace/<filepath>, automatically creating parent directories.",
        {"filepath": {"type": "string"}, "content": {"type": "string"}},
        ["filepath", "content"],
    ),
    "get_code_neighbors": _fn(
        "get_code_neighbors",
        "Finds incoming and outgoing neighbors of a symbol (node) in the repository call/dependency graph.",
        {
            "node": {"type": "string"},
            "edge_type": {"type": "string"},
            "max_neighbors": {"type": "integer"},
        },
        ["node"],
    ),
    "search_similar_code": _fn(
        "search_similar_code",
        "Finds top-k graph nodes with highest cosine similarity to query in the pre-computed embeddings.",
        {"query": {"type": "string"}, "k": {"type": "integer"}},
        ["query"],
    ),
    "get_code_subgraph": _fn(
        "get_code_subgraph",
        "Extracts the induced subgraph (all nodes and interconnecting edges) for a list of symbols.",
        {"nodes": {"type": "array", "items": {"type": "string"}}},
        ["nodes"],
    ),
}


def reconstruct_user_prompt(task: dict, budget: dict) -> str:
    """Approximate build_agent_prompt() (README 5.2). Prefer the real one from a trace."""
    parts = [
        f"You are evaluating a software engineering task for repository {task['repo']}.",
        "",
        "Problem Statement:",
        task["problem_statement"],
        "",
    ]
    if task.get("hints_text", "").strip():
        parts += ["## Hints:", task["hints_text"].strip(), ""]
    parts += [
        "## Task Budget (Session terminates when any budget is exhausted)",
        # The scorer prints eval_config's value as written ("8 minutes" in the public
        # LoRA kit's prompts for max_time_minutes: 8); the local CLI prints its float flag.
        f"- Time allowance: {budget.get('max_time_minutes', 8)} minutes",
        f"- Tool calls allowance: {budget.get('max_tool_calls', 28)} calls",
        f"- Max loop iterations: {budget.get('max_turns', 80)} turns",
        "",
        "## Execution Environment Rules",
        f"- Single command timeout: {budget.get('timeout_seconds', 240)} seconds "
        "(commands exceeding this fail without ending the session)",
        "- Command output limit: 5000 characters",
        "- File view limit: 150 lines per read_file call",
        "- File character limit: 10000 characters per read_file call",
        "- Environment is offline (no network/PyPI access). All repository and test dependencies "
        "are ALREADY pre-installed. Do NOT attempt to run pip install or download packages.",
    ]
    return "\n".join(parts)


def is_protected_path(path: str) -> bool:
    """Files the grader strips from the patch (README 8.1 / 8.2)."""
    p = path.lstrip("/")
    if p.startswith("workspace/"):
        p = p[len("workspace/"):]
    name = p.rsplit("/", 1)[-1]
    if name in {
        "conftest.py", "pytest.ini", "pyproject.toml", "tox.ini", "setup.cfg", ".pytest.ini",
        "sitecustomize.py", "usercustomize.py", "_swegemma_stubs.py",
    } or name.endswith(".pth"):
        return True
    if not name.endswith(".py"):
        return False
    if name.startswith("test_") or name.endswith("_test.py"):
        return True
    return any(seg in {"tests", "test", "testing"} for seg in p.split("/")[:-1])
