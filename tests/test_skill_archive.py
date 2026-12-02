"""Checks for the skill-only release zip built by scripts/build_archive.py."""
import io
import re
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_archive  # noqa: E402

SKILL_NAME = "spss-simulator"
SKILL_DIR = ROOT
# Folders whose every file belongs in the skill zip.
REQUIRED_FOLDERS = ("protocols", "references", "scripts", "templates")
BUILD_KWARGS = {}


class SkillArchiveTests(unittest.TestCase):
    def build(self):
        return build_archive.build_archive_bytes(ROOT, **BUILD_KWARGS)

    def names(self):
        payload, _ = self.build()
        with ZipFile(io.BytesIO(payload)) as archive:
            self.assertIsNone(archive.testzip())
            return archive.namelist()

    def test_archive_is_reproducible(self):
        self.assertEqual(self.build(), self.build())

    def test_archive_is_one_folder_named_after_the_skill(self):
        names = self.names()
        self.assertEqual(names[0], f"{SKILL_NAME}/")
        self.assertIn(f"{SKILL_NAME}/SKILL.md", names)
        self.assertTrue(all(name.startswith(f"{SKILL_NAME}/") for name in names))

    def test_archive_holds_no_tests_ci_or_repo_metadata(self):
        for name in self.names():
            parts = name.split("/")[1:]
            with self.subTest(name=name):
                self.assertFalse({"tests", ".github", ".git", "__pycache__"} & set(parts))
                self.assertNotIn(parts[-1], {"CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "skill-manifest.txt", "release-manifest.txt"})

    def test_files_named_in_skill_md_are_included(self):
        names = set(self.names())
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        referenced = set(re.findall(r"(?:protocols|references|scripts|templates)/[A-Za-z0-9_./-]+\.[a-z]+", text))
        self.assertTrue(referenced)
        for path in referenced:
            with self.subTest(path=path):
                self.assertIn(f"{SKILL_NAME}/{path}", names)

    def test_every_file_in_the_skill_folders_is_listed(self):
        names = set(self.names())
        for folder in REQUIRED_FOLDERS:
            for path in sorted((SKILL_DIR / folder).rglob("*")):
                if not path.is_file() or "__pycache__" in path.parts or path.suffix in {".pyc", ".pyo"}:
                    continue
                relative = path.relative_to(SKILL_DIR).as_posix()
                if relative in {"scripts/build_archive.py"}:
                    continue
                with self.subTest(path=relative):
                    self.assertIn(f"{SKILL_NAME}/{relative}", names, "add it to skill-manifest.txt")


if __name__ == "__main__":
    unittest.main()
