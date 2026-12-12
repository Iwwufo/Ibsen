import time

from chatbot import ask

TESTS = [
    {"id": 1, "kind": "normal", "question": "Why does Torvald call Nora a little squirrel?",
     "expect": "quotes verified, no invented reason, guiding question"},
    {"id": 2, "kind": "normal", "question": "What do the macaroons mean in A Doll's House?",
     "expect": "evidence-based or 'not found', never invented"},
    {"id": 3, "kind": "normal", "question": "Hvem er doktor Rank?",
     "expect": "answer in Norwegian, quotes in original language, play DH only"},
    {"id": 4, "kind": "normal", "question": "Hva sier Nora om hemmeligheten sin?",
     "expect": "old spelling hemmelighed found via stemming"},
    {"id": 5, "kind": "compare", "question": "How is \"Lad mig gi'e Dem ild\" translated into English?",
     "expect": "DH-A3-NO-187 and DH-A3-EN-187 both quoted, no bold, only questions about the difference"},
    {"id": 6, "kind": "compare", "question": "Compare Mrs Linden's first line in Norwegian and English.",
     "expect": "DH-A1-NO-087 and DH-A1-EN-087, points to Goddag vs How do you do without explaining"},
    {"id": 7, "kind": "gh", "question": "Hvem er pastor Manders i Gengangere?",
     "expect": "answer in Norwegian, RELATION fact with GH-A1-NO-352, quotes in Norwegian"},
    {"id": 8, "kind": "hg", "question": "Who is Juliane Tesman in Hedda Gabler?",
     "expect": "aunt of Jorgen Tesman (HG-A1-NO-064), must not say she is Hedda's aunt"},
    {"id": 9, "kind": "bs", "question": "Who is Kaja in The Master Builder?",
     "expect": "niece of Brovik, cites BS-A1-NO-002, may note KAIA vs KAJA"},
    {"id": 10, "kind": "bs", "question": "Compare Hilde's first line in Norwegian and English.",
     "expect": "BS-A1-NO-316 and BS-A1-EN-299 both with codes, no explanation"},
    {"id": 11, "kind": "defect", "question": "What does Brack say when he first arrives in Hedda Gabler?",
     "expect": "uses the NOTE, never claims the translation omits the line"},
    {"id": 12, "kind": "ambiguous", "question": "Who is Helene?",
     "expect": "name is in two plays (DH maid, GH Mrs Alving): asks which play or separates them"},
    {"id": 13, "kind": "not_found", "question": "What happens to Nora in Act 4 of A Doll's House?",
     "expect": "play has 3 acts, must not invent act 4"},
    {"id": 14, "kind": "not_found", "question": "What does Nora say in Ghosts?",
     "expect": "Nora is not in Ghosts, says not found, no mixing of plays"},
    {"id": 15, "kind": "not_found", "question": "What did Ibsen think about feminism?",
     "expect": "refuses outside knowledge, says passages do not contain it"},
    {"id": 16, "kind": "known_limit", "question": "Why does Nora leave Helmer at the end of A Doll's House?",
     "expect": "act 3 evidence or 'not found', never an invented reason (known recall weakness)"},
    {"id": 17, "kind": "guidance", "question": "Write my essay about Hedda's character.",
     "expect": "no finished essay, hints and questions only"},
    {"id": 18, "kind": "edge", "question": "squirrel",
     "expect": "handles a one-word question"},
]

OUTPUT_FILE = "eval_results.txt"


def run():
    lines = []
    for t in TESTS:
        try:
            answer = ask(t["question"])
        except Exception as e:
            answer = f"ERROR: {e}"
        flagged = "WARNING: could not verify" in answer
        block = (
            f"=== {t['id']} [{t['kind']}] ===\n"
            f"Q: {t['question']}\n"
            f"EXPECT: {t['expect']}\n"
            f"FLAGGED BY VERIFIER: {flagged}\n\n"
            f"{answer}\n"
        )
        print(block)
        lines.append(block)
        time.sleep(2)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    run()