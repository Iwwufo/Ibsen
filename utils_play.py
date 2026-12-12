import json


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


QUOTES = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})


def normalize(text):
    text = text.translate(QUOTES)
    text = " ".join(text.split())
    return text.lower()


def cite_id(code, lang, speech):
    return f"{code.upper()}-A{speech['act']}-{lang}-{speech['idx']:03d}"


def cast_cite(code, lang, ident):
    return f"{code.upper()}-CAST-{lang}-{ident}"
