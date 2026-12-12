from plays import PLAYS
from utils_play import load_json
def load_pairs():
    pairs=[]
    for code in PLAYS:
        play_pairs=load_json(f"data/{code}/aligned.json")
        for pair in play_pairs:
            pair["play"] = code
        pairs+=play_pairs
    return pairs
def load_speeches():
    speeches={}
    for code in PLAYS:
        for lang in ["no","en"]:
            for sp in load_json(f"data/{code}/{lang}_speeches.json"):
                speeches[(code,lang,sp["act"],sp["idx"])] = sp
    return speeches
if __name__ == "__main__":
    pairs = load_pairs()
    print(len(pairs), pairs[0]["play"], pairs[-1]["play"])
