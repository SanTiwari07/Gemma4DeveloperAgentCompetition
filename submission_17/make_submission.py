"""Build the four-file archive and the standalone Kaggle packaging notebook."""

import inspect
import json
from pathlib import Path
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
FILES = ("agent.yaml", "configs/sampling.yaml", "eval_config.yaml", "prompts/system.md")


def write_archive(destination, members):
    """Write a complete ZIP before replacing the previous artifact."""
    with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
        pending = Path(directory) / "candidate.zip"
        with zipfile.ZipFile(pending, "w") as archive:
            for name, content in sorted(members.items()):
                entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                entry.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(entry, content.encode("utf-8"))
        with zipfile.ZipFile(pending) as archive:
            if archive.testzip() or sorted(archive.namelist()) != sorted(members):
                raise ValueError("Archive integrity check failed")
        pending.replace(destination)


def build(members=None, out_path=None):
    if members is None:
        members = load_members()
    destination = out_path or HERE / "submission.zip"
    write_archive(destination, members)
    return destination


def load_members():
    return {name: (HERE / "files" / name).read_text(encoding="utf-8") for name in FILES}


def sync_notebook(members):
    source = (
        "from pathlib import Path\nimport tempfile\nimport zipfile\n\n"
        + inspect.getsource(write_archive)
        + "\nfiles = " + json.dumps(members, indent=4, ensure_ascii=False)
        + '\nwrite_archive(Path("submission.zip"), files)\n'
    )
    notebook = {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
            "language_info": {"name": "python"},
        },
        "cells": [{
            "cell_type": "code", "id": "build-submission-17", "metadata": {},
            "execution_count": None, "outputs": [], "source": source.splitlines(keepends=True),
        }],
    }
    (HERE / "kaggle_notebook.ipynb").write_text(
        json.dumps(notebook, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    members = load_members()
    destination = build(members)
    sync_notebook(members)
    print(f"Wrote {destination.name} ({destination.stat().st_size:,} bytes) and kaggle_notebook.ipynb")
