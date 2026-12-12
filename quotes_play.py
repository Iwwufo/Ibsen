import os
import re

from plays import DATA_DIR, PLAYS
from utils_play import QUOTES, load_json, normalize, cite_id

PREFIXES = "|".join(code.upper() for code in PLAYS)
CODE_PATTERN = (
    r"(?:" + PREFIXES + r")-(?:A\d-(?:NO|EN)-\d{3}|CAST-(?:NO|EN)-[A-ZÆØÅ-]+)"
)


class QuoteIndex:
    def __init__(self, data=DATA_DIR):
        self.text_by_code = {}
        self.by_lang = {"NO": [], "EN": []}
        for code in PLAYS:
            folder = os.path.join(data, code)
            for lang in ("NO", "EN"):
                for s in load_json(os.path.join(folder, f"{lang.lower()}_speeches.json")):
                    cite = cite_id(code, lang, s)
                    text = normalize(s["text"])
                    self.text_by_code[cite] = [text]
                    self.by_lang[lang].append((cite, text))
            cards = load_json(os.path.join(folder, "characters.json"))
            for card in cards.values():
                for lang in ("no", "en"):
                    role = card[lang].get("role_src", card[lang]["role"])
                    desc = card[lang].get("desc_src", card[lang]["desc"])
                    parts = [p for p in (role, desc, f"{role}: {desc}" if role and desc else "") if p]
                    texts = [normalize(p) for p in parts]
                    self.text_by_code[card[lang]["cite"]] = texts
                    for t in texts:
                        self.by_lang[lang.upper()].append((card[lang]["cite"], t))

    def find(self, quote, lang):
        q = normalize(quote)
        return [cite for cite, text in self.by_lang[lang] if q in text]

    def in_code(self, quote, code):
        q = normalize(quote)
        return any(q in t for t in self.text_by_code.get(code, []))

    def plays_of(self, cites):
        return sorted({c.split("-")[0] for c in cites})


def extract_quotes(answer):
    answer = answer.replace("**", "")
    source = answer if '"' in answer else answer.translate(QUOTES)
    return [q.translate(QUOTES) for q in re.findall(r'"([^"]+)"', source)]


def extract_codes(text):
    return re.findall(CODE_PATTERN, text)


def check_quotes(answer, index):
    return [
        q for q in extract_quotes(answer)
        if not (index.find(q, "NO") or index.find(q, "EN"))
    ]


def check_codes(answer, evidence):
    valid = set(extract_codes(evidence))
    return [c for c in extract_codes(answer) if c not in valid]


def pairs_in(answer):
    text = answer.translate(QUOTES).replace("**", "")
    return re.findall(r'"([^"]+)"\s*\[(' + CODE_PATTERN + r')\]', text)


def check_pairs(answer, index):
    bad = []
    for quote, code in pairs_in(answer):
        if not index.in_code(quote, code):
            lang = code.split("-")[-2] if "-A" in code else code.split("-")[2]
            found = index.find(quote, lang)
            bad.append({
                "quote": quote,
                "code": code,
                "found_in_plays": index.plays_of(found),
                "same_play_elsewhere": any(c.split("-")[0] == code.split("-")[0] for c in found),
            })
    return bad
