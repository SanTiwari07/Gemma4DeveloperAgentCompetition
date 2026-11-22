"""Build submission_12/submission.zip and keep kaggle_notebook.ipynb synchronized."""

import json
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
FILES_DIR = HERE / "files"
OUT = HERE / "submission.zip"

REQUIRED_FILES = [
    "agent.yaml",
    "eval_config.yaml",
    "configs/sampling.yaml",
    "prompts/system.md",
]


def load_normalized_files(files_dir: Path = FILES_DIR) -> dict[str, str]:
    """Read and LF-normalize all submission files."""
    return {
        rel: (files_dir / rel).read_text(encoding="utf-8").replace("\r\n", "\n")
        for rel in REQUIRED_FILES
    }


def build(out_path: Path = OUT) -> Path:
    """Build deterministic submission.zip with 0o100644 permissions and LF line endings."""
    files = load_normalized_files()
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arcname, content in sorted(files.items()):
            info = zipfile.ZipInfo(arcname, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            zf.writestr(info, content.encode("utf-8"))

    with zipfile.ZipFile(out_path, "r") as zf:
        names = set(zf.namelist())
        assert "agent.yaml" in names, "agent.yaml missing at zip root"
        assert names == set(files), f"zip contents mismatch: {names}"
        prompt_text = zf.read("prompts/system.md").decode("utf-8")
        assert "{" not in prompt_text and "}" not in prompt_text, "ADK template braces found in system.md"
        assert prompt_text.count("PYTHONPATH=/workspace:/workspace/src") == 5, (
            "Expected consistent PYTHONPATH=/workspace:/workspace/src across all test & python3 -c rules"
        )
    print(f"Wrote {out_path} ({out_path.stat().st_size} bytes, {len(files)} files)")
    return out_path


def sync_notebook(notebook_path: Path | None = None) -> Path:
    """Generate single-cell kaggle_notebook.ipynb embedding exact normalized files."""
    target = notebook_path or (HERE / "kaggle_notebook.ipynb")
    files = load_normalized_files()
    cell_src = (
        '"""Build submission.zip for Kaggle Gemma 4 Developer Agent (Submission 12)."""\n\n'
        "from pathlib import Path\n"
        "import zipfile\n\n"
        'OUT = Path("submission.zip")\n\n'
        f"FILES = {json.dumps(files, indent=4, ensure_ascii=False)}\n\n"
        "with zipfile.ZipFile(OUT, 'w', compression=zipfile.ZIP_DEFLATED) as zf:\n"
        "    for arcname, content in sorted(FILES.items()):\n"
        "        info = zipfile.ZipInfo(arcname, date_time=(1980, 1, 1, 0, 0, 0))\n"
        "        info.compress_type = zipfile.ZIP_DEFLATED\n"
        "        info.external_attr = 0o100644 << 16\n"
        "        zf.writestr(info, content.encode('utf-8'))\n"
        "print(f'Wrote {OUT} ({OUT.stat().st_size} bytes)')\n"
    )
    nb = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
            "language_info": {"name": "python"},
        },
        "cells": [
            {
                "cell_type": "code",
                "id": "build-submission-12",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": [line + "\n" for line in cell_src.splitlines()],
            }
        ],
    }
    target.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return target


if __name__ == "__main__":
    build()
    sync_notebook()
