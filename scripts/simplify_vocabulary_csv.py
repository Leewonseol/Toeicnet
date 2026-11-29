"""Write the study file vocabulary/vocabulary.csv: headword, meaning, prefix, suffix, derivatives, synonyms.

Input: vocabulary/internal/vocabulary_full.csv (all analysis columns, built by
build_vocabulary_csv.py), vocabulary/internal/study_relation_review.csv (review_study_relations.py)
and the derivation records in vocabulary/internal/days/*/derivations.csv.
Nothing is deleted: the columns left out of the study file (합성어, 어근, 공통 어원, 유의어, 사용 용법)
stay in vocabulary_full.csv, and every excluded relation stays in the review file with its reason.

- 접두사, 접미사: only analyses kept by the review. A prefix line gives the prefix and its meaning;
  a suffix line gives the suffix, its meaning and its function (the part of speech it forms, chosen
  from the word's parts of speech in OEWN or Wiktionary). The last line shows the analysis.
- 파생어: a derivative is kept only when every derivation record that links the two words is kept.
- 동의어: synonyms of another sense are dropped; textbook (=) synonyms get a meaning.
"""

import csv
import glob
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FULL = ROOT / "vocabulary/internal/vocabulary_full.csv"
REVIEW = ROOT / "vocabulary/internal/study_relation_review.csv"
OUT = ROOT / "vocabulary/vocabulary.csv"
HEADER = ["DAY", "구분", "영어 표제어", "품사", "뜻", "접두사", "접미사", "파생어", "동의어"]
FROM_FULL = {"DAY": "DAY", "구분": "구분", "영어 표제어": "표제어", "품사": "품사", "뜻": "뜻"}

PREFIX = {
    "re-": "다시", "pre-": "미리, 앞서", "un-": "부정(~않은), 반대 동작", "in-": "부정(~않은)", "im-": "부정(~않은)",
    "il-": "부정(~않은)", "ir-": "부정(~않은)", "dis-": "부정, 반대, 분리", "mis-": "잘못", "over-": "지나치게; 위에, 넘어",
    "under-": "부족하게; 아래에", "inter-": "서로, 사이에", "down-": "아래로, 줄여", "up-": "위로", "out-": "밖으로; ~보다 더",
    "co-": "함께", "non-": "~이 아닌", "sub-": "아래, 하위", "super-": "위, 초과", "trans-": "가로질러, 옮겨",
    "anti-": "반대, 대항", "self-": "스스로, 자기", "multi-": "여러",
}
N, V, A, R = "명사", "동사", "형용사", "부사"
# suffix -> [(part of speech formed, meaning, function)]; the first entry is the default.
SUFFIX = {
    "-ment": [(N, "행위·결과·상태", "동사에 붙어 명사를 만듦")],
    "-ion": [(N, "행위·과정·결과", "동사에 붙어 명사를 만듦")],
    "-tion": [(N, "행위·과정·결과", "동사에 붙어 명사를 만듦")],
    "-ation": [(N, "행위·과정·결과", "동사에 붙어 명사를 만듦")],
    "-er": [(N, "~하는 사람·것", "명사를 만듦"), (V, "반복·강조", "동사를 만듦"), (A, "~에 관한", "형용사를 만듦")],
    "-or": [(N, "~하는 사람·것", "명사를 만듦")],
    "-ee": [(N, "~을 받는 사람·대상", "명사를 만듦")],
    "-ist": [(N, "~하는 사람, 전문가", "명사를 만듦")],
    # -ly is chosen by the base: adjective + -ly is an adverb (neat → neatly), noun + -ly an
    # adjective or adverb (friend → friendly, day → daily, name → namely).
    "-ly": [(R, "~하게, ~한 방식으로", "형용사에 붙어 부사를 만듦"), (A, "~다운, ~마다", "명사에 붙어 형용사·부사를 만듦")],
    "-ness": [(N, "성질·상태", "형용사에 붙어 명사를 만듦")],
    "-ity": [(N, "성질·상태", "형용사에 붙어 명사를 만듦")],
    "-able": [(A, "~할 수 있는, ~할 만한", "형용사를 만듦")],
    "-ible": [(A, "~할 수 있는, ~할 만한", "형용사를 만듦")],
    "-al": [(A, "~의, ~에 관한", "명사에 붙어 형용사를 만듦"), (N, "~하는 행위", "동사에 붙어 명사를 만듦")],
    "-ic": [(A, "~의, ~적인", "형용사를 만듦")],
    "-ive": [(A, "~하는 성질의", "형용사를 만듦"), (N, "~하는 것", "명사를 만듦")],
    "-ful": [(A, "~이 가득한, ~을 지닌", "명사에 붙어 형용사를 만듦")],
    "-less": [(A, "~이 없는", "명사에 붙어 형용사를 만듦")],
    "-ize": [(V, "~화하다, ~하게 하다", "동사를 만듦")],
    "-ise": [(V, "~화하다, ~하게 하다", "동사를 만듦")],
    "-ify": [(V, "~하게 하다", "동사를 만듦")],
    "-en": [(V, "~하게 하다, ~해지다", "동사를 만듦")],
    "-ing": [(N, "행위·과정·결과물", "동사에 붙어 명사를 만듦"), (A, "~하는, ~하게 하는", "동사에 붙어 형용사를 만듦(현재분사형)"),
             ("전치사", "~에 관하여 등", "동사형이 전치사로 쓰임")],
    "-ed": [(A, "~된, ~을 지닌", "형용사를 만듦(과거분사형)")],
    "-ant": [(A, "~하는", "형용사를 만듦"), (N, "~하는 사람·것", "명사를 만듦")],
    "-ent": [(A, "~하는", "형용사를 만듦"), (N, "~하는 사람·것", "명사를 만듦")],
    "-ance": [(N, "행위·상태·성질", "명사를 만듦")],
    "-ence": [(N, "행위·상태·성질", "명사를 만듦")],
    "-ship": [(N, "신분·관계·자격·능력", "명사를 만듦")],
    "-hood": [(N, "상태·시기·집단", "명사를 만듦")],
    "-age": [(N, "행위·결과·요금·집합", "명사를 만듦")],
    "-ure": [(N, "행위·결과", "동사에 붙어 명사를 만듦")],
    "-ery": [(N, "장소·행위·집합·제품류", "명사를 만듦")],
    "-ary": [(A, "~에 관한", "형용사를 만듦"), (N, "~하는 사람·곳·것", "명사를 만듦")],
    "-y": [(A, "~의 성질이 있는, ~이 많은", "명사에 붙어 형용사를 만듦"), (N, "행위·상태·장소·집합", "명사를 만듦")],
    "-ous": [(A, "~이 많은, ~의 성질의", "명사에 붙어 형용사를 만듦")],
    "-ish": [(A, "~스러운, 약간 ~한", "형용사를 만듦")],
    "-free": [(A, "~이 없는", "명사에 붙어 형용사를 만듦")],
    "-wise": [(R, "~의 방식으로, ~에 관해", "부사를 만듦")],
    "-ward": [(R, "~쪽으로", "부사·형용사를 만듦")],
    "-like": [(A, "~ 같은", "형용사를 만듦")],
    "-ism": [(N, "주의, 행위", "명사를 만듦")],
}
LY_ADJECTIVE = {"likely"}  # adjective + -ly forming an adjective (like → likely 'probable')
CELL_RE = re.compile(r"^.+ — \S")
AFFIX_RE = re.compile(r"^\S+ : \S")


def key(word):
    return word.strip().lower()


def affix_cells(segs, sense, out_pos, base_pos, word=""):
    """Prefix and suffix cells for one kept analysis."""
    prefixes, suffixes = [], []
    pos = [p.strip() for p in out_pos.split(",") if p.strip()]
    last_base = [p.strip() for p in base_pos.split(" / ")[-1].split(",") if p.strip()] if base_pos else []
    for s in segs:
        if s.endswith("-"):
            if s not in PREFIX:
                raise SystemExit(f"no gloss for prefix {s}")
            prefixes.append(f"{s} : {sense or PREFIX[s]}")
        elif s.startswith("-"):
            if s not in SUFFIX:
                raise SystemExit(f"no gloss for suffix {s}")
            options = SUFFIX[s]
            if s == "-ly" and word in LY_ADJECTIVE:
                hits = [(A, "~다운, ~ 같은", "형용사를 만듦")]
            elif s == "-ly":
                hits = options[:1] if (A in last_base or not last_base) else options[1:]
            else:
                hits = [o for o in options if o[0] in pos] or options[:1]
            meaning = " / ".join(dict.fromkeys(o[1] for o in hits))
            function = " / ".join(dict.fromkeys(o[2] for o in hits))
            suffixes.append(f"{s} : {meaning} (기능: {function})")
    bases = [s for s in segs if not (s.startswith("-") or s.endswith("-"))]
    if bases and (prefixes or suffixes):
        (suffixes if suffixes else prefixes).append(f"({' + '.join(segs)})")
    return prefixes, suffixes


def main():
    full = list(csv.DictReader(FULL.open(encoding="utf-8-sig", newline="")))
    review = list(csv.DictReader(REVIEW.open(encoding="utf-8-sig", newline="")))
    morph = {key(r["표제어"]): r for r in review if r["관계"] == "형태 분석"}
    syn = {(key(r["표제어"]), r["대상"]): r for r in review if r["관계"] == "동의어"}

    # Derivation records (bases) that link derivative families, and whether the review kept them.
    base = {}
    for f in sorted(glob.glob(str(ROOT / "vocabulary/internal/days/*/derivations.csv"))):
        for d in csv.DictReader(open(f, encoding="utf-8-sig", newline="")):
            if d["formation_type"] != "compound" and d["bases"]:
                base.setdefault(key(d["headword"]), key(re.sub("#.*", "", d["bases"].split(";")[0])))
    ok = lambda w: w not in morph or morph[w]["판정"] != "제외"

    def derivative_kept(w, x):
        paths = []
        if base.get(w) == x:
            paths.append([w])
        if base.get(x) == w:
            paths.append([x])
        if base.get(w) and base.get(w) == base.get(x):
            paths.append([w, x])
        return any(all(ok(v) for v in p) for p in paths)

    out, stats = [], Counter()
    for r in full:
        w = key(r["표제어"])
        row = {h: r[FROM_FULL[h]] for h in FROM_FULL}
        m = morph.get(w)
        if m and m["판정"] != "제외":
            prefixes, suffixes = affix_cells(m["대상"].split(" + "), m["뜻"], m["출력 품사"], m["어기 품사"], w)
        else:
            prefixes, suffixes = [], []
            if m:
                stats["affix analyses excluded"] += 1
        if (r["접두사"] or r["접미사"]) and not m:
            raise SystemExit(f"affix analysis without review: {r['표제어']}")
        row["접두사"], row["접미사"] = "\n".join(prefixes), "\n".join(suffixes)

        deriv = []
        for line in filter(None, r["파생어"].split("\n")):
            if derivative_kept(w, key(line.split(" — ")[0])):
                deriv.append(line)
            else:
                stats["derivatives excluded"] += 1
        row["파생어"] = "\n".join(deriv)

        syns = []
        for line in filter(None, r["동의어"].split("\n")):
            s, meaning = line.split(" — ", 1)
            d = syn.get((w, s))
            if d and d["판정"] == "제외":
                stats["synonyms excluded"] += 1
                continue
            if d and d["판정"] == "정정":
                meaning = d["뜻"]
                stats["synonym meanings added"] += 1
            syns.append(f"{s} — {meaning}")
        row["동의어"] = "\n".join(dict.fromkeys(syns))
        out.append(row)

    problems = []
    for row in out:
        for col in ("파생어", "동의어"):
            problems += [(row["영어 표제어"], col, l) for l in filter(None, row[col].split("\n")) if not CELL_RE.match(l)]
            problems += [(row["영어 표제어"], col, l) for l in filter(None, row[col].split("\n")) if "교재 표기 동의어" in l]
        for col in ("접두사", "접미사"):
            problems += [(row["영어 표제어"], col, l) for l in filter(None, row[col].split("\n"))
                         if not (AFFIX_RE.match(l) or l.startswith("("))]
    if problems:
        raise SystemExit(f"{len(problems)} cells without a meaning, e.g. {problems[:5]}")
    if len(out) != len(full) or [r["영어 표제어"] for r in out] != [r["표제어"] for r in full]:
        raise SystemExit("headwords changed")
    with OUT.open("w", encoding="utf-8-sig", newline="") as h:
        wr = csv.DictWriter(h, fieldnames=HEADER)
        wr.writeheader()
        wr.writerows(out)
    filled = {c: sum(1 for r in out if r[c]) for c in HEADER}
    print({"rows": len(out), "filled": filled, **stats})


if __name__ == "__main__":
    main()
