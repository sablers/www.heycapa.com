"""Portable, offline regressions for the generated-site checker."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent


class BuildCheckTests(unittest.TestCase):
    def check(self, root, expected):
        result = subprocess.run([sys.executable, "-B", "tools/build.py", "--check"],
                                cwd=root, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, expected, result.stderr)

    def test_generated_paths_and_stale_content(self):
        self.check(ROOT, True)
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp)
            shutil.copytree(ROOT / "tools", fixture / "tools", ignore=shutil.ignore_patterns("__pycache__"))
            for source in (ROOT / "site").rglob("*"):
                if source.is_file() and "assets" not in source.relative_to(ROOT / "site").parts and source.suffix != ".mp4":
                    dest = fixture / source.relative_to(ROOT)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, dest)
            for name in ("terms/index.html", ".well-known/apple-app-site-association", ".well-known/assetlinks.json"):
                with self.subTest(name=name):
                    path = fixture / "site" / name
                    if name == ".well-known/assetlinks.json" and not path.exists():
                        continue
                    previous = path.read_bytes()
                    path.unlink()
                    self.check(fixture, False)
                    path.write_bytes(previous)
            for name, replace in (
                ("ko/terms/index.html", lambda b: b + b"\n"),
                ("sitemap.xml", lambda b: b.replace(b"<lastmod>", b"<lastmod>invalid-", 1)),
            ):
                with self.subTest(name=name):
                    path = fixture / "site" / name
                    previous = path.read_bytes()
                    path.write_bytes(replace(previous))
                    self.check(fixture, False)
                    path.write_bytes(previous)
            self.check(fixture, True)


if __name__ == "__main__":
    unittest.main()
