"""Offline regression checks for release integrity, Python imports and patch validation."""

from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile


HERE = Path(__file__).resolve().parent


def python(cwd, *args, env=None):
    return subprocess.run(
        [sys.executable, "-B", *args], cwd=cwd, env=env, text=True, capture_output=True
    )


class ReleaseMechanics(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name)

    def test_archive_is_inspected_without_repair(self):
        candidate = self.tmp / "candidate.zip"
        shutil.copyfile(HERE / "submission.zip", candidate)
        with zipfile.ZipFile(candidate, "a") as archive:
            archive.writestr("unexpected.txt", "synthetic extra member")
        before = candidate.read_bytes()
        result = python(self.tmp, "-O", str(HERE / "verify_submission.py"), str(candidate))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unexpected, duplicate or missing member", result.stderr)
        self.assertEqual(candidate.read_bytes(), before)

    def test_checkout_and_inherited_dependency_path(self):
        ws = self.tmp / "workspace"
        src = ws / "src"
        deps = self.tmp / "installed"
        src.mkdir(parents=True)
        deps.mkdir()
        (deps / "support_fixture.py").write_text("VALUE = 7\n")
        (deps / "release_fixture.py").write_text("VALUE = 1\n")
        (src / "release_fixture.py").write_text("from support_fixture import VALUE\n")
        (ws / "flat_fixture.py").write_text("VALUE = 3\n")
        code = "import release_fixture, flat_fixture; assert (release_fixture.VALUE, flat_fixture.VALUE) == (7, 3)"
        for paths, expected in [([deps], 1), ([ws, src], 1), ([ws, src, deps], 0)]:
            with self.subTest(paths=paths):
                env = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, paths)))
                self.assertEqual(python(self.tmp, "-c", code, env=env).returncode, expected)

    def test_compile_does_not_detect_wrong_sibling(self):
        module = self.tmp / "limits.py"
        body = "class Soft:\n    limit = 1\n\nclass Hard:\n    limit = 1\n"
        self.assertEqual(body.count("    limit = 1"), 2)
        code = "from limits import Soft, Hard; assert Soft.limit == 1 and Hard.limit == 2"
        for target, expected in [("Soft", 1), ("Hard", 0)]:
            with self.subTest(target=target):
                old = f"class {target}:\n    limit = 1"
                self.assertEqual(body.count(old), 1)
                module.write_text(body.replace(old, old[:-1] + "2"))
                # Isolate bytecode for each variant; both sources have the same length.
                env = dict(os.environ, PYTHONPYCACHEPREFIX=str(self.tmp / target))
                self.assertEqual(python(self.tmp, "-m", "py_compile", "limits.py", env=env).returncode, 0)
                self.assertEqual(python(self.tmp, "-c", code, env=env).returncode, expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
