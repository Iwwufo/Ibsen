import json
import random
import re
from collections import Counter

from plays import DATA_DIR, PLAYS
from quotes_play import QuoteIndex
from utils_play import cite_id, load_json

random.seed(11)
SAMPLES_PER_PLAY = 300


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if len(p.split()) >= 3]


def collect(code, lang):
    items = []
    for s in load_json(f"{DATA_DIR}/{code}/{lang.lower()}_speeches.json"):
        for sent in sentences(s["text"]):
            items.append((sent, cite_id(code, lang, s)))
    return items


def bucket(n):
    if n < 4:
        return "3 words"
    if n < 8:
        return "4-7 words"
    return "8+ words"


def main():
    index = QuoteIndex()
    report = {}
    for lang in ("NO", "EN"):
        pool = {code: collect(code, lang) for code in PLAYS}
        every = [(sent, cite) for code in PLAYS for sent, cite in pool[code]]
        all_codes = {code: [c for _, c in pool[code]] for code in PLAYS}
        stats = Counter()
        unique = {b: Counter() for b in ("3 words", "4-7 words", "8+ words")}
        collisions = []
        for code in PLAYS:
            sample = random.sample(pool[code], SAMPLES_PER_PLAY)
            for sent, cite in sample:
                stats["true_total"] += 1
                if index.in_code(sent, cite):
                    stats["true_pass"] += 1
                found = index.find(sent, lang)
                b = bucket(len(sent.split()))
                unique[b]["total"] += 1
                if len(index.plays_of(found)) == 1:
                    unique[b]["one_play"] += 1
                other = random.choice([c for c in PLAYS if c != code])
                wrong_cite = random.choice(all_codes[other])
                stats["cross_total"] += 1
                if not index.in_code(sent, wrong_cite):
                    stats["cross_flagged"] += 1
                else:
                    collisions.append((sent, cite, wrong_cite))
                near = random.choice([c for c in all_codes[code] if c != cite])
                stats["same_total"] += 1
                if not index.in_code(sent, near):
                    stats["same_flagged"] += 1
                other_lang = "EN" if lang == "NO" else "NO"
                twin = cite.replace(f"-{lang}-", f"-{other_lang}-")
                stats["lang_total"] += 1
                if twin in index.text_by_code and not index.in_code(sent, twin):
                    stats["lang_flagged"] += 1
        report[lang] = {"stats": dict(stats), "unique": {b: dict(v) for b, v in unique.items()}, "collisions": collisions[:8]}
    return report


if __name__ == "__main__":
    r = main()
    for lang, data in r.items():
        s = data["stats"]
        print(f"=== {lang} (sampled {SAMPLES_PER_PLAY} sentences per play, {len(PLAYS)} plays)")
        print(f"  correct code accepted:           {s['true_pass']}/{s['true_total']}")
        print(f"  code from another play flagged:  {s['cross_flagged']}/{s['cross_total']}")
        print(f"  code from same play flagged:     {s['same_flagged']}/{s['same_total']}")
        print(f"  code in other language flagged:  {s['lang_flagged']}/{s['lang_total']}")
        for b, v in data["unique"].items():
            print(f"  appears in a single play, {b}: {v.get('one_play', 0)}/{v['total']}")
        for sent, cite, wrong in data["collisions"]:
            print("  collision:", repr(sent[:60]), cite, "->", wrong)
