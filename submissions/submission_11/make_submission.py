"""Build submission_11/submission.zip — Zero-Bug Surgical Upgrade over 0.20 Best Score (Target 0.23–0.24)."""

from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
FILES_DIR = HERE / "files"
OUT = HERE / "submission.zip"


def build(out_path: Path = OUT) -> Path:
    files = {
        "agent.yaml": (FILES_DIR / "agent.yaml").read_text(encoding="utf-8").replace("\r\n", "\n"),
        "eval_config.yaml": (FILES_DIR / "eval_config.yaml").read_text(encoding="utf-8").replace("\r\n", "\n"),
        "configs/sampling.yaml": (FILES_DIR / "configs" / "sampling.yaml").read_text(encoding="utf-8").replace("\r\n", "\n"),
        "prompts/system.md": (FILES_DIR / "prompts" / "system.md").read_text(encoding="utf-8").replace("\r\n", "\n"),
    }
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
        assert "PYTHONPATH=/workspace:/workspace/src" in prompt_text, "Missing dual-layout PYTHONPATH"
        assert "git add -N -f" not in prompt_text, "Must not contain git add -N -f (.git/info/exclude bypass risk)"
        assert "IGNORE IT and proceed to submit" not in prompt_text, "Must not skip verification on missing plugins"
    print(f"Wrote {out_path} ({out_path.stat().st_size} bytes, {len(files)} files)")
    return out_path


if __name__ == "__main__":
    build()
