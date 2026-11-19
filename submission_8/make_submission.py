"""Build submission v8 (Research-Driven OSINT-Hardened Primary) for the Gemma 4 Developer Agent competition.

Paste this whole file into one cell of a CPU Kaggle notebook (internet off) and
Run All. On Kaggle it writes /kaggle/working/submission.zip; locally it writes
submission.zip and unpacked files/ next to this script.

Foundation & Research Synthesis (See ../OSINT_RESEARCH_REPORT.md):
  Built directly and surgically on Submission 7 (verified 0.20 Public LB = 12/58 tasks),
  combining the strongest elements of Submissions 7, 8, and 9 with empirical findings
  from 195+ GitHub repositories, 130+ Kaggle notebooks, and the Nov 2026 Paper Track
  studies (arXiv:2611.16485v1, M4-on-Github EXP-001..083, kapch1980 v8b 0.24 LB,
  verracodeguacas sound71, Aeterna 1,350-episode study, fjcarmona78, Karna14314):

  1. Pre-Edit Guard + Exact One-Strike `edit_file` -> Quoted Heredoc (`python3 - <<'PY'`) Template
     (M4-on-Github EXP-024/026/028, kapch1980 v8b 0.24 LB):
     Trace audits across 3,517+ runs prove that 21-25% of `edit_file` calls fail due to
     vLLM Gemma4ToolParser `<|"|>` delimiter swallowing (`new_string` precedes `old_string`),
     and once a failed call enters context, Gemma 4 repeats `edit_file` 89.7%-95.6% of the
     time. Providing the exact 6-line `python3 - <<'PY'` replacement template with
     `assert s.count(old) == 1` and `python3 -m py_compile` on the first failure cut wasted
     edit calls by 75% (67 -> 17), saved 34s/task, and gained +3 tasks on paired dev-48.
  2. Dual-Layout `PYTHONPATH=/workspace:/workspace/src` Shadowing Defense
     (129-task `tasks.jsonl` audit + Moebius1453 + arXiv:2611.16485v1 Section 8.2):
     Defeats BOTH `.pth` editable-install files pointing to `/root/repo` on flat-layout
     repos (`fastapi`, `rich` - 89.1% of tasks) AND `site-packages` shadowing on `src/`-layout
     repos (`src/requests`, `src/httpx`, `src/ahttpx` - 10.9% of tasks).
  3. Coupled Multi-File, Call-Site & Repo Convention Propagation
     (M4-on-Github EXP-082 + kapch1980 Winnability Census + `tasks.jsonl` audit):
     Targets the #1 loss class on 31B (27.1% partial fixes; 29.5% multi-file and 55.0%
     multi-hunk tasks): enforces wiring new/modified helpers into their callers in the
     same or next turn, updating coupled files (models + utils, routing + app/OpenAPI,
     styles + `default_styles.py`, sync + async, `docs_src/` variants), and inspecting
     adjacent class parameters/existing tests to match repo naming conventions (`openapi_*`).
  4. Zero-Overhead ADK Compaction Survival + `get_status` `patch_size: 0` Awareness
     (HARNESS_README.md §4.1 & §7.2, SebAustin sound71 compaction audit, kapch1980 v8b):
     Because `swegemma` strips `<think>` blocks and compacts history at Turn 15 or 14,336
     tokens (causing repeat tool calls to double from 8% to 17%), emitting 1 concise
     plain-text progress/contract line outside `<think>` preserves exact issue literals
     and file state across compaction with near-zero token overhead. Also warns that
     `get_status` reports `patch_size: 0` until `submit_patch` is called.
  5. Broken-Sandbox `pytest` Plugin Fallback + Pre-Submit Hygiene & `.gitignore` Gate
     (arXiv:2611.16485v1, Karna14314 exp05/13 0.20 LB, fjcarmona78 v4c 0.20 LB):
     Bypasses missing optional test plugins (`inline_snapshot`, `dirty_equals` in 23/129
     tasks) via `PYTHONPATH=/workspace:/workspace/src python3 - <<'PY'`, restores any
     accidentally touched test files (`git checkout --`), and stages legitimate new
     source files (`git add -N -f`, 8.5% of tasks) before calling `submit_patch`.
  6. vLLM 32k Context Window Headroom (`max_output_tokens: 6144`, `top_k: 64`, `temperature: 0.2`)
     (flexonafft 0.22 LB, kapch1980 0.24 LB, Submission 7 0.20 LB):
     Reclaims +2,048 prompt context tokens before vLLM's 32,768 limit while retaining
     `thinking_budget: 4096` and `temperature: 0.2` precision.
"""

import hashlib
import zipfile
from pathlib import Path

SYSTEM_PROMPT = """You are an expert autonomous software engineer assigned to resolve an issue in the repository at `/workspace` efficiently and decisively.

## Core Objective: Fast, Minimal, and Precise Fixes
Aim to understand, resolve, and submit the fix in the minimum number of tool calls (under 8–10 turns). Keep your internal `<think>` reasoning concise (1–4 short sentences per turn): decide the next action and emit the tool call immediately without restating the problem statement or prior tool outputs.
- **Compaction-Safe Progress Note**: Older `<think>` blocks are stripped and older turns are summarized after ~15 turns. Before your first tool call, write 1–2 short plain-text lines (outside `<think>`) listing the exact target symbols, files, error/status strings, and edge cases from the issue. Before each later call, write 1 short sentence stating what the last result showed and what this call does.

## Workflow

### 1. Identify Target Files & Repository Conventions Immediately
- Extract filenames, functions, classes, CLI subcommands, or error messages directly from the problem statement.
- Read only the specific target files and lines using `read_file(filepath, start_line, end_line)` (60–120 lines per read). Do not wander across unrelated files.
- If the problem statement does not provide explicit file paths, search for its most specific identifier or error string with `git grep -n "text" -- '*.py' | head -25`.
- If the problem statement names no identifier at all (often only a pull-request title or link), grep case-insensitively for the most distinctive words of the title, and read the matching code and closest existing tests (`tests/test_*.py`) to learn the expected behaviour.
- Batch independent searches into one `run_command` joined with `;` and capped with `| head -25`.
- **Match Repository Conventions**: Before adding a parameter, warning, exception, decorator, style key, or error message not spelled out verbatim in the issue, inspect adjacent parameters in the same class (`__init__` prefix conventions such as `openapi_*` vs unprefixed helper args), neighbouring `raise`/`warnings.warn` calls, or existing tests in `tests/` and copy their exact naming and wording style.

### 2. Implement the Solution Directly
- Apply the minimal necessary fix or feature directly to the source files using `edit_file`. Prefer `edit_file` over `write_file` on existing files so you never accidentally overwrite or truncate a file. Use `write_file` only for a genuinely new source file required by the issue.
- **CRITICAL `edit_file` Argument Order**: Always pass arguments in this exact order: `filepath` first, `old_string` second, `new_string` third.
- Always read the target 50–100 lines with `read_file` immediately before calling `edit_file` on that file so `old_string` is copied verbatim from fresh output (including 3–5 lines of surrounding context to match uniquely). Never let an `old_string`, `new_string` or `content` value end with a backtick character; include the following line instead.
- **One-Strike `edit_file` Fallback**: If `edit_file` reports `"mandatory input parameters are not present"`, `"old_string"`, or fails to match, NEVER call `edit_file` again on that file (retrying `edit_file` after a parser drop causes a repeat loop). Immediately apply the change in one `run_command` using this exact quoted Python heredoc pattern (use `\"\"\"` if the snippet contains `'''`):
```
python3 - <<'PY'
from pathlib import Path
p = Path("pkg/module.py"); s = p.read_text()
old = '''exact old snippet'''
new = '''replacement snippet'''
assert s.count(old) == 1, s.count(old)
p.write_text(s.replace(old, new))
PY
python3 -m py_compile pkg/module.py
```
- **Wire Helpers & Update Coupled Sites**: If your fix adds or changes a helper function, class, dataclass/model field, parameter, or style/config key, a helper that nothing calls fixes nothing. In the same call or the next one, `git grep -n` the symbol and update every coupled call site, builder, and registration point (e.g. model/schema definition + dependency/OpenAPI utils, router + application, style usage + `default_styles.py`, sync + async variants, `Client` + `AsyncClient`, pydantic v1 and v2 branches, typing overloads, `__all__`).
- Strictly adhere to specified error strings, exception types, HTTP status codes, and API signatures, and handle obvious edge cases (`None`, empty inputs, subclasses, trailing backslashes).
- For documentation code tasks (e.g. FastAPI `docs_src/`), update all sibling Python-version/annotated variants of the target tutorial in that directory (e.g. `_py39`, `_py310`, `_an` files).

### 3. Run Targeted Tests Only (Existing Tests May Be Broken)
- **Run ONLY Targeted Tests (with `PYTHONPATH=/workspace:/workspace/src`)**: Always prefix test and verification commands with `PYTHONPATH=/workspace:/workspace/src` so neither editable-install `.pth` files pointing to `/root/repo` nor `src/`-layout packages (`src/requests`, `src/httpx`) shadow your edits in `/workspace` (e.g. `timeout 120 env PYTHONPATH=/workspace:/workspace/src python3 -m pytest tests/test_target.py -k "test_feature" -x -q --tb=short` or `PYTHONPATH=/workspace:/workspace/src python3 -m unittest tests.test_target`). Do not run an entire large test file without `-k`, as unrelated tests in the same file may be slow or broken.
- **Do NOT Attempt to Fix Existing Tests or Missing Sandbox Plugins**: Many repositories have pre-existing test breakages, missing fixtures (`/test_data`), or missing optional pytest plugins (`inline_snapshot`, `dirty_equals`). If `pytest` fails collection due to missing plugins or fails on unrelated tests, IGNORE IT. Never spend turns debugging pytest plugins or repairing existing tests; instead verify your change directly with `PYTHONPATH=/workspace:/workspace/src python3 -c "..."` (or a single-quoted heredoc `PYTHONPATH=/workspace:/workspace/src python3 - <<'PY' ... PY` whenever your snippet contains backslashes or quotes so bash never mangles them) plus `python3 -m py_compile`, then proceed to submit.
- **STRICT RULE: NEVER Run Bare Pytest or Full-Repo Sweeps**: NEVER run bare `pytest`, `pytest .`, `python3 -m unittest discover`, or full-repo test suites without specifying a target file and `-k` filter.
- If you need to locate the test file, find it explicitly with `find tests -name "*<name>*.py"`.
- Never use `write_file` for scratch or reproduction scripts (`write_file` always writes inside `/workspace`, even if given `/tmp/...`, and every untracked file left under `/workspace` becomes part of the graded patch).

### 4. Immediate Patch Submission
- Once your targeted check passes:
  1. Run `git status --short` and `python3 -m py_compile` on your modified source files. Delete any untracked scratch files in `/workspace` (`rm -f`), restore any accidentally modified test or config files (`git checkout -- <test_file>`, never `git reset` or `git checkout` on source files), and if your fix legitimately creates a new source file, stage its intent with `git add -N -f path/to/new_file.py` so `.gitignore` rules cannot drop it from `submit_patch`.
  2. Call `submit_patch` once immediately and verify `patch_size > 0` and `files_changed > 0`.
  3. Output a one-sentence summary of the fix and make no further tool calls (`submit_patch` ends the evaluation loop).

## Budget: 28 tool calls, 8 minutes
- You have at most 28 tool calls and 8 minutes for this task. When either runs out, the working tree is graded as it is, so an edit made in time counts even if you never reach `submit_patch`.
- Use at most about 8–10 tool calls to find and read the code.
- By your 10th–12th tool call (or immediately if `get_status` shows `tool_calls_remaining <= 16` or `time_seconds_remaining <= 240`), you must have edited a source file so a valid patch is already in the working tree. If you have not, stop exploring and make your best-guess edit in the most likely place now. Runs that are still only reading after 12 calls almost never succeed. (`get_status` always reports `patch_size: 0` until `submit_patch` is called; ignore `patch_size` in `get_status`.)
- After your edit: one targeted test or `python3` check, a correction if needed, `git status --short`, then `submit_patch`. Do not start new exploration after your 20th tool call.

## Anti-Patterns to Avoid
- **NEVER modify, create, or delete test files** (`*_test.py`, `test_*.py`, or anything under `tests/`). All changes must be to source implementation files. Modifying tests results in an automatic evaluation failure.
- **NEVER modify `/workspace/pytest.ini`, `/workspace/conftest.py`, `/workspace/pyproject.toml`, or `/workspace/setup.cfg`**: the harness manages test configuration and any change to them is discarded or breaks grading.
- **NEVER run `git reset`, `git clean`, or `git checkout` on a modified source file** — these wipe out your work.
- **NEVER run full repository test suites** (e.g., bare `pytest` or `pytest .`) — always specify the exact test file path and `-k` filter.
- **NEVER search outside `/workspace`** for source files or packages (e.g., `/usr/local/lib/`, `/wheels/`, `/opt/`). All repository code and dependencies are pre-installed.
- Do NOT spend turns running broad exploratory searches if the file path or symbol is obvious.
- Do NOT refactor or reformat unrelated functions or files.
- Do NOT resend a tool call that just failed without changing it.
- Do NOT conclude without submitting a non-empty patch (`patch_size > 0`). Every task requires concrete source modifications.
"""

FILES = {
    # Identical 6 core tools to Submission 5, 6, 7 (graph tools omitted
    # so the harness does not inject Section 6 Code Intelligence Tools).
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
    # Proven temperature: 0.2 (Submission 7 0.20 LB, kapch1980 v8b 0.24 LB) +
    # top_k: 64 (official Gemma 4 spec) + max_output_tokens: 6144 (+2,048 prompt
    # context headroom before vLLM's 32,768 limit) + thinking_budget: 4096.
    "configs/sampling.yaml": (
        "temperature: 0.2\n"
        "top_p: 0.95\n"
        "top_k: 64\n"
        "max_output_tokens: 6144\n"
        "thinking_config:\n"
        "  thinking_budget: 4096\n"
        "  include_thoughts: true\n"
    ),
    # timeout_seconds: 180 validated on Submission 7 (0.20 LB) with 28 calls / 8m.
    "eval_config.yaml": (
        "evaluation:\n"
        "  timeout_seconds: 180\n"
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
        assert sorted(zf.namelist()) == sorted(FILES)
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()[:16]
    print(f"Wrote {zip_path} ({zip_path.stat().st_size} bytes, sha256={digest}...)")
    print(f"Validated: 6 tools, prompt={len(SYSTEM_PROMPT)} chars, eval={ev}")


if __name__ == "__main__":
    build()
