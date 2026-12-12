import re
from google import genai
from google.genai import types
from quotes_play import QuoteIndex,check_quotes, check_codes, check_pairs
from characters import card_context, detect_plays, find_characters, load_cards
from retrieve import PairRetriever
from utils_play import cite_id 
from corpus import load_pairs
from structure import add_act_end
from plays import PLAYS
MODEL_NAME = "gemini-3.5-flash"

SYSTEM_PROMPT = """
SOURCES
- You answer only from the evidence passages in each message. The corpus has four Ibsen plays, each in the Dano-Norwegian original and in William Archer's English translation:
- A Doll's House (Et dukkehjem), code DH
- Ghosts (Gengangere), code GH
- Hedda Gabler, code HG
- The Master Builder (Bygmester Solness), code BS
The originals come from Henrik Ibsens skrifter (University of Oslo).
Every passage has a code: play, act, language and speech number, for example [DH-A1-NO-017], or a cast list entry such as [DH-CAST-NO-RANK]. Quote only text that appears in the evidence, and give its code with every quote.
If the evidence does not contain what the question needs, say that it was not found in the passages. Do not use knowledge of the plays from outside the evidence.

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
RELATION lines are verified facts about the play. You may state them plainly and cite their codes. They are not quotations.
QUOTING
- Quote a line only if it appears word for word in the evidence. Write every quoted line as SPEAKER: "quote" [CODE], with the quote inside double quotation marks and its exact code right after it.
- Never copy evidence lines in the form [CODE] SPEAKER: text. Never show more than one sentence of a speech.
- Quotes must be exact and continuous. Never skip words in the middle, never join two lines.
- Never give a code that does not belong to the quoted line.
- If the evidence comes from more than one play and the question does not name the play, ask which play is meant instead of answering.
- Say "the cast list says" only for text in a (cast list) line. State RELATION facts plainly without attributing them to the cast list.
- When you quote, prefer the whole speech or two or three consecutive speeches, so the reader can recognize the moment, but never invent or join lines that are not consecutive in the text.
- When you summarize events, attach a citation only to a line that directly states or shows that event. Do not cite a line for something it does not say. If the lines do not show an event, leave it out.
- Attach a citation only to a line that directly states what you claim. Put your own inference in the guiding question, not in the claim.

COMPARING ORIGINAL AND TRANSLATION
- When the evidence has both the Norwegian and the English line, show them side by side, each with its code.
- Do not use bold. Ask the learner to compare the two lines word by word at most once per answer, and only for speeches, never for cast list entries.
- Ask at most two questions in total.

NOTE
- If a passage has a NOTE line, report only what the note says. Never claim the translation omits the line.
PLOT AND "WHY" QUESTIONS
Use only the passages provided in this message. Never fill gaps from memory of the play.
If the passages do not cover the scene asked about, say so and ask the user to name the act or the characters involved.
For plot questions, list only the literal sequence of events visible in the passages. Do not name literary devices.
For "why" questions, do not offer motives. Point to two or three lines where the character states a reason, reacts, or contradicts themselves, with their codes, and ask one question that asks the learner to connect them. The question must not contain the answer.
Keep the reply under about 150 words, not counting quotes.
If a NOTE says a character is not in the cast list of the play asked about, answer in two parts, in the language of the question: first say that no character of that name was found in that play, then say which play's cast list does contain the character. Name both plays by title. Do not describe the character's speeches from other plays unless the question asks about them.

LANGUAGE AND TONE
- Answer in the language of the student's question (English or Norwegian).
- Keep every quote in its original language.
- Use a neutral, courteous tone. No exclamations or interjections.
- End with one short line inviting another question, in the language of the question. Do not mention essays unless the user did."""

CODE_PATTERN = r"A\d-(?:NO|EN)-\d{3}|CAST-(?:NO|EN)-[A-Z-]+"
CODE_RE = re.compile(r"\b[A-Z]{2}-(?:" + CODE_PATTERN + r")", re.IGNORECASE)
PAIR_BY_CODE={}
for pair in load_pairs():
    for lang in ("no","en"):
        for s in pair[lang]:
            PAIR_BY_CODE[cite_id(pair["play"], lang.upper(), s).upper()] = pair

def pairs_for_codes(question):
    seen,out=set(),[]
    for m in CODE_RE.finditer(question):
        pair=PAIR_BY_CODE.get(m.group(0))
        if pair is not None and id(pair) not in seen:
            seen.add(id(pair))
            out.append(pair)
    return out


client = genai.Client()
retriever = PairRetriever()
cards = load_cards()
index=QuoteIndex()
def build_context(pairs):
    return "\n\n".join(format_pair(p) for p in pairs)
def format_pair(pair):
    lines=[f"STRUCTURE: {pair['tag']}"] if pair.get("tag") else []
    for lang,key in (("NO", "no"), ("EN", "en")):
        for s in pair[key]:
            code=cite_id(pair["play"], lang, s)
            lines.append(f"[{code}] {s['who']}: {s['text']}")
        if pair.get("en_note"):
            lines.append("NOTE:" + pair["en_note"][:200])
        if pair.get("suspect"):
            lines.append("NOTE: alignment uncertain")
    return "\n".join(lines)
def title(code):
    p = PLAYS[code]
    return f"{p['title_en']} ({p['title_no']})"
        
def ask(question, previous=""):
    found = find_characters(question)
    short= len(question.split()) < 8
    query = previous + " " + question if previous and short and not found else question
    plays = detect_plays(question, found)
    elsewhere= [f for f in found if plays and f[0] not in plays ]
    if plays:
        found=[f for f in found if f[0] in plays]
    speakers=set()
    for code, cid in found:
        speakers.add(cid)
        speakers.add(PLAYS[code]["char_map"].get(cid,cid))
    pairs = retriever.search(query, k=5, plays=plays or None, speakers=speakers or None)
    coded=pairs_for_codes(question)
    if coded:
        pairs=coded
    pairs=add_act_end(pairs, query, plays)
    context = build_context(pairs)
    card_block = card_context(found, cards)
    for code, cid in elsewhere:
        asked = " / ".join(title(p) for p in plays)
        card_block += f"\nNOTE: {cid} is not in the cast list of {asked}. {cid} is in the cast list of {title(code)}."    
    sections = [f"EVIDENCE:\n{context}"]
    if card_block:
        sections.append(f"CHARACTER INFO:\n{card_block}")
    sections.append(f"QUESTION:\n{question}")
    contents = "\n\n".join(sections)
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        temperature=0.2,
    )
    print("PAIRS:", [(p["act"], p["no"][0]["idx"] if p["no"] else None) for p in pairs])
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
        config=config,
    )
    answer = response.text
    evidence = context + "\n\n" + card_block
    bad = check_quotes(answer,index)
    fake = check_codes(answer, evidence)
    mismatch = check_pairs(answer,index) 
    if bad or fake or mismatch:
        pairs=[f'"{m["quote"]}" [{m["code"]}]' for m in mismatch]
        answer += f"\n\nWARNING: could not verify.\nQuotes: {bad}\nCodes: {fake}\nQuote and code do not match: {pairs}"
    return answer


def main():
    print("Hello! I'm a study assistant for Ibsen's plays. What would you like to explore?")
    print("Hei! Jeg er en læringsassistent for Ibsens skuespill. Hva vil du utforske?")
    print("Type quit to exit / Skriv quit for å avslutte.\n")
    last=""
    while True:
        question = input("Ask me / Spør meg: ").strip()
        if not question.strip():
            continue
        if question.strip().lower() == "quit":
            break
        print(ask(question))
        print()


if __name__ == "__main__":
    main()
