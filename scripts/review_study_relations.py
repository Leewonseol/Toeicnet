"""Review the affix analyses and synonyms that the study file keeps, and record each decision.

Input: vocabulary/internal/vocabulary_full.csv (the full learner table built by
build_vocabulary_csv.py), Open English WordNet 2025 (WN-LMF xml.gz) and per-word Wiktionary
records from Kaikki (`https://kaikki.org/dictionary/English/meaning/<a>/<ab>/<word>.jsonl`,
saved as `<kaikki-dir>/<url-quoted word with % replaced by _>.jsonl`).
Output: vocabulary/internal/study_relation_review.csv, read by simplify_vocabulary_csv.py.

Criteria (see reports/study_simplification_report.md):
- An affix analysis (word = base + affix) is kept only when every base is a present-day English
  word and the word's present-day meaning is connected to the base's meaning. The automatic
  evidence columns record whether Wiktionary's etymology templates give the same segmentation,
  whether OEWN links the word and the base by a derivation/pertainym/participle relation, and
  whether a dictionary definition of the word contains the base. The keep/exclude decision is a
  model review of all 1,138 analyses (not checked by a person); MORPH_EXCLUDE lists the exclusions.
- A synonym is kept only when its WordNet sense (the synset whose definition is shown) is the
  sense of the textbook meaning. SYN_EXCLUDE lists synonyms whose sense is another sense of the
  word (model review of all 611 rows, not checked by a person). Textbook (=) synonyms without a
  dictionary entry get the meaning that the textbook gives the headword (SYN_MEANING).
"""

import argparse
import csv
import gzip
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FULL = ROOT / "vocabulary/internal/vocabulary_full.csv"
OUT = ROOT / "vocabulary/internal/study_relation_review.csv"
METHOD = "규칙 근거 + 모델 검토(사람 미확인)"

OPAQUE = "현대 영어에서 어기의 뜻과 단어의 뜻이 연결되지 않음(역사적 어원만 공유)"
WRONG = "잘못된 분해(이 어기와 접사로 만들어진 단어가 아님)"
NOT_EN = "어기가 현대 영어 단어가 아님(라틴어·고어 형태)"
MORPH_EXCLUDE = {
    **{w: OPAQUE for w in (
        "tidy", "party", "witness", "panic", "proprietor", "subscription", "subscribe", "typical", "resolve",
        "recession", "stationary", "portable", "facility", "refine", "disappoint", "porter", "represent",
        "broker", "cater", "cereal", "batter", "sanitary", "steady", "committee", "relax", "neutral",
        "organize", "grateful", "terrific", "flatter", "discriminate", "early", "transaction", "utility",
        "rugged", "practitioner", "publication", "designation", "increment", "excursion", "submission",
        "contingency")},
    **{w: WRONG for w in (
        "standard", "release", "manner", "resort", "adventure", "several", "curious", "leisurely", "offer",
        "corner", "merchandise", "lavish", "transparent", "supply", "refuse", "retreat", "differ", "retire",
        "resign", "repair", "resource", "factory", "shower", "recognize", "recover", "resemble")},
    **{w: NOT_EN for w in (
        "confidential", "obvious", "tremendous", "technical", "critical", "itinerary", "native", "sequential",
        "average", "gesture", "pharmaceutical", "maximize", "minimize", "embroider", "heritage", "reimburse",
        "reluctance", "ceiling", "reinforce")},
}
# Segmentations whose recorded form is garbled or uses the wrong affix spelling.
MORPH_SEGMENTS = {
    "programming": ["program", "-ing"], "unmet": ["un-", "met"], "visitor": ["visit", "-or"],
    "irreplaceable": ["ir-", "replaceable"], "illegible": ["il-", "legible"], "impound": ["im-", "pound"],
}
# Prefix senses that differ from the default gloss of the prefix.
INTO = "안에, 안으로"
PREFIX_SENSE = {
    "inform": INTO, "implant": INTO, "impound": INTO, "income": INTO, "inside": INTO, "insight": INTO,
    "intake": INTO, "input": INTO, "return": "뒤로, 되돌려", "reclaim": "뒤로, 되돌려", "remove": "뒤로, 떼어 내어",
    "react": "다시, 되받아", "invaluable": "부정(값을 매길 수 없을 만큼 → 매우 귀중한)",
}

OTHER = "WordNet 의미가 교재 뜻과 다른 의미임"
SYN_EXCLUDE = {
    "infringement": None, "like": None, "aggressively": None, "slowdown": None, "collectable": None,
    "quality": None, "development": None, "stain": None, "rightly": None, "tastefully": None, "security": None,
    "reader": None, "heritage": None, "stir": None, "buffet": None, "starving": None, "competitiveness": None,
    "revenue": None, "win": None, "last": None, "fast-growing": None, "leave": None, "designate": None,
    "role": None, "congested": None, "distance": None, "projected": None, "desktop": None, "neighbor": None,
    "flood": None, "company": {"troupe"}, "designed": {"unintentional"},
}
# Textbook (=) synonyms: dictionary definition where one exists, else the textbook's gloss of the
# headword, which the textbook gives as the shared meaning.
TB = "교재가 {hw}와 같은 뜻으로 제시"
SYN_MEANING = {
    ("seamless", "without trouble"): "문제없이, 매끄럽게 (" + TB.format(hw="seamless") + ")",
    ("ambiance", "ambience"): "ambiance의 다른 철자; a particular environment or surrounding influence",
    ("so far", "to date"): "until now; until the present time",
    ("cooking utensil", "cookware"): "the assorted objects, such as pots, pans, baking sheets, etc., used for cooking",
    ("scale model", "miniature"): "a small version of something; a model of reduced scale",
    ("at no charge", "at no cost"): "무료로 (" + TB.format(hw="at no charge") + ")",
    ("dry cleaner", "drycleaner's"): "세탁소 (" + TB.format(hw="dry cleaner") + ")",
    ("serving", "portion"): "an allocated amount",
    ("as a courtesy", "as a favor"): "호의로 (" + TB.format(hw="as a courtesy") + ")",
    ("roadwork", "road construction"): "the construction of roads",
    ("principal", "primary"): "main; principal; chief; placed ahead of others",
    ("branch office", "satellite office"): "지점, 지사 (" + TB.format(hw="branch office") + ")",
    ("throw out", "throw away"): "to discard (trash, garbage, or the like), to toss out, to put in the trash",
    ("eco-friendly", "environment friendly"): "환경 친화적인 (" + TB.format(hw="eco-friendly") + ")",
}
SYN_MEANING_SOURCE = {
    "ambience": "Wiktionary; OEWN", "to date": "Wiktionary", "cookware": "Wiktionary", "miniature": "Wiktionary",
    "portion": "Wiktionary", "road construction": "OEWN", "primary": "Wiktionary", "throw away": "Wiktionary",
}
DUPLICATE_NOTE = {("footrest", "footstool")}  # also listed with its WordNet definition
TEXTBOOK_NOTE = "교재 표기 동의어"


AFFIX_TEMPLATES = ("affix", "af", "suffix", "suf", "prefix", "pre", "confix", "con", "compound", "com", "surf")


def load_oewn(path):
    lem, rel, syn_def = defaultdict(list), defaultdict(set), {}
    cur = None
    for _, el in ET.iterparse(gzip.open(path)):
        if el.tag == "Lemma":
            cur = (el.get("writtenForm"), el.get("partOfSpeech"))
        elif el.tag == "Sense":
            lem[cur[0].lower()].append((cur[1], el.get("id"), el.get("synset")))
            for r in el.findall("SenseRelation"):
                rel[el.get("id")].add((r.get("relType"), r.get("target")))
            el.clear()
        elif el.tag == "Synset":
            d = el.find("Definition")
            syn_def[el.get("id")] = d.text if d is not None else ""
            el.clear()
    return lem, rel, syn_def


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--oewn", type=Path, required=True, help="english-wordnet-2025.xml.gz")
    ap.add_argument("--kaikki-dir", type=Path, required=True)
    args = ap.parse_args()
    lem, rel, syn_def = load_oewn(args.oewn)

    def kk(word):
        p = args.kaikki_dir / (urllib.parse.quote(word, safe="").replace("%", "_") + ".jsonl")
        return [json.loads(l) for l in p.open(encoding="utf-8") if l.strip()] if p.exists() else []

    def linked(a, b):
        bs = {sid for _, sid, _ in lem.get(b.lower(), [])}
        as_ = {sid for _, sid, _ in lem.get(a.lower(), [])}
        kinds = ("derivation", "pertainym", "participle")
        return any(t in kinds and tg in bs for s in as_ for t, tg in rel.get(s, ())) or \
            any(t in kinds and tg in as_ for s in bs for t, tg in rel.get(s, ()))

    def glosses(word):
        out = [g for e in kk(word) for s in e.get("senses", []) for g in s.get("glosses", [])]
        return out + [syn_def.get(ss, "") for _, _, ss in lem.get(word.lower(), [])]

    def mentions(word, base):
        st = base.lower()[:-1] if base.lower().endswith(("e", "y")) and len(base) > 4 else base.lower()
        pat = re.compile(r"\b" + re.escape(st), re.I)
        return len(st) >= 3 and any(pat.search(g or "") for g in glosses(word))

    def wiktionary(word, segs):
        want = {s.lower() for s in segs}
        for e in kk(word):
            for t in e.get("etymology_templates", []):
                args = t.get("args", {})
                # Older templates ({{af|en|require|-ment}}) and the newer {{ety|en|:af|require|-ment}}.
                if t.get("name") in AFFIX_TEMPLATES or \
                        (t.get("name") == "ety" and str(args.get("2", "")).lstrip(":") in AFFIX_TEMPLATES):
                    got = set()
                    for k, v in args.items():
                        if k.isdigit() and k != "1":
                            a = re.sub(r"#.*|<.*>", "", str(v)).lower()
                            got |= {a, "-" + a.lstrip("-"), a.rstrip("-") + "-"}
                    if want <= got:
                        return True
        return False

    def out_pos(word):
        pos = {p for p, _, _ in lem.get(word.lower(), [])}
        tags = [t for p, t in (("n", "명사"), ("v", "동사"), ("a", "형용사"), ("s", "형용사"), ("r", "부사")) if p in pos]
        if not tags:
            m = {"noun": "명사", "verb": "동사", "adj": "형용사", "adv": "부사", "prep": "전치사"}
            tags = [m[e["pos"]] for e in kk(word) if e.get("pos") in m]
        return ", ".join(dict.fromkeys(tags))

    yn = lambda b: "예" if b else "아니오"
    rows = list(csv.DictReader(FULL.open(encoding="utf-8-sig", newline="")))
    out = []
    for r in rows:
        w = r["표제어"]
        line = next((l for c in ("접두사", "접미사") for l in r[c].split("\n") if l.startswith("(")), None)
        if line:
            segs = [re.sub("#.*", "", s).strip() for s in line.strip("()").split(" + ")]
            fixed = MORPH_SEGMENTS.get(w, segs)
            bases = [s for s in fixed if not (s.startswith("-") or s.endswith("-"))]
            decision, reason = "유지", "어기의 현대 영어 뜻과 단어의 뜻이 연결됨"
            if w in MORPH_EXCLUDE:
                decision, reason = "제외", MORPH_EXCLUDE[w]
            elif w in MORPH_SEGMENTS:
                decision, reason = "정정", "기록된 분해 표기 정정: " + " + ".join(segs)
            if w in PREFIX_SENSE and decision != "제외":
                decision = "정정"
                reason = (reason + "; " if reason.startswith("기록된") else "") + "접두사 뜻 정정"
            out.append({"표제어": w, "관계": "형태 분석", "대상": " + ".join(fixed), "판정": decision,
                        "뜻": PREFIX_SENSE.get(w, ""), "출력 품사": out_pos(w),
                        "어기 품사": " / ".join(out_pos(b) for b in bases),
                        "Wiktionary 분해 기록": yn(wiktionary(w, segs)),
                        "OEWN 파생 연결": yn(bases and all(linked(w, b) for b in bases)),
                        "정의에 어기 포함": yn(bases and all(mentions(w, b) for b in bases)),
                        "사유": reason, "확인 방법": METHOD})
        elif r["접두사"] or r["접미사"]:  # combining forms only (chron- + -ic): no English base
            out.append({"표제어": w, "관계": "형태 분석", "대상": " / ".join(filter(None, (r["접두사"], r["접미사"]))),
                        "판정": "제외", "사유": "어기가 현대 영어 단어가 아님(결합형만으로 이루어짐)", "확인 방법": METHOD})
        for l in filter(None, r["동의어"].split("\n")):
            s, meaning = l.split(" — ", 1)
            ex = SYN_EXCLUDE.get(w, False)
            if ex is None or (ex and s in ex):
                out.append({"표제어": w, "관계": "동의어", "대상": s, "판정": "제외", "뜻": meaning, "사유": OTHER,
                            "확인 방법": METHOD})
            elif (w, s) in DUPLICATE_NOTE and meaning == TEXTBOOK_NOTE:
                out.append({"표제어": w, "관계": "동의어", "대상": s, "판정": "제외", "뜻": meaning,
                            "사유": "같은 동의어가 WordNet 정의와 함께 따로 있음", "확인 방법": METHOD})
            elif meaning == TEXTBOOK_NOTE:
                if (w, s) not in SYN_MEANING:
                    raise SystemExit(f"textbook synonym without meaning: {w} = {s}")
                src = SYN_MEANING_SOURCE.get(s, "교재 동의어 표기 + 교재 뜻")
                out.append({"표제어": w, "관계": "동의어", "대상": s, "판정": "정정", "뜻": SYN_MEANING[(w, s)],
                            "사유": "교재 표기 동의어에 뜻 추가(" + src + ")", "확인 방법": METHOD})
    fields = ["표제어", "관계", "대상", "판정", "뜻", "출력 품사", "어기 품사", "Wiktionary 분해 기록", "OEWN 파생 연결",
              "정의에 어기 포함", "사유", "확인 방법"]
    with OUT.open("w", encoding="utf-8-sig", newline="") as h:
        wr = csv.DictWriter(h, fieldnames=fields)
        wr.writeheader()
        wr.writerows(out)
    unknown = (set(MORPH_EXCLUDE) | set(MORPH_SEGMENTS) | set(PREFIX_SENSE) | set(SYN_EXCLUDE)) - {r["표제어"] for r in out}
    if unknown:
        raise SystemExit(f"decisions for words without a reviewed relation: {sorted(unknown)}")
    counts = defaultdict(int)
    for o in out:
        counts[(o["관계"], o["판정"])] += 1
    print(json.dumps({f"{k[0]} {k[1]}": v for k, v in sorted(counts.items())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
