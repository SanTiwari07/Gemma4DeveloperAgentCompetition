"""Verify the release ZIP in place and replay both packagers in temporary directories."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

import yaml


HERE = Path(__file__).resolve().parent
MANIFEST = {"agent.yaml", "configs/sampling.yaml", "eval_config.yaml", "prompts/system.md"}
MODEL = "gemma-4-31b-it-qat-w4a16-ct"
TOOLS = ["run_command", "read_file", "edit_file", "write_file", "get_status", "submit_patch"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


PROMPT_SHA256 = "698b343165f9c7c75965a4c075b39b999c9d642c6cebcf3bad0228b14f17f87a"


def verify_archive(path):
    with zipfile.ZipFile(path) as archive:
        require(sorted(archive.namelist()) == sorted(MANIFEST), "Unexpected, duplicate or missing member")
        require(sum(entry.file_size for entry in archive.infolist()) < 3 * 1024**3, "Unpacked size exceeds limit")
        for entry in archive.infolist():
            require(entry.create_system == 3 and (entry.external_attr >> 16) == 0o100644,
                    f"Unexpected archive metadata on {entry.filename}")
            expected = (HERE / "files" / entry.filename).read_text(encoding="utf-8")
            require(archive.read(entry) == expected.encode("utf-8"), f"Source mismatch: {entry.filename}")
        require(archive.testzip() is None, "Invalid member CRC")
        require(hashlib.sha256(archive.read("prompts/system.md")).hexdigest() == PROMPT_SHA256,
                "Prompt differs from the reviewed release")
        # These two fixed references are the complete include graph for this release.
        class ReleaseLoader(yaml.SafeLoader):
            pass

        def include(loader, node):
            name = loader.construct_scalar(node)
            require(name in {"configs/sampling.yaml", "prompts/system.md"}, f"Unknown include: {name}")
            data = archive.read(name).decode("utf-8")
            return yaml.safe_load(data) if name.endswith(".yaml") else data

        ReleaseLoader.add_constructor("!include", include)
        agent = yaml.load(archive.read("agent.yaml"), Loader=ReleaseLoader)
        require(agent == {
            "name": "swe_agent", "model": MODEL, "tools": TOOLS,
            "instruction": archive.read("prompts/system.md").decode("utf-8"),
            "generate_content_config": {
                "temperature": 0.2, "top_p": 0.95, "max_output_tokens": 8192,
                "thinking_config": {"thinking_budget": 4096, "include_thoughts": True},
            },
        }, "Agent or generation settings differ from the reviewed release")
        require(yaml.safe_load(archive.read("eval_config.yaml")) == {"evaluation": {
            "timeout_seconds": 180, "max_tool_calls": 28, "max_time_minutes": 8, "max_turns": 80,
        }}, "Evaluation settings differ from the reviewed release")


def replay_packagers(path):
    expected = path.read_bytes()
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        shutil.copytree(HERE / "files", tmp / "files")
        shutil.copyfile(HERE / "make_submission.py", tmp / "make_submission.py")
        subprocess.run([sys.executable, "-B", "make_submission.py"], cwd=tmp, check=True, capture_output=True)
        require((tmp / "submission.zip").read_bytes() == expected, "Local rebuild differs")
        notebook_name = "kaggle_notebook.ipynb"
        expected_nb = json.loads((tmp / notebook_name).read_text(encoding="utf-8"))
        notebook = json.loads((HERE / notebook_name).read_text(encoding="utf-8"))
        require(notebook == expected_nb, "Shipped notebook differs from the packager output")
        work = tmp / "notebook"
        work.mkdir()
        script = work / "cell.py"
        script.write_text("".join(notebook["cells"][0]["source"]), encoding="utf-8")
        subprocess.run([sys.executable, "-B", script.name], cwd=work, check=True, capture_output=True)
        require((work / "submission.zip").read_bytes() == expected, "Notebook rebuild differs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path, default=HERE / "submission.zip")
    path = parser.parse_args().archive
    verify_archive(path)
    replay_packagers(path)
    print(f"PASS  {path.stat().st_size:,} bytes  SHA-256 {hashlib.sha256(path.read_bytes()).hexdigest()}")
