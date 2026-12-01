"""Check ten successive rebuilds of the frozen upload against an official scripted patch replay."""
import asyncio
import hashlib
import io
import json
import runpy
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from make_submission import build, load_members


async def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    replay = runpy.run_path(str(ROOT.parent / "submission_15" / "test_harness_smoke.py"))["replay_archive"]
    expected = (ROOT / "submission.zip").read_bytes()
    members = load_members()
    notebook = json.loads((ROOT / "kaggle_notebook.ipynb").read_text(encoding="utf-8"))
    import subprocess
    with TemporaryDirectory() as directory:
        scratch = Path(directory)
        subprocess.run([sys.executable, "-c", "".join(notebook["cells"][0]["source"])], cwd=scratch, check=True)
        current = (scratch / "submission.zip").read_bytes()
        for index in range(1, 11):
            assert current == expected
            with zipfile.ZipFile(io.BytesIO(current)) as archive:
                assert archive.testzip() is None
                payload = {name: archive.read(name).decode() for name in archive.namelist()}
                assert payload == members
                assert yaml.safe_load(payload["eval_config.yaml"])["evaluation"] == dict(
                    max_time_minutes=5, max_tool_calls=28, timeout_seconds=90, max_turns=80
                )
                assert yaml.safe_load(payload["configs/sampling.yaml"])["thinking_config"]["thinking_budget"] == 2048
            await replay(f"submission17-pass-{index:02d}", current)
            current = build(payload, scratch / "rebuilt.zip").read_bytes()
        assert current == expected
    print("10/10 release replays passed", hashlib.sha256(expected).hexdigest())


if __name__ == "__main__":
    asyncio.run(main())
