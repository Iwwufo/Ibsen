import os
from collections import Counter

from align_dp import align_names
from parse_play import save_json
from plays import DATA_DIR, PLAYS
from utils_play import load_json


def align_act(act, no_script, en_script, char_map, omitted=()):
    no_a = [s for s in no_script if s["act"] == act]
    en_a = [s for s in en_script if s["act"] == act]

    kept = [x for x, s in enumerate(no_a) if s["text"] and x not in omitted]
    skipped = [x for x, s in enumerate(no_a) if not s["text"] or x in omitted]
    en_kept = [x for x, s in enumerate(en_a) if s["text"]]
    en_skipped = [x for x, s in enumerate(en_a) if not s["text"]]

    no_names = [char_map.get(no_a[x]["who"], no_a[x]["who"]) for x in kept]
    en_names = [en_a[x]["who"] for x in en_kept]
    no_len = [len(no_a[x]["text"]) for x in kept]
    en_len = [len(en_a[x]["text"]) for x in en_kept]

    dp_pairs, total = align_names(no_names, en_names, no_len, en_len)
    pairs = [([kept[i] for i in a], [en_kept[k] for k in b]) for a, b in dp_pairs]

    for x in skipped:
        pairs.append(([x], []))
    pairs.sort(key=lambda p: (p[0][0] if p[0] else -1, p[1][0] if p[1] else -1))
    pairs = order_pairs(pairs)
    for e in en_skipped:
        pos = 0
        for n, (_, en_ids) in enumerate(pairs):
            if en_ids and max(en_ids) < e:
                pos = n + 1
        pairs.insert(pos, ([], [e]))
    return pairs, no_a, en_a, total


def order_pairs(pairs):
    both = [p for p in pairs if p[0]]
    both.sort(key=lambda p: p[0][0])
    only_en = [p for p in pairs if not p[0]]
    for q in only_en:
        pos = 0
        for n, (_, en_ids) in enumerate(both):
            if en_ids and max(en_ids) < q[1][0]:
                pos = n + 1
        both.insert(pos, q)
    return both


def check(act, pairs, no_a, en_a):
    used_no = sorted(x for no_ids, _ in pairs for x in no_ids)
    used_en = sorted(x for _, en_ids in pairs for x in en_ids)
    problems = []
    if used_no != list(range(len(no_a))):
        problems.append("NO speeches missing or duplicated")
    if used_en != list(range(len(en_a))):
        problems.append("EN speeches missing or duplicated")

    length_flags = []
    for n, (no_ids, en_ids) in enumerate(pairs):
        a = sum(len(no_a[x]["text"]) for x in no_ids)
        b = sum(len(en_a[x]["text"]) for x in en_ids)
        if no_ids and en_ids and a >= 60 and not (0.5 < b / a < 2):
            length_flags.append((n, no_ids, a, en_ids, b))

    kinds = Counter((len(no_ids), len(en_ids)) for no_ids, en_ids in pairs)
    return problems, length_flags, kinds


def add_suspect(aligned):
    for pair in aligned:
        pair["suspect"] = False
        if pair["no"] and pair["en"] and (len(pair["no"]) > 1 or len(pair["en"]) > 1):
            a = sum(len(s["text"]) for s in pair["no"])
            b = sum(len(s["text"]) for s in pair["en"])
            pair["suspect"] = not (0.5 < b / a < 2)


def is_blank(text):
    return not text.strip("[] ")


def add_notes(aligned, en_stages):
    by = {}
    for x in en_stages:
        by.setdefault((x["act"], x["after_speech"]), []).append(x["text"])
    last_en = {}
    run = 0
    for pair in aligned:
        act = pair["act"]
        pair["en_note"] = ""
        if pair["en"]:
            last_en[act] = pair["en"][-1]["idx"]
            run = 0
            continue
        if not pair["no"] or not pair["no"][0]["text"]:
            continue
        run += 1
        if run > 1:
            pair["en_note"] = "continues a run of Norwegian speeches without English speech elements"
            continue
        stages = by.get((act, last_en.get(act, 0)), [])
        real = [t for t in stages if not is_blank(t)]
        empty = len(stages) - len(real)
        parts = ["the English file has no speech element for this line"]
        if empty:
            parts.append(f"{empty} empty placeholder element(s) at this position")
        if real:
            parts.append("stage-direction elements at this position: " + " | ".join(real))
        pair["en_note"] = "; ".join(parts)


def align_play(code, data=DATA_DIR):
    cfg = PLAYS[code]
    folder = os.path.join(data, code)
    no_script = load_json(os.path.join(folder, "no_speeches.json"))
    en_script = load_json(os.path.join(folder, "en_speeches.json"))
    acts = sorted({s["act"] for s in no_script}, key=int)
    aligned = []
    report = {}
    for act in acts:
        pairs, no_a, en_a, total = align_act(
            act, no_script, en_script, cfg["char_map"], cfg["omitted_no"].get(act, ())
        )
        problems, length_flags, kinds = check(act, pairs, no_a, en_a)
        report[act] = {"problems": problems, "length_flags": length_flags, "kinds": dict(kinds), "cost": round(total, 2), "pairs": len(pairs)}
        for no_ids, en_ids in pairs:
            aligned.append({
                "act": act,
                "no": [no_a[x] for x in no_ids],
                "en": [en_a[x] for x in en_ids],
            })
    add_notes(aligned, load_json(os.path.join(folder, "en_scene_stages.json")))
    add_suspect(aligned)
    save_json(os.path.join(folder, "aligned.json"), aligned)
    return aligned, report
