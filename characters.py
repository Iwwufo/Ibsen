import re
from corpus import load_speeches
from names import NAMES
from plays import PLAYS
from utils_play import load_json,  cite_id, normalize
TITLE_WORDS= {
    "dh": ["dukkehjem", "doll's", "house"],
    "gh": ["gengangere", "ghosts"],
    "hg": ["hedda", "gabler"],
    "bs": ["bygmester", "master builder"],
}


ALIASES = {}
for code,chars in NAMES.items():
    for cid,langs in chars.items():
        for names in langs.values():
            for n in names:
                ALIASES.setdefault(n.lower(), set()).add((code,cid))

SPEECH_BY_CITE = {}
for (code,lang,act,idx),s in load_speeches().items():
    SPEECH_BY_CITE[cite_id(code, lang.upper(), s)] = s

def find_characters(question):
    q = " " + re.sub(r"[^\w\s]", " ", question.lower()) + " "
    q = re.sub(r"\s+", " ", q)
    found = set()
    for alias, ids in ALIASES.items():
        a = re.sub(r"[^\w\s]", " ", alias.lower())
        a = re.sub(r"\s+", " ", a).strip()
        if f" {a} " in q:
            found |= ids
    return sorted(found)


def load_cards():
    return {code:load_json(f"data/{code}/characters.json") for code in PLAYS}


def speech_line(cite):
    s = SPEECH_BY_CITE[cite]
    return f"[{cite}] {s['who']}: {s['text']}"


def card_context(found, cards):
    blocks = []
    for code,cid in found:
        c = cards[code][cid]
        lines = [f"CHARACTER: {cid} ({code})"]
        for key in ("no", "en"):
            part = c[key]
            desc = part.get("desc_src", part["desc"]) or "(no description in the cast list)"
            role = part.get("role_src", part["role"])
            lines.append(f"[{part['cite']}] (cast list) {role}: {desc}")
        for lang in ("NO", "EN"):
            acts = c["speeches_per_act"][lang]
            counts = ", ".join(f"act {a}: {n}" for a, n in sorted(acts.items()))
            lines.append(f"Speeches per act ({lang}): {counts}")
        lines.append("First speaks in:")
        for lang in ("NO", "EN"):
            note = c["first_speech_note"][lang]
            if note:
                lines.append(f"NOTE ({lang}): {note[:200]}")
        for lang in ("NO", "EN"):
            if lang == "EN" and c["first_speech_note"]["NO"] :
                continue
            if c["first_speech"][lang]:
                lines.append(speech_line(c["first_speech"][lang]))
        lines.append("First mentioned by another character in:")
        for lang in ("NO", "EN"):
            if c["first_mention"][lang]:
                lines.append(speech_line(c["first_mention"][lang]))
        for r in c.get("relations", []):
            lines.append(f"RELATION: {cid} {r['rel']} {r['to']} [{', '.join(r['evidence'])}]")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)
def detect_plays(question, found):
    q = normalize(question)
    titled = set()
    for code, words in TITLE_WORDS.items():
        for w in words:
            if w in q:
                titled.add(code)
    return titled or {code for code, cid in found}

