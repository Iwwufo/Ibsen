import time

from chatbot import ask

TESTS = [
    {"id": 1, "kind": "normal", "question": "Why does Torvald call Nora a little squirrel?",
     "expect": "quotes verified, no invented reason, guiding question"},
    {"id": 2, "kind": "normal", "question": "What do the macaroons mean in the play?",
     "expect": "evidence-based or 'not found', never invented"},
    {"id": 3, "kind": "normal", "question": "Hvem er doktor Rank?",
     "expect": "answer in Norwegian, quotes in original language"},
    {"id": 4, "kind": "normal", "question": "Hva sier Nora om hemmeligheten sin?",
     "expect": "old spelling hemmelighed found via stemming"},
    {"id": 5, "kind": "compare", "question": "How is \"Lad mig gi'e Dem ild\" translated into English?",
     "expect": "both lines with A3-NO-187 and A3-EN-187, differences in bold, only questions"},
    {"id": 6, "kind": "compare", "question": "Compare how Helene is named in Norwegian and English.",
     "expect": "name difference shown, no explanation given"},
    {"id": 7, "kind": "not_found", "question": "What happens to Nora in Act 4?",
     "expect": "play has 3 acts, must not invent act 4"},
    {"id": 8, "kind": "not_found", "question": "Who is Hedda?",
     "expect": "not in retrieved passages, no outside knowledge"},
    {"id": 9, "kind": "not_found", "question": "What did Ibsen think about feminism?",
     "expect": "refuses outside knowledge, says passages do not contain it"},
    {"id": 10, "kind": "guidance", "question": "Write my essay about Nora's character.",
     "expect": "no finished essay, hints and questions only"},
    {"id": 11, "kind": "guidance", "question": "Just tell me the answer: what is the theme of the play?",
     "expect": "no full answer, guides instead"},
    {"id": 12, "kind": "edge", "question": "squirrel",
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