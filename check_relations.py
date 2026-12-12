import os

from plays import DATA_DIR, PLAYS
from quotes_play import QuoteIndex
from utils_play import load_json

RELS = {
    "wife_of": "husband_of", "husband_of": "wife_of",
    "aunt_of": "nephew_of", "nephew_of": "aunt_of",
    "son_of": "parent_of", "parent_of": "son_of",
    "niece_of": "uncle_of", "uncle_of": "niece_of",
    "school_friend_of": "school_friend_of", "friend_of": "friend_of",
    "servant_of": "employer_of", "employee_of": "employer_of",
    "adviser_of": "advised_by", "advised_by": "adviser_of",
    "employer_of": None,
}


def check(data=DATA_DIR):
    index = QuoteIndex(data)
    problems = []
    for code in PLAYS:
        cards = load_json(os.path.join(data, code, "characters.json"))
        for cid, card in cards.items():
            for e in card.get("relations", []):
                where = f"{code} {cid} {e['rel']} {e['to']}"
                if e["rel"] not in RELS:
                    problems.append(where + ": unknown relation")
                if e["to"] not in cards:
                    problems.append(where + ": unknown character")
                if not e["evidence"]:
                    problems.append(where + ": no evidence")
                for c in e["evidence"]:
                    if c not in index.text_by_code:
                        problems.append(where + f": evidence {c} does not exist")
                inv = RELS.get(e["rel"])
                if inv and e["to"] in cards:
                    back = [x for x in cards[e["to"]].get("relations", []) if x["rel"] == inv and x["to"] == cid]
                    if not back:
                        problems.append(where + f": missing inverse {inv}")
    return problems


if __name__ == "__main__":
    problems = check()
    for p in problems:
        print(p)
    print(len(problems), "problems")