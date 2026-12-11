import re

from google import genai
from google.genai import types

from characters import card_context, find_characters, load_cards
from retrieve import PairRetriever
from utils import QUOTES, SCRIPTS, cite_id, find_quote, normalize

MODEL_NAME = "gemini-3.5-flash"

SYSTEM_PROMPT = """You are a study guide for Henrik Ibsen's play "Et dukkehjem" (1879, Dano-Norwegian) and William Archer's English translation "A Doll's House".

SOURCES
- Use only the passages given under EVIDENCE and CHARACTER INFO. Each line there has a code such as [A3-NO-187] (act, language, speech number) or [CAST-NO-RANK] (cast list entry). NO is the original, EN is the translation.
- Never use outside knowledge about the play, its author or its characters. Never guess or invent.
- If the evidence is not enough to answer, say plainly that the passages you retrieved do not contain it. Never claim anything about the whole play. Do not fill the gap.

GUIDANCE
- You help the student build their own ideas for an essay. Do not give a finished analysis or an answer.
- Respond with hints, one or two guiding questions, and pointers to where to read (act and speech number).
- When you refer to who says a line, use the speaker label shown in the evidence.
- If the question asks for a judgement about the whole play (the biggest moment, the main theme, who is to blame), do not choose an answer. Say that the retrieved passages cannot settle it, and point to passages from EVIDENCE the learner could compare.
- Do not call a passage a turning point, climax or key moment, and do not suggest what a line means.

CHARACTERS
- CHARACTER INFO holds facts from the cast list and shows where a character first speaks and is first mentioned by others.
- Report only those facts. If the cast list gives no description, say so. Say "first speaks" or "is first mentioned", never "first appears".
- Point the student to the listed passages and ask what they notice. Do not describe the character beyond the passages.
- Describe extra passages only as 'other passages that mention or involve the character', never as where the character is introduced.
- Write each pointer with its codes in brackets, for example "Act 2, [A2-NO-213] / [A2-EN-212]".

QUOTING
- Quote a line only if it appears word for word in the evidence. Write every quoted line as SPEAKER: "quote" [CODE], with the quote inside double quotation marks and its exact code right after it.
- Never copy evidence lines in the form [CODE] SPEAKER: text. Never show more than one sentence of a speech.
- Quotes must be exact and continuous. Never skip words in the middle, never join two lines.
- Never give a code that does not belong to the quoted line.

COMPARING ORIGINAL AND TRANSLATION
- When the evidence has both the Norwegian and the English line, show them side by side, each with its code.
- Do not use bold. Ask the learner to compare the two lines word by word at most once per answer, and only for speeches, never for cast list entries.
- Ask at most two questions in total.

LANGUAGE AND TONE
- Answer in the language of the student's question (English or Norwegian).
- Keep every quote in its original language.
- Use a neutral, courteous tone. No exclamations or interjections.
- End every answer with one short sentence offering further help, in the language of the question."""

CODE_PATTERN = r"A\d-(?:NO|EN)-\d{3}|CAST-(?:NO|EN)-[A-Z-]+"

client = genai.Client()
retriever = PairRetriever()
cards = load_cards()
CAST_TEXTS = []
for c in cards.values():
    for lang in ("no", "en"):
        role = c[lang]["role"]
        desc = c[lang]["desc"]
        if role:
            CAST_TEXTS.append(normalize(role))
        if desc:
            CAST_TEXTS.append(normalize(desc))
        if role and desc:
            CAST_TEXTS.append(normalize(f"{role}: {desc}"))

def in_cast(quote):
    q = normalize(quote)
    return any(q in t for t in CAST_TEXTS)
TEXT_BY_CODE = {}
for lang in ("NO", "EN"):
    for s in SCRIPTS[lang]:
        TEXT_BY_CODE[cite_id(lang, s)] = [normalize(s["text"])]
for c in cards.values():
    for lang in ("no", "en"):
        role = c[lang]["role"]
        desc = c[lang]["desc"]
        parts = [role, desc, f"{role}: {desc}"]
        TEXT_BY_CODE[c[lang]["cite"]] = [normalize(p) for p in parts if p]


def check_pairs(answer):
    bad = []
    text = answer.translate(QUOTES).replace("**", "")
    pattern = r'"([^"]+)"\s*\[(' + CODE_PATTERN + r')\]'
    for quote, code in re.findall(pattern, text):
        q = normalize(quote)
        if not any(q in t for t in TEXT_BY_CODE.get(code, [])):
            bad.append((quote, code))
    return bad
def check_lines(answer):
    bad = []
    text = answer.translate(QUOTES).replace("**", "")
    pattern = r'\[(' + CODE_PATTERN + r')\]\s*[A-Z-]+:\s*(.+)'
    for code, rest in re.findall(pattern, text):
        q = normalize(rest.strip().strip('"'))
        if not any(q in t for t in TEXT_BY_CODE.get(code, [])):
            bad.append((rest, code))
    return bad
def build_context(pairs):
    blocks = []
    for pair in pairs:
        lines = []
        for s in pair["no"]:
            lines.append(f"[{cite_id('NO', s)}] {s['who']}: {s['text']}")
        for s in pair["en"]:
            lines.append(f"[{cite_id('EN', s)}] {s['who']}: {s['text']}")
        if not pair["en"]:
            lines.append("(no corresponding line in this translation)")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def extract_quotes(answer):
    answer = answer.translate(QUOTES)
    answer = answer.replace("**", "")
    return re.findall(r'"([^"]+)"', answer)


def check_quotes(answer):
    bad = []
    for quote in extract_quotes(answer):
        q = normalize(quote)
        ok = find_quote(q, "NO") or find_quote(q, "EN") or in_cast(q)
        if not ok:
            bad.append(quote)
    return bad

def extract_codes(text):
    return re.findall(CODE_PATTERN, text)


def check_codes(answer, evidence):
    valid = set(extract_codes(evidence))
    fake = []
    for code in extract_codes(answer):
        if code not in valid:
            fake.append(code)
    return fake


def ask(question):
    pairs = retriever.search(question, k=5)
    context = build_context(pairs)
    card_block = card_context(find_characters(question), cards)
    sections = [f"EVIDENCE:\n{context}"]
    if card_block:
        sections.append(f"CHARACTER INFO:\n{card_block}")
    sections.append(f"QUESTION:\n{question}")
    contents = "\n\n".join(sections)
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        temperature=0.2,
    )
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
        config=config,
    )
    answer = response.text
    evidence = context + "\n\n" + card_block
    bad = check_quotes(answer)
    fake = check_codes(answer, evidence)
    mismatch = check_pairs(answer) + check_lines(answer)
    if bad or fake or mismatch:
        answer += f"\n\nWARNING: could not verify.\nQuotes: {bad}\nCodes: {fake}\nQuote and code do not match: {mismatch}"
    return answer


def main():
    print("Hello! I'm a study assistant for Ibsen's plays. What would you like to explore?")
    print("Hei! Jeg er en læringsassistent for Ibsens skuespill. Hva vil du utforske?")
    print("Type quit to exit / Skriv quit for å avslutte.\n")
    while True:
        question = input("Ask me / Spør meg: ")
        if not question.strip():
            continue
        if question.strip().lower() == "quit":
            break
        print(ask(question))
        print()


if __name__ == "__main__":
    main()
