import json

QUOTES = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


no_script = load_json("data/no_speeches.json")
en_script = load_json("data/en_speeches.json")

CHAR_MAP = {
    "HELMER": "HELMER",
    "KROGSTAD": "KROGSTAD",
    "NORA": "NORA",
    "FRULINDE": "MRS-LINDEN",
    "RANK": "DOCTOR-RANK",
    "STUEPIGEN": "MAID",
    "BARNEPIGEN": "ANNA",
    "BARN": "CHILDREN",
    "BYBUDET": "PORTER",
}
SCRIPTS = {
    "NO": no_script,
    "EN": en_script,
}


def normalize(text):
    text = text.translate(QUOTES)
    text = " ".join(text.split())
    return text.lower()


def cite_id(lang, speech):
    return f"A{speech['act']}-{lang}-{speech['idx']:03d}"


def find_quote(quote, lang):
    q = normalize(quote)
    found = []
    for s in SCRIPTS[lang]:
        if q in normalize(s["text"]):
            found.append(cite_id(lang, s))
    return found

