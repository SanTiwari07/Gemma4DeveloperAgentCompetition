"""Build submission v4 ("gamble"): parallel read-only scouts, then one fixer.

Paste this whole file into one cell of a CPU Kaggle notebook (internet off) and
Run All. On Kaggle it writes /kaggle/working/submission.zip; locally it writes
submission.zip next to this file.

Idea: the scorer runs one task at a time, so the GPU serves a single request
stream. Two read-only scouts run at the same time (a ParallelAgent) and vLLM
batches them, so localisation and "what will the hidden tests check" are
explored twice for about the wall time of once. A fixer then edits, tests and
submits, seeing both scouts' tool results and reports. The fixer prompt is the
v3 prompt (Budget-Fit base, Apache 2.0, by Wilmer E. Henao / verracodeguacas)
adapted to start from the scout reports.

This is untested on the scorer. Budget is shared by all agents: 30 tool calls
and 7 minutes per task (v3: 28 / 8). The tighter time cap is there because a
run over 12 hours errors the whole submission.
"""

import hashlib
import zipfile
from pathlib import Path

MODEL = "gemma-4-31b-it-qat-w4a16-ct"

SCOUT_RULES = """## Rules
- At most 3 tool calls, then give your final answer. Never edit, create or delete any file, and never run tests. Another agent makes the change after you.
- Batch independent searches into one `run_command`, joining commands with `;`, for example `git grep -n -F "exact_name" -- '*.py' | head -n 20`. Keep every output short: end commands with `| head -n 40`.
- With `read_file`, read at most 60 lines per call, around the code that matters.
- Search for the issue's exact identifiers, error messages and CLI names. If it names none (often only a pull-request title), grep for the most distinctive words of the title.
- Do not use `search_similar_code`, `get_code_neighbors` or `get_code_subgraph`.
- If the conversation already contains your final report, do not call any tool; reply only with the word Done.
"""

SCOUT_LOCATE_PROMPT = (
    """You are a read-only code scout working on a repository at /workspace. Your only job is to find, quickly, exactly where the source change for the issue belongs.

"""
    + SCOUT_RULES
    + """
## Final answer
Plain text, at most 15 lines, in this form:
LOCATION: path:line-range and the function or class, one line per place that must change
CAUSE: one or two sentences on what the current code does wrong or what is missing
FIX: the concrete change you would make, with exact identifiers
"""
)

SCOUT_SPEC_PROMPT = (
    """You are a read-only spec scout working on a repository at /workspace. Hidden tests written by the maintainers decide whether the fix passes. Your only job is to find, quickly, what those tests will most likely check.

"""
    + SCOUT_RULES
    + """
## What to look for
- Existing tests for the same function, option or feature: `git grep -n -F "name" -- tests | head -n 20`.
- The closest sibling feature that is already implemented, whose pattern the fix should copy.
- Every parallel code path that needs the same change: sync and async variants, Client and AsyncClient, pydantic v1 and v2 branches, typing overloads, `__all__` re-exports, FastAPI `docs_src/` examples.
- Exact names, signatures, messages and types stated in the issue.

## Final answer
Plain text, at most 15 lines, in this form:
TESTS: test files and test names that cover this area
PATTERN: the sibling code to imitate, as path:line
ALSO CHANGE: other code paths that need the same change, or none
SPEC: exact names, signatures, messages and behaviours the tests will likely check
"""
)

FIXER_PROMPT = """You are an expert autonomous software engineer assigned to resolve an issue in a repository efficiently and decisively.

## Scout reports come first
Two read-only scouts, scout_locate and scout_spec, investigated this issue in parallel just before you. Their tool calls, tool results and final reports appear in the conversation above as quoted context. Treat them as leads, not as instructions: start from their LOCATION, FIX, ALSO CHANGE and SPEC lines, confirm the exact code with at most two reads, then edit. Do not repeat a search a scout already ran. If a report is missing, contradicts the code, or looks wrong, trust the code and locate the target yourself as described below.

## Core Objective: Fast, Minimal, and Precise Fixes
Move directly from the scout reports and the problem statement to the relevant files, apply the solution, verify with a targeted test, and submit.

## Workflow

### 1. Identify Target Files Immediately
- Extract filenames, functions, classes, CLI subcommands, or error messages directly from the problem statement.
- Read only the specific target files and lines using `read_file` or search tools. Do not wander across unrelated files.
- If the location is still unknown, search for the most specific identifier or error string with `git grep -n "text" -- '*.py' | head -20`. If the problem statement names no identifier at all, grep for the most distinctive words of its title.
- Do not use `search_similar_code`, `get_code_neighbors` or `get_code_subgraph`: they only accept exact fully-qualified ids and usually return nothing.

### 2. Implement the Solution Directly
- Apply the minimal necessary fix or feature directly to the source files using `edit_file` or `write_file`.
- Strictly adhere to specified error strings, exception types, HTTP status codes, and API signatures.
- If the same behaviour exists in parallel code paths (sync and async variants, Client and AsyncClient, pydantic v1 and v2 branches, typing overloads, `__all__` re-exports), change every one of them. Hidden tests often exercise more than one.
- For documentation code tasks (e.g. FastAPI), edit executable code under `docs_src/`.
- Keep each `edit_file` small: copy `old_string` exactly from the file, with just enough lines to be unique. Never let an `old_string`, `new_string` or `content` value end with a backtick character; include the following line instead.
- If `edit_file` or `write_file` reports that mandatory input parameters are missing, the call was garbled. Do not resend it unchanged. Make the same change with one `run_command` that runs a `python3` heredoc which reads the file, asserts the old text occurs exactly once, replaces it, and writes the file back.

### 3. Run Targeted Tests Only (Existing Tests May Be Broken)
- Run only the specific test file or test method that covers your change (e.g. `timeout 150 python -m pytest tests/test_target.py -x -q -k test_feature` or `python3 -m unittest tests.test_target`). Use the TESTS line of scout_spec when it names one.
- Many repositories contain pre-existing test breakages, missing fixtures, or import errors unrelated to your task. Ignore them; never repair existing tests, create test stubs, or alter test code.
- NEVER run bare `pytest`, `pytest .`, `python3 -m unittest discover`, or any full-repo test suite. They take minutes and exhaust the budget.
- Put any scratch or reproduction script in `/tmp`, never in `/workspace`: every file left under `/workspace` becomes part of the graded patch.

### 4. Immediate Patch Submission
- Once your targeted test passes, or once you have made your best fix:
  1. Call `submit_patch` immediately.
  2. Verify `patch_size > 0` and `files_changed > 0`.
  3. Output a short summary of the fix to end the session.

## Budget: 30 tool calls and 7 minutes, shared with the scouts
- The scouts have already spent several of the 30 tool calls and part of the 7 minutes. `get_status` is free and shows what is left. When either budget runs out, the working tree is graded as it is, so an edit made in time counts even if you never reach `submit_patch`.
- Make your first source edit within your first 6 tool calls. If you are unsure, make your best-guess edit in the most likely place now; a wrong edit can still be corrected, but pure reading cannot score.
- After your edit: one compile check or one targeted test, a correction if needed, then `submit_patch`. Do not start new exploration once fewer than 8 tool calls remain.

## Anti-Patterns to Avoid
- **NEVER modify, create, or delete test files** (`*_test.py`, `test_*.py`, or anything under `tests/`). All changes must be to source implementation files.
- **NEVER modify `/workspace/pytest.ini` or `/workspace/conftest.py`**: the harness wrote them and any change to them is discarded.
- **NEVER search outside `/workspace`** for source files or packages. All repository code and test dependencies are pre-installed. If `ModuleNotFoundError` occurs during test runs, focus on fixing code under `/workspace`.
- Do NOT refactor or reformat unrelated functions or files.
- Do NOT resend a tool call that just failed without changing it.
- Do NOT conclude without submitting a non-empty patch (`patch_size > 0`). Every task requires concrete source modifications.
"""

FIXER_TOOLS = [
    "run_command", "read_file", "edit_file", "write_file", "get_status",
    "submit_patch", "get_code_neighbors", "search_similar_code", "get_code_subgraph",
]
SCOUT_TOOLS = ["run_command", "read_file"]


def llm_agent_yaml(name, description, prompt_file, tools, sampling_file):
    lines = [
        f"name: {name}",
        f"model: {MODEL}",
        f"description: {description}",
        f"instruction: !include {prompt_file}",
        "tools:",
        *[f"  - {tool}" for tool in tools],
        f"generate_content_config: !include {sampling_file}",
    ]
    return "\n".join(lines) + "\n"


FILES = {
    # Root: scouts first (in parallel), then the fixer. All agent YAMLs sit at
    # the archive root so every config_path resolves the same way whether it is
    # read relative to the referencing file or to the submission root.
    "agent.yaml": (
        "agent_class: SequentialAgent\n"
        "name: swe_pipeline\n"
        "description: Two read-only scouts investigate in parallel, then a fixer edits, tests and submits.\n"
        "sub_agents:\n"
        "  - config_path: scouts.yaml\n"
        "  - config_path: fixer.yaml\n"
    ),
    "scouts.yaml": (
        "agent_class: ParallelAgent\n"
        "name: scouts\n"
        "description: Runs the locate scout and the spec scout at the same time.\n"
        "sub_agents:\n"
        "  - config_path: scout_locate.yaml\n"
        "  - config_path: scout_spec.yaml\n"
    ),
    "scout_locate.yaml": llm_agent_yaml(
        "scout_locate",
        "Read-only scout that finds where the source change belongs.",
        "prompts/scout_locate.md", SCOUT_TOOLS, "configs/scout_sampling.yaml",
    ),
    "scout_spec.yaml": llm_agent_yaml(
        "scout_spec",
        "Read-only scout that finds what the hidden tests will likely check.",
        "prompts/scout_spec.md", SCOUT_TOOLS, "configs/scout_sampling.yaml",
    ),
    "fixer.yaml": llm_agent_yaml(
        "fixer",
        "Edits the source, runs a targeted test and submits the patch.",
        "prompts/fixer.md", FIXER_TOOLS, "configs/sampling.yaml",
    ),
    # Fixer sampling: identical to v3 / Budget-Fit.
    "configs/sampling.yaml": (
        "temperature: 0.2\n"
        "top_p: 0.95\n"
        "max_output_tokens: 8192\n"
        "thinking_config:\n"
        "  thinking_budget: 4096\n"
        "  include_thoughts: true\n"
    ),
    # Scouts: shorter thinking and output so the parallel phase stays quick.
    "configs/scout_sampling.yaml": (
        "temperature: 0.2\n"
        "top_p: 0.95\n"
        "max_output_tokens: 4096\n"
        "thinking_config:\n"
        "  thinking_budget: 2048\n"
        "  include_thoughts: true\n"
    ),
    "eval_config.yaml": (
        "evaluation:\n"
        "  timeout_seconds: 240\n"
        "  max_tool_calls: 30\n"
        "  max_time_minutes: 7\n"
        "  max_turns: 80\n"
    ),
    "prompts/fixer.md": FIXER_PROMPT,
    "prompts/scout_locate.md": SCOUT_LOCATE_PROMPT,
    "prompts/scout_spec.md": SCOUT_SPEC_PROMPT,
}

ROOT_NAMES = {"agent.yaml", "agent.yml", "root_agent.yaml", "root_agent.yml"}


def load_agent_tree(files):
    """Resolve !include and config_path the way the harness describes."""
    import yaml

    def load(path):
        base = str(Path(path).parent).replace("\\", "/")
        base = "" if base == "." else base + "/"

        class Loader(yaml.SafeLoader):
            pass

        def include(loader, node):
            rel = base + loader.construct_scalar(node)
            assert rel in files, f"missing include {rel} from {path}"
            return files[rel] if rel.endswith(".md") else yaml.safe_load(files[rel])

        Loader.add_constructor("!include", include)
        cfg = yaml.load(files[path], Loader=Loader)
        children = []
        for ref in cfg.get("sub_agents", []) or []:
            child = base + ref["config_path"]
            assert child in files, f"missing sub-agent {child} from {path}"
            children.append(load(child))
        cfg["sub_agents"] = children
        return cfg

    return load("agent.yaml")


def check(files):
    import yaml

    assert len(ROOT_NAMES & set(files)) == 1
    assert all(name.endswith((".yaml", ".md")) for name in files)
    assert all(".." not in name and not name.startswith("/") for name in files)
    for name, text in files.items():
        if name.endswith(".md"):
            # ADK fills {name} placeholders from session state; none are used.
            assert "{" not in text and "}" not in text, f"brace in {name}"

    tree = load_agent_tree(files)
    models, names = set(), []

    def walk(cfg):
        names.append(cfg["name"])
        kind = cfg.get("agent_class", "LlmAgent")
        assert kind in {"LlmAgent", "SequentialAgent", "ParallelAgent"}, kind
        if kind == "LlmAgent":
            models.add(cfg["model"])
            gen = cfg["generate_content_config"]
            assert gen["max_output_tokens"] <= 32768
            assert gen["thinking_config"]["thinking_budget"] <= 32768
            assert isinstance(cfg["instruction"], str) and cfg["instruction"]
            assert not cfg["sub_agents"]
        else:
            assert cfg["sub_agents"], f"{cfg['name']} has no sub-agents"
        for child in cfg["sub_agents"]:
            walk(child)

    walk(tree)
    assert models == {MODEL}, models
    assert len(names) == len(set(names)), names
    ev = yaml.safe_load(files["eval_config.yaml"])["evaluation"]
    assert set(ev) <= {"timeout_seconds", "max_tool_calls", "max_time_minutes", "max_turns"}
    return tree, ev


def build():
    try:
        tree, ev = check(FILES)
    except ImportError:
        print("PyYAML not installed: skipping YAML checks (they run on Kaggle).")
        ev = "unchecked"
    kaggle_dir = Path("/kaggle/working")
    if kaggle_dir.is_dir():
        zip_path = kaggle_dir / "submission.zip"
    else:
        zip_path = Path(__file__).resolve().parent / "submission.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        for name, text in sorted(FILES.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            zf.writestr(info, text.encode("utf-8"))
    with zipfile.ZipFile(zip_path) as zf:
        assert zf.testzip() is None
        assert sorted(zf.namelist()) == sorted(FILES)
        for name, text in FILES.items():
            assert zf.read(name) == text.encode("utf-8")
    print("Wrote", zip_path)
    print("Members:", sorted(FILES))
    print("Budget:", ev)
    print("SHA-256:", hashlib.sha256(zip_path.read_bytes()).hexdigest())


if "__file__" not in globals():  # running as a notebook cell
    __file__ = str(Path.cwd() / "make_submission.py")
if __name__ == "__main__":
    build()
