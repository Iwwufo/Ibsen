import json
import re
from collections import Counter

from utils import CHAR_MAP, SCRIPTS, cite_id, load_json

NAMES = {
    "HELMER": {"NO": ["Helmer", "Torvald"], "EN": ["Helmer", "Torvald"]},
    "NORA": {"NO": ["Nora"], "EN": ["Nora"]},
    "RANK": {"NO": ["Rank"], "EN": ["Rank"]},
    "FRULINDE": {"NO": ["Linde", "Kristine"], "EN": ["Linden", "Christina"]},
    "KROGSTAD": {"NO": ["Krogstad", "Nils"], "EN": ["Krogstad", "Nils"]},
    "BARNEPIGEN": {"NO": ["Anne-Marie"], "EN": ["Anna"]},
    "STUEPIGEN": {"NO": ["Helene"], "EN": ["Ellen"]},
}


def index_by_id(items):
    return {c["id"]: c for c in items}


def ordered(lang):
    return sorted(SCRIPTS[lang], key=lambda s: (int(s["act"]), s["idx"]))


def speech_stats(lang, speaker_id):
    speeches = [s for s in ordered(lang) if s["who"] == speaker_id]
    per_act = Counter(s["act"] for s in speeches)
    first = cite_id(lang, speeches[0]) if speeches else None
    return dict(per_act), first


def first_mention(lang, id_no, speaker_id):
    names = NAMES.get(id_no, {}).get(lang)
    if not names:
        return None
    pattern = re.compile(r"\b(?:" + "|".join(re.escape(n) for n in names) + r")s?\b")
    for s in ordered(lang):
        if s["who"] != speaker_id and pattern.search(s["text"]):
            return cite_id(lang, s)
    return None


ALIASES = {}
for _id, _langs in NAMES.items():
    for _names in _langs.values():
        for _n in _names:
            ALIASES[_n.lower()] = _id

SPEECH_BY_CITE = {}
for _lang in ("NO", "EN"):
    for _s in SCRIPTS[_lang]:
        SPEECH_BY_CITE[cite_id(_lang, _s)] = _s


def find_characters(question):
    words = set(re.findall(r"[\w-]+", question.lower()))
    return sorted({ALIASES[w] for w in words if w in ALIASES})


def load_cards(path="data/characters.json"):
    return load_json(path)


def speech_line(cite):
    s = SPEECH_BY_CITE[cite]
    return f"[{cite}] {s['who']}: {s['text']}"


def card_context(ids, cards):
    blocks = []
    for cid in ids:
        c = cards[cid]
        lines = [f"CHARACTER: {cid}"]
        for key in ("no", "en"):
            part = c[key]
            desc = part["desc"] or "(no description in the cast list)"
            lines.append(f"[{part['cite']}] {part['role']}: {desc}")
        for lang in ("NO", "EN"):
            acts = c["speeches_per_act"][lang]
            counts = ", ".join(f"act {a}: {n}" for a, n in sorted(acts.items()))
            lines.append(f"Speeches per act ({lang}): {counts}")
        lines.append("First speaks in:")
        for lang in ("NO", "EN"):
            if c["first_speech"][lang]:
                lines.append(speech_line(c["first_speech"][lang]))
        lines.append("First mentioned by another character in:")
        for lang in ("NO", "EN"):
            if c["first_mention"][lang]:
                lines.append(speech_line(c["first_mention"][lang]))
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def build_cards():
    no_by_id = index_by_id(load_json("data/no_cast.json"))
    en_by_id = index_by_id(load_json("data/en_cast.json"))
    cards = {}
    for id_no, id_en in CHAR_MAP.items():
        no_acts, no_first = speech_stats("NO", id_no)
        en_acts, en_first = speech_stats("EN", id_en)
        cards[id_no] = {
            "id_no": id_no,
            "id_en": id_en,
            "no": {
                "cite": f"CAST-NO-{id_no}",
                "role": no_by_id[id_no]["role"],
                "desc": no_by_id[id_no]["desc"],
            },
            "en": {
                "cite": f"CAST-EN-{id_en}",
                "role": en_by_id[id_en]["role"],
                "desc": en_by_id[id_en]["desc"],
            },
            "speeches_per_act": {"NO": no_acts, "EN": en_acts},
            "first_speech": {"NO": no_first, "EN": en_first},
            "first_mention": {
                "NO": first_mention("NO", id_no, id_no),
                "EN": first_mention("EN", id_no, id_en),
            },
        }
    return cards


def save_cards(cards, path="data/characters.json"):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cards, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    cards = build_cards()
    save_cards(cards)
    print(len(cards))
    for k, c in cards.items():
        print(k, c["first_speech"], c["first_mention"])
