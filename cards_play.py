import os
import re
from collections import Counter

from names import NAMES
from parse_play import save_json
from plays import DATA_DIR, PLAYS
from utils_play import cast_cite, cite_id, load_json


def ordered(speeches):
    return sorted(speeches, key=lambda s: (int(s["act"]), s["idx"]))


def first_mention(code, lang, speeches, id_no, speaker_id):
    names = NAMES.get(code, {}).get(id_no, {}).get(lang)
    if not names:
        return None
    variants = sorted({v for n in names for v in (n, n[0].upper() + n[1:])})
    pattern = re.compile(r"\b(?:" + "|".join(re.escape(n) for n in variants) + r")s?\b")
    for s in speeches:
        if s["who"] != speaker_id and pattern.search(s["text"]):
            return cite_id(code, lang.upper(), s)
    return None


def pair_note(aligned, code, lang, cite):
    for pair in aligned:
        for s in pair["no" if lang == "NO" else "en"]:
            if cite_id(code, lang, s) == cite:
                other = pair["en" if lang == "NO" else "no"]
                if other:
                    return ""
                return pair.get("en_note") or "no counterpart in the other language"
    return ""


def build_cards(code, data=DATA_DIR):
    cfg = PLAYS[code]
    folder = os.path.join(data, code)
    cast = {
        "NO": {c["id"]: c for c in load_json(os.path.join(folder, "no_cast.json")) if c["id"]},
        "EN": {c["id"]: c for c in load_json(os.path.join(folder, "en_cast.json")) if c["id"]},
    }
    speeches = {
        "NO": ordered(load_json(os.path.join(folder, "no_speeches.json"))),
        "EN": ordered(load_json(os.path.join(folder, "en_speeches.json"))),
    }
    aligned = load_json(os.path.join(folder, "aligned.json"))
    cards = {}
    for id_no, id_en in cfg["char_map"].items():
        if id_no not in cast["NO"] or id_en not in cast["EN"]:
            continue
        ids = {"NO": id_no, "EN": id_en}
        card = {"id_no": id_no, "id_en": id_en}
        for lang in ("NO", "EN"):
            c = cast[lang][ids[lang]]
            card[lang.lower()] = {
                "cite": cast_cite(code, lang, ids[lang]),
                "role": c["role"],
                "desc": c["desc"],
            }
        card["speeches_per_act"] = {}
        card["first_speech"] = {}
        card["first_mention"] = {}
        card["first_speech_note"] = {}
        for lang in ("NO", "EN"):
            own = [s for s in speeches[lang] if s["who"] == ids[lang]]
            card["speeches_per_act"][lang] = dict(Counter(s["act"] for s in own))
            card["first_speech"][lang] = cite_id(code, lang, own[0]) if own else None
            card["first_mention"][lang] = first_mention(code, lang, speeches[lang], id_no, ids[lang])
            first = card["first_speech"][lang]
            card["first_speech_note"][lang] = pair_note(aligned, code, lang, first) if first else ""
        cards[id_no] = card
    return cards


def save_cards(code, data=DATA_DIR):
    cards = build_cards(code, data)
    save_json(os.path.join(data, code, "characters.json"), cards)
    return cards


if __name__ == "__main__":
    import sys
    for code in sys.argv[1:] or PLAYS:
        cards = save_cards(code)
        print("=====", code, len(cards), "cards")
        for cid, c in cards.items():
            print(" ", cid, "| speech", c["first_speech"]["NO"], c["first_speech"]["EN"], "| mention", c["first_mention"]["NO"], c["first_mention"]["EN"], "| per act", c["speeches_per_act"]["NO"])
