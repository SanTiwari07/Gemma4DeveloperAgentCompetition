"""Compare the released packages using the organizer compiler and a scripted ADK model.

Run with Python 3.12 and Git on PATH. The release check used the Kaggle wheelhouse
metric/gemma-4-developer-agent-wheelhouse versions of swegemma 0.2.11,
adk-submission 0.2.13 and adk-eval-core 0.1.0. Install google-adk 1.36.1,
google-genai 2.11.0, the compiler/core dependencies, networkx, litellm, PyYAML
and pytest in an isolated environment. The GPU serving extras are unused here.

Run python test_harness_smoke.py from this directory. Archive identities are
pinned, the model emits fixed tool calls, and each variant uses a newly created
temporary checkout. The script writes no data into the project. After the
scripted tool calls finish, a clean clone exercises a failing test, applies
the extracted patch, reruns pytest, and checks both JUnit reports using the
organizer's validator. A separate 23-read boundary probe varies the tool-call
limit alone while holding the timer at five minutes. Elapsed time describes the fixtures.
"""

import asyncio
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
os.environ["OTEL_SDK_DISABLED"] = "true"
import yaml
from adk_eval_core.sandbox.base import ExecutionResult
from adk_submission import ModelRegistry, compile_submission
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import InMemoryRunner
from google.genai import types
from swegemma.config import EvalConfig, build_submission_limits
from swegemma.context import SwegemmaContext
from swegemma.harness.verification import _validate_junit_xml

ALIAS = "gemma-4-31b-it-qat-w4a16-ct"
FIXTURE = "def increment(n):\n    return n - 1\n"
CHECK = 'python -c "from counter import increment; assert increment(1) == 2"'
ACTIONS = [
    ("get_status", {}),
    ("read_file", {"filepath": "counter.py"}),
    (
        "edit_file",
        {
            "filepath": "counter.py",
            "old_string": "    return n - 1",
            "new_string": "    return n + 1",
        },
    ),
    ("run_command", {"command": CHECK}),
    ("submit_patch", {}),
]


def run(argv, cwd):
    return subprocess.run(argv, cwd=cwd, check=True, capture_output=True, text=True)


class Scripted(BaseLlm):
    index: int = 0

    async def generate_content_async(self, llm_request, stream=False):
        name, args = ACTIONS[self.index]
        self.index += 1
        yield LlmResponse(
            content=types.Content(
                role="model",
                parts=[types.Part.from_function_call(name=name, args=args)],
            )
        )


class LocalGitTransport:
    """Replace the container transport with a temp Git checkout and an allowlisted command map."""

    def __init__(self, ws):
        self.ws = ws

    def copy_from(self, container, src, dst):
        assert Path(src).name == "counter.py"
        shutil.copyfile(self.ws / "counter.py", dst)

    def copy_to(self, container, src, dst):
        assert Path(src).name == "counter.py"
        shutil.copyfile(src, self.ws / "counter.py")

    def exec(self, container, command, timeout=None):
        commands = {
            CHECK: [
                sys.executable,
                "-B",
                "-c",
                "from counter import increment; assert increment(1) == 2",
            ],
            "cd /workspace && git add -N .": ["git", "add", "-N", "."],
            "cd /workspace && (git diff --binary _swegemma_baseline 2>/dev/null || git diff --binary HEAD)": [
                "git",
                "diff",
                "--binary",
                "_swegemma_baseline",
            ],
        }
        p = subprocess.run(
            commands[command],
            check=False,
            cwd=self.ws,
            timeout=timeout,
            capture_output=True,
            text=True,
        )
        return ExecutionResult(
            status="ok" if p.returncode == 0 else "error",
            exit_code=p.returncode,
            stdout=p.stdout,
            stderr=p.stderr,
        )


def probe_call_limit(workspace, limit):
    context = SwegemmaContext(
        docker_manager=LocalGitTransport(workspace),
        container_id="boundary",
        max_tool_calls=limit,
        max_time_minutes=5,
    )
    context.start_agent_session()
    read = context.create_tools()["read_file"]
    for _ in range(22):
        assert read(filepath="counter.py")["status"] == "ok"
    last = read(filepath="counter.py")
    assert context.remaining_time_seconds > 0
    if limit == 22:
        assert last["error_type"] == "BudgetExceeded" and context.tool_calls_used == 22
    else:
        assert last["status"] == "ok" and context.tool_calls_used == 23
    return last.get("error_type", last["status"])


async def replay_archive(label, data):
    t0 = time.perf_counter()
    with TemporaryDirectory() as t:
        root = Path(t)
        bundle = root / "bundle"
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            assert sorted(z.namelist()) == [
                "agent.yaml",
                "configs/sampling.yaml",
                "eval_config.yaml",
                "prompts/system.md",
            ]
            assert z.testzip() is None
            z.extractall(bundle)
        ws = root / "workspace"
        ws.mkdir()
        (ws / "counter.py").write_text(FIXTURE, encoding="utf8", newline="\n")
        for args in [
            ["init", "-q"],
            ["config", "core.autocrlf", "false"],
            ["add", "counter.py"],
            [
                "-c",
                "user.email=audit@localhost",
                "-c",
                "user.name=audit",
                "commit",
                "-qm",
                "baseline",
            ],
            ["tag", "_swegemma_baseline"],
        ]:
            run(["git", *args], ws)
        clean = root / "clean"
        run(["git", "clone", "-q", str(ws), str(clean)], root)
        models = ModelRegistry()
        models.register(ALIAS, Scripted(model=ALIAS))
        settings = yaml.safe_load((bundle / "eval_config.yaml").read_text())[
            "evaluation"
        ]
        limits, gen = build_submission_limits(max_loop_iterations=settings["max_turns"])
        cfg = EvalConfig(
            tasks_path=root / "fixture",
            snapshots_dir=root,
            results_dir=root,
            submission_dir=bundle,
            models=models,
            limits=limits,
            generation_constraints=gen,
            **settings,
        )
        context = SwegemmaContext(
            docker_manager=LocalGitTransport(ws),
            container_id="fixture",
            repo="example/fixture",
            budget=cfg.budget,
            harness=cfg.harness,
        )
        context.start_agent_session()
        agent = compile_submission(
            bundle,
            tool_registry=context.create_tools(),
            model_registry=models,
            limits=limits,
            generation_constraints=gen,
        )
        assert agent.instruction == (bundle / "prompts/system.md").read_text(
            encoding="utf8"
        )
        assert [x.__name__ for x in agent.tools] == [
            "run_command",
            "read_file",
            "edit_file",
            "write_file",
            "get_status",
            "submit_patch",
        ]
        print(f"{label} compiled", flush=True)
        runner = InMemoryRunner(agent=agent, app_name="audit")
        session = await runner.session_service.create_session(
            app_name="audit", user_id="fixture"
        )
        stream = runner.run_async(
            user_id="fixture",
            session_id=session.id,
            new_message=types.Content(
                role="user", parts=[types.Part(text="Make increment add one.")]
            ),
        )
        responses = []
        async for event in stream:
            for part in event.content.parts if event.content else []:
                if part.function_response:
                    rsp = part.function_response
                    assert rsp.response.get("status") == "ok", (rsp.name, rsp.response)
                    responses.append(rsp.name)
            if context.patch_submitted and responses[-1:] == ["submit_patch"]:
                break
        await stream.aclose()
        await runner.close()
        assert responses == [a[0] for a in ACTIONS], responses
        assert context.tool_calls_used == 3, context.tool_calls_used
        diff = context.submitted_patch
        assert diff.count("diff --git") == 1
        patch = root / "result.patch"
        patch.write_text(diff, encoding="utf8", newline="\n")
        (clean / "test_counter.py").write_text(
            "from counter import increment\ndef test_boundaries():\n    assert [increment(n) for n in (-1,0,4)] == [0,1,5]\n",
            encoding="utf8",
        )
        test_id = "test_counter.py::test_boundaries"
        report = root / "junit.xml"
        pytest = [
            sys.executable,
            "-B",
            "-m",
            "pytest",
            "-q",
            test_id,
            "--junitxml",
            str(report),
        ]
        red = await asyncio.to_thread(
            subprocess.run,
            pytest,
            cwd=clean,
            check=False,
            capture_output=True,
            text=True,
        )
        assert (
            red.returncode == 1
            and not _validate_junit_xml(report.read_text(), fail_to_pass=(test_id,))[0]
        ), red
        run(["git", "apply", "--check", str(patch)], clean)
        run(["git", "apply", str(patch)], clean)
        run(
            [
                sys.executable,
                "-B",
                "-c",
                "from counter import increment; assert [increment(n) for n in (-1,0,4)] == [0,1,5]",
            ],
            clean,
        )
        run(pytest, clean)
        assert _validate_junit_xml(report.read_text(), fail_to_pass=(test_id,)) == (
            True,
            None,
        )
        print(
            json.dumps(
                {
                    "boundary_call_23": probe_call_limit(
                        ws, settings["max_tool_calls"]
                    ),
                    "pytest_unpatched": "failed",
                    "pytest_patched": "passed",
                    "junit_checks": "passed",
                    "label": label,
                    "zip_sha": hashlib.sha256(data).hexdigest(),
                    "patch_sha": hashlib.sha256(diff.encode()).hexdigest(),
                    "patch_bytes": len(diff.encode()),
                    "charged_calls": context.tool_calls_used,
                    "scripted_responses": 5,
                    "elapsed_s": round(time.perf_counter() - t0, 3),
                }
            ),
            flush=True,
        )


async def main():
    root = Path(__file__).resolve().parents[1]
    with zipfile.ZipFile(root / "submission_15/backup_original.zip") as z:
        original = z.read("submission.zip")
    for label, data in [
        ("baseline", (root / "submission_8/submission.zip").read_bytes()),
        ("original", original),
        ("final", (root / "submission_15/submission.zip").read_bytes()),
    ]:
        expected_digest = {
            "baseline": "9303f266cb8c258da5cd1acd1c833e1d97357b1ad765bf6b75c1aa94822821a4",
            "original": "dcf45bc67239800ad28eb78b6574ecc1eaf9ac7d280fb13262c335fc7e7f2d46",
            "final": "507874ddba937d7383735afa868d3812c5eca91f79948a3f4e9244f138d9bbba",
        }
        if hashlib.sha256(data).hexdigest() != expected_digest[label]:
            raise ValueError(f"{label} archive differs from the audited release")
        await replay_archive(label, data)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run the smoke test with assertions enabled")
    asyncio.run(main())
