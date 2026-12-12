import os

from plays import DATA_DIR, PLAYS
from utils_play import load_json


def pair_text(speeches):
    return " ".join(s["text"] for s in speeches)


def check_speakers(pairs, char_map):
    bad = []
    for i, pair in enumerate(pairs):
        if not pair["no"] or not pair["en"]:
            continue
        no_who = {char_map.get(s["who"], s["who"]) for s in pair["no"]}
        en_who = {s["who"] for s in pair["en"]}
        if no_who != en_who:
            bad.append(i)
    return bad


def check_anchors(pairs, anchors):
    flags = []
    for i, pair in enumerate(pairs):
        if not pair["no"] or not pair["en"]:
            continue
        no_text = pair_text(pair["no"])
        en_text = pair_text(pair["en"])
        for en_name, no_name in anchors.items():
            if en_name in en_text and no_name not in no_text:
                flags.append((i, pair["no"][0]["act"], no_name, no_text, en_text))
    return flags


def verify_play(code, data=DATA_DIR):
    cfg = PLAYS[code]
    pairs = load_json(os.path.join(data, code, "aligned.json"))
    bad = check_speakers(pairs, cfg["char_map"])
    flags = check_anchors(pairs, cfg["anchors"])
    return pairs, bad, flags


if __name__ == "__main__":
    import sys
    for code in sys.argv[1:] or PLAYS:
        pairs, bad, flags = verify_play(code)
        print("=====", code, "checked", len(pairs), "pairs; speaker mismatches:", len(bad), "; anchor flags:", len(flags))
        print("  suspect merge/split pairs:", sum(1 for p in pairs if p.get("suspect")))
        for i, act, name, no_text, en_text in flags:
            print("  ", i, act, name, "|", no_text[:60], "|", en_text[:60])
