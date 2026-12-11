from utils import CHAR_MAP, load_json

ANCHORS = {
    "Torvald": "Torvald",
    "Christina": "Kristine",
    "Linden": "Linde",
    "Ellen": "Helene",
    "Rank": "Rank",
}


def pair_text(speeches):
    return " ".join(s["text"] for s in speeches)


def check_speakers(pairs):
    bad = []
    for i, pair in enumerate(pairs):
        if not pair["en"]:
            continue
        no_who = {CHAR_MAP[s["who"]] for s in pair["no"]}
        en_who = {s["who"] for s in pair["en"]}
        if no_who != en_who:
            bad.append(i)
    return bad


def check_anchors(pairs):
    flags = []
    for i, pair in enumerate(pairs):
        if not pair["en"]:
            continue
        no_text = pair_text(pair["no"])
        en_text = pair_text(pair["en"])
        for en_name, no_name in ANCHORS.items():
            if en_name in en_text and no_name not in no_text:
                flags.append((i, pair["no"][0]["act"], no_name, no_text, en_text))
    return flags


def main():
    pairs = load_json("data/aligned.json")
    bad = check_speakers(pairs)
    for i in bad:
        print("speaker mismatch at pair", i)
    print("checked", len(pairs), "pairs")
    for i, act, name, no_text, en_text in check_anchors(pairs):
        print(i, act, name, "|", no_text[:60], "|", en_text[:60])


if __name__ == "__main__":
    main()
