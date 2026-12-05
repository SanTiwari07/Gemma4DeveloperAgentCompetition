"""Comprehensive validation suite for Submission 12: schema, historical regression guards, notebook parity, and runtime checks."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
SUB12_DIR = Path(__file__).resolve().parent
SUB12_ZIP = SUB12_DIR / "submission.zip"
BEST_ZIP = ROOT / "0.2(BEST TILL NOW)" / "submission.zip"
ALLOWED_MODELS = {
    "gemma-4-31b-it-qat-w4a16-ct",
    "gemma-4-12b-it-qat-w4a16-ct",
    "gemma-4-e4b-it-qat-w4a16-ct",
    "gemma-4-e2b-it-qat-w4a16-ct",
}
CORE_TOOLS = ["run_command", "read_file", "edit_file", "write_file", "get_status", "submit_patch"]


def verify_archive_and_regressions() -> None:
    """Verify ZIP structure, competition schema, and absence of all confirmed Sub 1-11 regressions."""
    print(f"=== 1. Archive, Schema & Historical Regression Checks (Subs 1-11): {SUB12_ZIP.name} ===")
    assert SUB12_ZIP.exists(), f"Missing {SUB12_ZIP}"
    assert BEST_ZIP.exists(), f"Missing baseline {BEST_ZIP}"

    raw_bytes = SUB12_ZIP.read_bytes()
    assert len(raw_bytes) < 3 * 1024**3, "Archive exceeds 3 GiB limit"
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    print(f"  Archive Size    : {len(raw_bytes):,} bytes (< 3 GiB limit)")
    print(f"  SHA-256         : {sha256}")

    with zipfile.ZipFile(SUB12_ZIP, "r") as zf, zipfile.ZipFile(BEST_ZIP, "r") as zf_best:
        names = zf.namelist()
        assert sorted(names) == ["agent.yaml", "configs/sampling.yaml", "eval_config.yaml", "prompts/system.md"]
        for info in zf.infolist():
            full_mode = (info.external_attr >> 16) & 0o777777
            assert full_mode == 0o100644, f"Bad zip mode {oct(full_mode)} on {info.filename}"
            raw_member = zf.read(info.filename)
            assert b"\r\n" not in raw_member, f"CRLF found in {info.filename}"
            print(
                f"  Member          : {info.filename:<24} | {info.file_size:>5} B | "
                f"mode={oct(full_mode)} | sha={hashlib.sha256(raw_member).hexdigest()[:12]} [PASS]"
            )

        agent_raw = zf.read("agent.yaml").decode("utf-8")
        eval_raw = zf.read("eval_config.yaml").decode("utf-8")
        prompt = zf.read("prompts/system.md").decode("utf-8")
        best_prompt = zf_best.read("prompts/system.md").decode("utf-8")

        class IncludeLoader(yaml.SafeLoader):
            pass

        def include_constructor(loader, node):
            inc_path = loader.construct_scalar(node)
            assert ".." not in Path(inc_path).parts and not Path(inc_path).is_absolute(), f"Unsafe !include: {inc_path}"
            assert inc_path in names, f"Broken !include path: {inc_path}"
            if inc_path.endswith((".yaml", ".yml")):
                return yaml.load(zf.read(inc_path).decode("utf-8"), Loader=IncludeLoader)
            return zf.read(inc_path).decode("utf-8")

        IncludeLoader.add_constructor("!include", include_constructor)

        compiled_agent = yaml.load(agent_raw, Loader=IncludeLoader)
        compiled_eval = yaml.safe_load(eval_raw)["evaluation"]
        compiled_samp = compiled_agent["generate_content_config"]

        # 100% byte-for-byte parity with 0.20 baseline on all 3 YAML files (agent, sampling, eval_config)
        assert zf.read("agent.yaml") == zf_best.read("agent.yaml"), "agent.yaml differs from 0.20 baseline"
        assert zf.read("configs/sampling.yaml") == zf_best.read("configs/sampling.yaml"), "sampling.yaml differs from 0.20 baseline"
        assert zf.read("eval_config.yaml") == zf_best.read("eval_config.yaml"), "eval_config.yaml differs from 0.20 baseline"
        assert compiled_agent["model"] in ALLOWED_MODELS
        assert "agent_class" not in compiled_agent and "sub_agents" not in compiled_agent
        assert compiled_agent["tools"] == CORE_TOOLS
        assert compiled_eval == {"timeout_seconds": 180, "max_tool_calls": 28, "max_time_minutes": 8, "max_turns": 80}

        # Exact verified 0.20 sampling config
        assert compiled_samp["temperature"] == 0.2
        assert compiled_samp["top_p"] == 0.95
        assert compiled_samp["max_output_tokens"] == 8192
        assert compiled_samp["thinking_config"] == {"thinking_budget": 4096, "include_thoughts": True}
        assert "top_k" not in compiled_samp
        assert compiled_samp["max_output_tokens"] + 14336 <= 32768

        # Historical regression checks across Submissions 1-11
        assert "## Budget: 28 tool calls, 8 minutes" in prompt
        assert "docs_src/" in prompt and "_py39" in prompt and "_py310" in prompt and "_an" in prompt
        assert "even if given `/tmp/...`" in prompt
        assert "outside `<think>`" not in prompt and "STATE:" not in prompt and "Compaction-Safe" not in prompt
        assert "joined with `;`" in prompt and "CRITICAL `edit_file` Argument Order" in prompt
        assert "Stage 2" not in prompt and "git diff" not in prompt
        assert "```" not in prompt and "get_status" not in prompt
        assert "{" not in prompt and "}" not in prompt

        # Purged Sub 9/10/11 regressions
        assert "python3 - <<'PY'" not in prompt
        assert "used by callers" not in prompt and "coupled site" not in prompt
        assert "sibling methods in the same file/class" not in prompt
        assert "__getattr__" not in prompt
        assert "inline_snapshot" not in prompt and "dirty_equals" not in prompt
        assert "openapi_*" not in prompt and "default_styles.py" not in prompt and "nearby tests" not in prompt
        assert "git add -N -f" not in prompt

        # Verify Sub 8's proven 2-strike edit_file rule is preserved + surgical Sub 12 improvements
        assert prompt.splitlines()[18] == best_prompt.splitlines()[18], "Line 19 must preserve Sub 8's 2-strike edit_file rule"
        assert prompt.count("PYTHONPATH=/workspace:/workspace/src") == 5
        assert "fails collection solely due to missing optional plugins" in prompt
        assert "python3 -m py_compile" in prompt

        # Exact 53-line parity check: 49/53 lines byte-for-byte identical to 0.20 Best Score
        p12_lines = prompt.splitlines()
        p8_lines = best_prompt.splitlines()
        assert len(p12_lines) == 53 and len(p8_lines) == 53
        changed_indices = [i + 1 for i, (a, b) in enumerate(zip(p8_lines, p12_lines)) if a != b]
        assert changed_indices == [25, 27, 30, 34], f"Unexpected changed lines vs Sub 8: {changed_indices}"

    print(f"  Prompt Size     : {len(prompt.encode('utf-8')):,} bytes (53 lines; 49/53 lines identical to Sub 8)")
    print(f"  Changed Lines   : Lines {changed_indices} only")
    print("  Archive, Schema & Historical Regression Checks: ALL PASSED")


def verify_notebook_reproducibility() -> None:
    """Verify running kaggle_notebook.ipynb's cell reproduces submission.zip byte-for-byte."""
    print("\n=== 2. Kaggle Notebook Reproducibility Check ===")
    nb_path = SUB12_DIR / "kaggle_notebook.ipynb"
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    cell_src = "".join(nb["cells"][0]["source"])
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        script = tmp / "run_nb.py"
        script.write_text(cell_src, encoding="utf-8")
        res = subprocess.run([sys.executable, str(script)], cwd=tmp, capture_output=True, text=True, check=True)
        built_zip = tmp / "submission.zip"
        assert built_zip.exists(), "Notebook did not generate submission.zip"
        assert hashlib.sha256(built_zip.read_bytes()).hexdigest() == hashlib.sha256(SUB12_ZIP.read_bytes()).hexdigest(), (
            "Notebook output submission.zip SHA-256 differs from submission_12/submission.zip"
        )
        print(f"  Notebook output : {res.stdout.strip()} (SHA-256 matches submission_12/submission.zip) [PASS]")


def verify_pythonpath_and_pycompile_mechanics() -> None:
    """Verify PYTHONPATH=/workspace:/workspace/src shadowing guard and python3 -m py_compile gate in real subprocesses."""
    print("\n=== 3. Functional Runtime Mechanics Check (PYTHONPATH Precedence & py_compile) ===")
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        ws = tmp / "workspace"
        src = ws / "src"
        shadow = tmp / "shadow_root_repo"
        (ws / "flat_pkg").mkdir(parents=True)
        (src / "src_pkg").mkdir(parents=True)
        (shadow / "flat_pkg").mkdir(parents=True)
        (shadow / "src_pkg").mkdir(parents=True)

        (ws / "flat_pkg" / "__init__.py").write_text("VALUE = 'patched_flat'\n", encoding="utf-8")
        (src / "src_pkg" / "__init__.py").write_text("VALUE = 'patched_src'\n", encoding="utf-8")
        (shadow / "flat_pkg" / "__init__.py").write_text("VALUE = 'stale_shadow'\n", encoding="utf-8")
        (shadow / "src_pkg" / "__init__.py").write_text("VALUE = 'stale_shadow'\n", encoding="utf-8")

        env = os.environ.copy()
        # Simulate stale shadow path on PYTHONPATH before checking precedence of /workspace:/workspace/src
        env["PYTHONPATH"] = os.pathsep.join([str(ws), str(src), str(shadow)])
        code = "import flat_pkg, src_pkg; assert flat_pkg.VALUE == 'patched_flat'; assert src_pkg.VALUE == 'patched_src'; print('OK')"
        res = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True)
        assert res.stdout.strip() == "OK"
        print("  PYTHONPATH=/workspace:/workspace/src precedence (flat + src layout) : [PASS]")

        # Verify py_compile catches syntax errors and passes valid files
        bad_py = ws / "broken.py"
        bad_py.write_text("def f(:\n    pass\n", encoding="utf-8")
        bad_res = subprocess.run([sys.executable, "-m", "py_compile", str(bad_py)], capture_output=True, text=True, check=False)
        assert bad_res.returncode != 0, "py_compile failed to reject syntax error"
        good_res = subprocess.run(
            [sys.executable, "-m", "py_compile", str(ws / "flat_pkg" / "__init__.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        assert good_res.returncode == 0, f"py_compile rejected valid file: {good_res.stderr}"
        print("  python3 -m py_compile syntax gate (rejects invalid, accepts valid)  : [PASS]")


if __name__ == "__main__":
    from make_submission import build, sync_notebook

    build()
    sync_notebook()
    verify_archive_and_regressions()
    verify_notebook_reproducibility()
    verify_pythonpath_and_pycompile_mechanics()
