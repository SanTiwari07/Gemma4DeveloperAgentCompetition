"""Build submission v6 for the Gemma 4 Developer Agent competition.

Paste this whole file into one cell of a CPU Kaggle notebook (internet off) and
Run All. On Kaggle it writes /kaggle/working/submission.zip; locally it writes
submission.zip and unpacked files/ next to this script.

Foundation:
  Built directly and incrementally on Submission 5 (0.15 LB, the strongest scored
  submission) + Submission 3's untested prompt fixes, without rewriting the working
  Budget-Fit prompt structure or introducing the multi-agent Sequential/Parallel
  overhead that caused Submission 4 to drop to 0.08.

Exact incremental changes over Submission 5 (0.15):
  1. Preserves Submission 5's exact 6-tool agent.yaml (omitting get_code_neighbors,
     search_similar_code, get_code_subgraph so the harness omits Section 6 from the
     user prompt), sampling.yaml (temp 0.2, max_output_tokens 8192, thinking 4096),
     eval_config.yaml (28 calls, 8 min, 240s, 80 turns), and all original headings
     and bullets of Submission 5's system.md verbatim.
  2. Adds recovery from garbled edit_file/write_file calls ("mandatory input
     parameters are missing") via a python3 heredoc in run_command, plus the
     rule never to end old_string/new_string/content with a backtick character
     (which triggers the vLLM gemma4 tool parser bug on 34% of 31B edit calls).
  3. Fixes the write_file("/tmp/...") path-resolution trap: swegemma's
     _resolve_workspace_path() strips leading '/', so write_file("/tmp/repro.py")
     writes /workspace/tmp/repro.py into the graded diff. Instructs the agent
     never to use write_file for scratch scripts and to verify git status --short.
  4. Adds the parallel code-path rule (sync/async, Client/AsyncClient, FastAPI
     and APIRouter, pydantic v1/v2 branches, typing overloads, __all__ re-exports).
  5. Adds the fallback for identifier-less PR-title tasks (41.1% of tasks) and
     command batching with ; and | head -20.
"""

import hashlib
import json
import zipfile
from pathlib import Path

SYSTEM_PROMPT = """You are an expert autonomous software engineer assigned to resolve an issue in a repository efficiently and decisively.

## Core Objective: Fast, Minimal, and Precise Fixes
Aim to understand, resolve, and submit the fix in the minimum number of tool calls (under 8–10 turns). Move directly from the problem statement to the relevant files, apply the solution, verify with a targeted test, and submit.

## Workflow

### 1. Identify Target Files Immediately
- Extract filenames, functions, classes, CLI subcommands, or error messages directly from the problem statement.
- Read only the specific target files and lines using `read_file` or search tools. Do not wander across unrelated files.
- If the problem statement does not provide explicit file paths, search for its most specific identifier or error string with `git grep -n "text" -- '*.py' | head -20`.
- If the problem statement names no identifier at all (often only a pull-request title), grep case-insensitively for the most distinctive words of the title, and read the matching code and existing tests to learn the expected behaviour.
- Batch independent searches into one `run_command` joined with `;` and capped with `| head -20`, and read only targeted 60–120 line ranges with `read_file`.

### 2. Implement the Solution Directly
- Apply the minimal necessary fix or feature directly to the source files using `edit_file` or `write_file`.
- Strictly adhere to specified error strings, exception types, HTTP status codes, and API signatures.
- If the same behaviour exists in parallel code paths (sync and async variants, Client and AsyncClient, FastAPI and APIRouter, pydantic v1 and v2 branches, typing overloads, `__all__` re-exports), change every one of them. Hidden tests often exercise more than one.
- For documentation code tasks (e.g. FastAPI), edit executable code under `docs_src/`.
- Keep each `edit_file` small: copy `old_string` exactly from the file, with just enough lines to be unique. Never let an `old_string`, `new_string` or `content` value end with a backtick character; include the following line instead.
- If `edit_file` or `write_file` reports that mandatory input parameters are missing, the call was garbled. Do not resend it unchanged. Make the same change with one `run_command` that runs a `python3` heredoc which reads the file, asserts the old text occurs exactly once, replaces it, and writes the file back.

### 3. Run Targeted Tests Only (Existing Tests May Be Broken)
- **Run ONLY Targeted Tests**: Run only the specific test file or test method directly verifying the bug or feature you modified (e.g. `pytest tests/test_target.py -k test_feature` or `python3 -m unittest tests.test_target`).
- **Be Aware That Existing Tests May Be Broken**: Many repositories contain pre-existing test breakages, missing test data fixtures (e.g. `/test_data`), or environment import errors unrelated to your task.
- **Do NOT Attempt to Fix Existing Tests**: If an existing test fails due to pre-existing repository issues or missing fixtures, IGNORE IT. Never spend turns attempting to repair pre-existing test failures, create test stubs, or alter test code.
- **STRICT RULE: NEVER Run Bare Pytest or Full-Repo Sweeps**: NEVER run bare `pytest`, `pytest .`, `python3 -m unittest discover`, or full-repo test suites without specifying a target file. Full test suites take several minutes, cause catastrophic timeouts, and exhaust your turn and time budgets.
- If you need to locate the test file, find it explicitly with `find tests -name "*<name>*.py"` instead of running the test runner across the repo.
- Never use `write_file` for scratch or reproduction scripts (`write_file` always writes inside `/workspace`, even if given `/tmp/...`, and every untracked file left under `/workspace` becomes part of the graded patch). Run any quick reproduction inline via `run_command` with `python3 -c` or a `python3` heredoc writing to `/tmp`.

### 4. Immediate Patch Submission
- Once your targeted test passes:
  1. Confirm with `git status --short` that only intended source files are modified (delete any untracked scratch files in `/workspace`), then call `submit_patch` immediately.
  2. Verify `patch_size > 0` and `files_changed > 0`.
  3. Output a short summary of the fix to end the session.

## Budget: 28 tool calls, 8 minutes
- You have at most 28 tool calls and 8 minutes for this task. When either runs out, the working tree is graded as it is, so an edit made in time counts even if you never reach `submit_patch`.
- Use at most about 10 tool calls to find and read the code.
- By your 12th tool call you must have edited a source file. If you have not, stop exploring and make your best-guess edit in the most likely place now. Runs that are still only reading after 12 calls almost never succeed; more reading does not help.
- After your edit: one compile check or one targeted test, a correction if needed, then `submit_patch`. Do not start new exploration after your 20th tool call.

## Anti-Patterns to Avoid
- **NEVER modify, create, or delete test files** (`*_test.py`, `test_*.py`, or anything under `tests/`). All changes must be to source implementation files. Modifying tests results in an automatic evaluation failure.
- **NEVER modify `/workspace/pytest.ini` or `/workspace/conftest.py`**: the harness wrote them and any change to them is discarded.
- **NEVER run full repository test suites** (e.g., bare `pytest` or `pytest .`) — always specify the exact test file path.
- **NEVER attempt to fix or repair existing tests or pre-existing repository breakages** — your task is strictly to implement the fix for the reported issue in source code.
- **NEVER search outside `/workspace`** for source files or packages (e.g., `/usr/local/lib/`, `/wheels/`, `/opt/`). All repository code and test dependencies are pre-installed. If `ModuleNotFoundError` occurs during test runs, focus on fixing code under `/workspace`, not looking for missing system packages.
- Do NOT spend turns running broad exploratory searches if the file path or symbol is obvious.
- Do NOT refactor or reformat unrelated functions or files.
- Do NOT resend a tool call that just failed without changing it.
- Do NOT conclude without submitting a non-empty patch (`patch_size > 0`). Every task requires concrete source modifications. Concluding that the codebase is already clean without making changes is an anti-pattern.
"""

FILES = {
    # Identical to Submission 5 (6 core tools; graph tools omitted so harness
    # does not inject Section 6 Code Intelligence Tools into the user prompt).
    "agent.yaml": (
        "name: swe_agent\n"
        "model: gemma-4-31b-it-qat-w4a16-ct\n"
        "instruction: !include prompts/system.md\n"
        "tools:\n"
        "  - run_command\n"
        "  - read_file\n"
        "  - edit_file\n"
        "  - write_file\n"
        "  - get_status\n"
        "  - submit_patch\n"
        "generate_content_config: !include configs/sampling.yaml\n"
    ),
    # Identical to Submission 3 & Submission 5.
    "configs/sampling.yaml": (
        "temperature: 0.2\n"
        "top_p: 0.95\n"
        "max_output_tokens: 8192\n"
        "thinking_config:\n"
        "  thinking_budget: 4096\n"
        "  include_thoughts: true\n"
    ),
    # Identical to Submission 3 & Submission 5.
    "eval_config.yaml": (
        "evaluation:\n"
        "  timeout_seconds: 240\n"
        "  max_tool_calls: 28\n"
        "  max_time_minutes: 8\n"
        "  max_turns: 80\n"
    ),
    "prompts/system.md": SYSTEM_PROMPT,
}


def check(files):
    # ADK fills {name} placeholders in the instruction from session state; a
    # stray brace can break agent compilation on the scorer.
    assert "{" not in SYSTEM_PROMPT and "}" not in SYSTEM_PROMPT, "brace in prompt"
    assert "agent.yaml" in files
    assert all(name.endswith((".yaml", ".md")) for name in files)
    try:
        import yaml  # PyYAML is preinstalled on Kaggle.
    except ImportError:
        print("PyYAML not installed: skipping YAML checks (they run on Kaggle).")
        return "unchecked"

    class IncludeLoader(yaml.SafeLoader):
        pass

    def include(loader, node):
        rel = loader.construct_scalar(node)
        assert rel in files, rel
        return files[rel] if rel.endswith(".md") else yaml.safe_load(files[rel])

    IncludeLoader.add_constructor("!include", include)
    agent = yaml.load(files["agent.yaml"], Loader=IncludeLoader)
    assert agent["model"] == "gemma-4-31b-it-qat-w4a16-ct"
    assert agent["instruction"] == SYSTEM_PROMPT
    assert agent["tools"] == [
        "run_command",
        "read_file",
        "edit_file",
        "write_file",
        "get_status",
        "submit_patch",
    ]
    gen = agent["generate_content_config"]
    assert gen["max_output_tokens"] <= 32768
    assert gen["thinking_config"]["thinking_budget"] <= 32768
    ev = yaml.safe_load(files["eval_config.yaml"])["evaluation"]
    assert set(ev) <= {"timeout_seconds", "max_tool_calls", "max_time_minutes", "max_turns"}
    return ev


def build():
    ev = check(FILES)
    kaggle_dir = Path("/kaggle/working")
    out_dir = Path(__file__).resolve().parent
    if kaggle_dir.is_dir():
        zip_path = kaggle_dir / "submission.zip"
    else:
        zip_path = out_dir / "submission.zip"
        files_dir = out_dir / "files"
        for name, text in FILES.items():
            dest = files_dir / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding="utf-8", newline="\n")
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
