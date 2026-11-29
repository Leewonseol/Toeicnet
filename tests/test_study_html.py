"""The study page reads vocabulary.csv as its only data source and carries no data or credentials itself."""

import ast
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "vocabulary/study.html"
CSV_PATH = ROOT / "vocabulary/vocabulary.csv"
BUILDER = ROOT / "scripts/simplify_vocabulary_csv.py"
WORKFLOW = ROOT / ".github/workflows/study-page.yml"


def builder_header():
    for node in ast.parse(BUILDER.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "HEADER" for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("HEADER not found in simplify_vocabulary_csv.py")


class StudyPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = PAGE.read_text(encoding="utf-8")

    def test_page_reads_the_builder_columns(self):
        match = re.search(r"const HEADER = (\[[^\]]*\]);", self.html)
        self.assertIsNotNone(match)
        self.assertEqual(json.loads(match.group(1)), builder_header())
        self.assertIn('fetch("vocabulary.csv"', self.html)

    def test_page_offers_only_the_study_fields(self):
        scopes = re.search(r"const SCOPES = (.*);", self.html).group(1)
        related = json.loads(re.search(r"const RELATED = (\[[^\]]*\]);", self.html).group(1))
        self.assertEqual(related, ["접두사", "접미사", "파생어", "동의어"])
        self.assertIn('[["hw", "영어 표제어"], ["ko", "한국어 뜻"]]', scopes)
        options = re.findall(r'<option value="([^"]+)">', re.search(r'<select id="sDir">(.*?)</select>', self.html, re.S).group(1))
        self.assertEqual(options, ["en-ko", "ko-en", "prefix", "suffix", "deriv", "syn", "mix"])
        for removed in ("합성어", "어근", "공통 어원", "유의어", "사용 용법", "관련어 전체", "전체 항목"):
            self.assertNotIn(removed, self.html)

    def test_page_keeps_data_and_credentials_out(self):
        self.assertLess(len(self.html.encode("utf-8")), 120_000)
        for marker in ("ghp_", "github_pat_", "gho_", "Authorization", "access_token", "?token=",
                       "api.github.com", "raw.githubusercontent.com", "<script src", "@import"):
            self.assertNotIn(marker, self.html)
        csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', self.html)
        self.assertIsNotNone(csp)
        self.assertIn("default-src 'none'", csp.group(1))
        self.assertIn("connect-src 'self'", csp.group(1))
        self.assertNotIn("innerHTML", self.html)

    @unittest.skipUnless(CSV_PATH.exists(), "vocabulary.csv not present")
    def test_page_embeds_no_textbook_meanings(self):
        with CSV_PATH.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        leaked = [r["뜻"] for r in rows if len(r["뜻"]) >= 6 and r["뜻"] in self.html]
        self.assertEqual(leaked, [])

    def test_repository_keeps_the_unreleased_tables_out(self):
        """vocabulary_full.csv and the relation review stay out of git; headwords.csv carries no gloss column."""
        import subprocess
        try:
            tracked = subprocess.check_output(["git", "ls-files", "vocabulary"], cwd=ROOT, text=True).split("\n")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("not a git checkout")
        self.assertNotIn("vocabulary/internal/vocabulary_full.csv", tracked)
        self.assertNotIn("vocabulary/internal/study_relation_review.csv", tracked)
        for name in (n for n in tracked if n.endswith("/headwords.csv")):
            with (ROOT / name).open(encoding="utf-8", newline="") as stream:
                self.assertNotIn("korean_textbook", next(csv.reader(stream)), name)

    def test_workflow_publishes_the_page_with_the_csv(self):
        """Each copy of the page has vocabulary.csv in its folder; nothing else from the repository is published."""
        lines = WORKFLOW.read_text(encoding="utf-8").splitlines()
        text = "\n".join(line for line in lines if not line.lstrip().startswith("#"))
        copies = re.findall(r"^\s*cp\s+(\S+)\s+(\S+)\s*$", text, re.M)
        self.assertEqual(copies, [("vocabulary/study.html", "_site/index.html"),
                                  ("vocabulary/vocabulary.csv", "_site/vocabulary.csv"),
                                  ("vocabulary/study.html", "_site/vocabulary/study.html"),
                                  ("vocabulary/vocabulary.csv", "_site/vocabulary/vocabulary.csv")])
        self.assertIn("path: _site", text)
        self.assertNotRegex(text, r"vocabulary/\*|internal|cp -r|rsync")


if __name__ == "__main__":
    unittest.main()
