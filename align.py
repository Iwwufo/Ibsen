import json
import os
from collections import Counter
from utils import CHAR_MAP, load_json

OMITTED_NO = {"1": (217, 218)}

def similar(no_len, en_len):
    if max(no_len, en_len) < 60:
        return True
    return 0.4 < en_len / no_len < 2.5


def merge_size(no_names, en_names, no_len, en_len, i, k):
    for n in (4, 3, 2):
        if (
            i + n < len(no_names)
            and k + 1 < len(en_names)
            and all(no_names[i + j] == en_names[k] for j in range(n))
            and no_names[i + n] == en_names[k + 1]
            and similar(sum(no_len[i:i + n]), en_len[k])
        ):
            return n
    return 0


def align_act(act, extra_skip=()):
    no_a = [s for s in no_script if s["act"] == act]
    en_a = [s for s in en_script if s["act"] == act]

    kept = [x for x, s in enumerate(no_a) if s["text"] and x not in extra_skip]
    skipped = [x for x, s in enumerate(no_a) if not s["text"] or x in extra_skip]

    no_names = [CHAR_MAP[no_a[x]["who"]] for x in kept]
    en_names = [s["who"] for s in en_a]
    no_len = [len(no_a[x]["text"]) for x in kept]
    en_len = [len(s["text"]) for s in en_a]

    pairs = []
    i = k = 0
    while i < len(no_names) and k < len(en_names):
        n = merge_size(no_names, en_names, no_len, en_len, i, k)
        can_look_ahead = (i + 1 < len(no_names)) and (k + 2 < len(en_names))

        if (
            can_look_ahead
            and no_names[i] == en_names[k] == en_names[k + 1]
            and no_names[i + 1] == en_names[k + 2]
            and similar(no_len[i], en_len[k] + en_len[k + 1])
        ):
            pairs.append(([kept[i]], [k, k + 1]))
            i += 1
            k += 2
        elif n:
            pairs.append(([kept[i + j] for j in range(n)], [k]))
            i += n
            k += 1
        elif no_names[i] == en_names[k]:
            pairs.append(([kept[i]], [k]))
            i += 1
            k += 1
        else:
            break

    for x in skipped:
        pairs.append(([x], []))
    pairs.sort(key=lambda p: p[0][0])
    return pairs, no_a, en_a


def check(act, pairs, no_a, en_a):
    used_no = sorted(x for no_ids, _ in pairs for x in no_ids)
    used_en = sorted(x for _, en_ids in pairs for x in en_ids)
    assert used_no == list(range(len(no_a))), f"act {act}: NO speeches missing or duplicated"
    assert used_en == list(range(len(en_a))), f"act {act}: EN speeches missing or duplicated"

    for n, (no_ids, en_ids) in enumerate(pairs):
        a = sum(len(no_a[x]["text"]) for x in no_ids)
        b = sum(len(en_a[x]["text"]) for x in en_ids)
        if en_ids and a >= 60 and not (0.5 < b / a < 2):
            print(f"  act {act}: length mismatch at pair {n}: NO {no_ids} ({a}) / EN {en_ids} ({b})")

    kinds = Counter((len(no_ids), len(en_ids)) for no_ids, en_ids in pairs)
    print(f"  act {act}: {len(pairs)} pairs, kinds (NO, EN): {dict(kinds)}")


no_script = load_json("data/no_speeches.json")
en_script = load_json("data/en_speeches.json")

if __name__ == "__main__":
    aligned = []
    for act in ("1", "2", "3"):
        pairs, no_a, en_a = align_act(act, OMITTED_NO.get(act, ()))
        check(act, pairs, no_a, en_a)
        for no_ids, en_ids in pairs:
            aligned.append({
                "act": act,
                "no": [no_a[x] for x in no_ids],
                "en": [en_a[x] for x in en_ids],
            })

    os.makedirs("data", exist_ok=True)
    with open("data/aligned.json", "w", encoding="utf-8") as f:
        json.dump(aligned, f, ensure_ascii=False, indent=2)
    print("Saved", len(aligned), "pairs to data/aligned.json")
from align import CHAR_MAP, load_json

aligned = load_json("data/aligned.json")
for n, pair in enumerate(aligned):
    no_who = {CHAR_MAP[s["who"]] for s in pair["no"]}
    en_who = {s["who"] for s in pair["en"]}
    if en_who and no_who != en_who:
        print(n, pair["act"], no_who, en_who)
print("checked", len(aligned), "pairs")
ANCHORS = {
     "Torvald": "Torvald",
    "Kristine": "Christina",
    "Linde": "Linde",
    "Helene": "Ellen",
    "Rank": "Rank",
}

for n, pair in enumerate(aligned):
    if not pair["en"]:
        continue
    no_text = " ".join(s["text"] for s in pair["no"])
    en_text = " ".join(s["text"] for s in pair["en"])
    for no_word, en_word in ANCHORS.items():
        if (no_word in no_text) != (en_word in en_text):
            print(n, pair["act"], no_word, "|", no_text[:60], "|", en_text[:60])
def cite_id(lang,speech):
    return f"A{speech["act"]}-{lang}-{speech["idx"]:03d}"
