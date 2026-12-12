from corpus import load_pairs
import re
def act_ends(n=75):
    by = {}
    for p in load_pairs():
        by.setdefault((p["play"], p["act"]), []).append(p)
    ends = {}
    for (play, act), ps in by.items():
        ends.setdefault(play, {})[act] = ps[-n:]
    return ends
END_WORDS= re.compile(r"\b(end|ending|final|finally|last|leave|leaves|die|dies|death|dead|slutt\w*|siste|forlat\w*|død\w*)\b",
    re.I,
)
ENDS=act_ends()
def add_act_end(pairs,query, plays, ends=ENDS):
    if not END_WORDS.search(query) or len(plays) != 1:
        return pairs
    play = next(iter(plays))
    act= max(ends[play])
    last= ends[play][act]
    tagged=[dict(p,tag=f"last speeches of act {act}") for p in last]
    return tagged+ [p for p in pairs if p not in last]
if __name__ == "__main__":
    ends = act_ends()
    for play in ends:
        act = max(ends[play])
        print(play, "last act", act, len(ends[play][act]), "pairs")
    for p in ends["dh"]["3"]:
        s = (p["no"] or p["en"])[0]
        print(s["who"], s["idx"], "|", (p["no"][0]["text"] if p["no"] else "")[:70])
    out = add_act_end([], "Why does Nora leave Helmer at the end?", {"dh"})
    print(len(out), out[0]["tag"])
    print(len(add_act_end([], "Who is Rank?", {"dh"})))