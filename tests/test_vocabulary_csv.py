"""The study CSV keeps the agreed 9 columns, every headword, Excel-safe encoding and `word — meaning` cells."""

import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "vocabulary/vocabulary.csv"
FULL = ROOT / "vocabulary/internal/vocabulary_full.csv"
REVIEW = ROOT / "vocabulary/internal/study_relation_review.csv"
HEADER = ["DAY", "구분", "영어 표제어", "품사", "뜻", "접두사", "접미사", "파생어", "동의어"]
FULL_HEADER = ["DAY", "구분", "표제어", "품사", "뜻", "파생어", "합성어", "접두사", "접미사", "어근", "공통 어원", "동의어", "유의어", "사용 용법"]
WITH_MEANING = ("파생어", "동의어")
BANNED = re.compile(r"kaikki:|oewn-|anki_|item_id|logdice|pmi|\[\s*['\"]|\{['\"]|english_grade|pdf_status", re.I)


def built():
    """The study CSV and its sources hold textbook glosses and are kept out of the public repository;
    a checkout without them (or with the earlier 14-column file) skips these data tests."""
    if not (PATH.exists() and FULL.exists() and REVIEW.exists()):
        return False
    with PATH.open(encoding="utf-8-sig", newline="") as h:
        return next(csv.reader(h)) == HEADER


@unittest.skipUnless(built(), "study vocabulary.csv, vocabulary_full.csv and study_relation_review.csv not present")
class VocabularyCsvTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = PATH.read_bytes()
        cls.rows = list(csv.DictReader(PATH.open(encoding="utf-8-sig", newline="")))

    def test_excel_safe_header_and_rows(self):
        self.assertTrue(self.raw.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(list(self.rows[0].keys()), HEADER)
        self.assertGreater(len(self.rows), 5000)
        self.assertEqual(len({r["영어 표제어"].casefold() for r in self.rows}), len(self.rows))

    def test_every_related_word_has_a_meaning(self):
        for r in self.rows:
            self.assertTrue(r["뜻"].strip(), r["영어 표제어"])
            for col in WITH_MEANING:
                for line in filter(None, r[col].split("\n")):
                    self.assertRegex(line, r"^.+ — \S", f"{r['영어 표제어']} / {col}: {line}")
                    self.assertNotIn("교재 표기 동의어", line)
            for col in ("접두사", "접미사"):
                for line in filter(None, r[col].split("\n")):
                    self.assertRegex(line, r"^(\S+ : \S|\()", f"{r['영어 표제어']} / {col}: {line}")
            for line in filter(None, r["접미사"].split("\n")):
                if not line.startswith("("):
                    self.assertIn("(기능: ", line, r["영어 표제어"])

    def test_no_internal_metadata(self):
        for r in self.rows:
            for col, value in r.items():
                self.assertIsNone(BANNED.search(value), f"{r['영어 표제어']} / {col}: {value[:80]}")

    def test_all_headwords_kept_from_the_full_table(self):
        full = list(csv.DictReader(FULL.open(encoding="utf-8-sig", newline="")))
        self.assertEqual(list(full[0].keys()), FULL_HEADER)
        self.assertEqual([r["표제어"] for r in full], [r["영어 표제어"] for r in self.rows])
        for a, b in zip(full, self.rows):
            self.assertEqual((a["DAY"], a["구분"], a["품사"], a["뜻"]), (b["DAY"], b["구분"], b["품사"], b["뜻"]))

    def test_study_relations_are_a_reviewed_subset(self):
        full = {r["표제어"]: r for r in csv.DictReader(FULL.open(encoding="utf-8-sig", newline=""))}
        review = list(csv.DictReader(REVIEW.open(encoding="utf-8-sig", newline="")))
        excluded_morph = {r["표제어"] for r in review if r["관계"] == "형태 분석" and r["판정"] == "제외"}
        excluded_syn = {(r["표제어"], r["대상"]) for r in review if r["관계"] == "동의어" and r["판정"] == "제외"}
        for r in self.rows:
            w = r["영어 표제어"]
            if w in excluded_morph:
                self.assertEqual((r["접두사"], r["접미사"]), ("", ""), w)
            self.assertTrue(set(filter(None, r["파생어"].split("\n"))) <= set(full[w]["파생어"].split("\n")), w)
            for line in filter(None, r["동의어"].split("\n")):
                self.assertNotIn((w, line.split(" — ")[0]), excluded_syn)
                self.assertIn(line.split(" — ")[0], {l.split(" — ")[0] for l in full[w]["동의어"].split("\n")}, w)


if __name__ == "__main__":
    unittest.main()
