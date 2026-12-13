# Ibsen Study Bot
A retrieval-augmented study assistant for four plays by Henrik Ibsen. It helps students compare the Dano-Norwegian originals with William Archer's English translations and trace a line between the two, with every quote and citation checked against the source text.
The idea grew out of my internship at the CIS at UiO. The originals are written in Dano-Norwegian, which differs considerably from modern Norwegian and is hard to trace across editions when comparing or building a corpus.

## What it does
The aim is to assist with the learning process but do not restraint the brainstorming process and learning language of the students or anyone use it for the academic purpose.
- Answers only from retrieved passages; says "not found" when the evidence is missing.
- Traces a line between the original and the translation and points at differences without explaining them.
- Verifies every quote and citation code it produces and appends a WARNING when it cannot.

## Plays
The corpus limits only at 4 famous plays of Ibsen: A Doll's House (Et dukkehjem), Ghosts (Gengangere), Hedda Gabler, The Master Builder (Bygmester Solness)

## How it works
1. Parse the TEI XML into speeches (original and translation)
2. Align original and translation speech by speech (dynamic programming).
3. Build character cards. Each card holds hand-checked relations (for example wife_of, niece_of), and every relation carries evidence: a cast-list code or a line of the play that supports it. The relations are written by hand, not guessed from the cast-list order.
4. Retrieve with BM25 over aligned pairs; filter by play when the question names one.
5. Generate with Gemini; verify quotes, codes and quote/code pairs afterwards.

## Limitations
- Quote check is a substring match; partial sentences pass.
- Unprefixed or unquoted citations are not checked.
- Model output varies between runs.
- BM25 retrieval is weak for broad "why" questions; names that appear everywhere add noise. This can affect when user wants to explore more about the plots and high emotional peak of the plays
- English files contain digitisation gaps; those pairs carry a note and are never reported as translator omissions.
- Cast list descriptions were edited by hand for clarity; the original text is kept in `desc_src`.
- Retrieval is lexical: ambiguous words match the wrong sense (example: "what did Nora call Torvald?" vs "what terms of address does Nora use for Helmer?").
- A citation attached to a paraphrase is checked for existence, not for whether the line supports the claim.
- Ellipsis quotes are accepted if every fragment appears verbatim; the fragments are not required to come from the same speech.
- Stage directions are not part of the evidence.
- End-of-act anchoring covers the final act of each play only.
- Character names and forms of address are hand-listed; no fuzzy matching (typos are not recognized).
- Wording varies between runs.
## Setup and run
1. `pip install -r requirements.txt`
2. Download the TEI XML files (link) and put them in `works/` (file names as listed in `plays.py`).
3. Build the data: `python build_all.py`
4. Set the key for this terminal session only (PowerShell): `$env:GEMINI_API_KEY="your-key"`
5. Run: `python chatbot.py` or `python -m streamlit run app.py`

## Sources and licences
- Norwegian originals: *Henrik Ibsens skrifter* (HIS), University of Oslo, TEI XML. The four files used are Hovedtekst editions marked © CC BY-NC 4.0.
- English translations: William Archer's translations, taken from The Multilingual Ibsen, Virtual Ibsen Centre, University of Oslo (https://www.hf.uio.no/is/english/services/virtual-ibsen-centre/multilingual/). Archer is used for all four plays so that the comparison is consistent, and licence not stated in the file header.
- The source XML files and the data derived from them are not included in this repository.
- This is a student project and is not affiliated with the University of Oslo.

## Evaluation
18 hand-written questions, one run, reviewed by hand. The verifier flagged 0 of 18. I wrote 18 questions by hand and ran them through the bot. By manual review, 15 answers were fully satisfactory and 3 were partial (for example, a retrieval miss on a broad "why" question). The quote and citation checker flagged none of the 18 answers. I made a few small fixes after this run and did not re-score them. This is a smoke test, not a benchmark: the questions are few, I wrote and judged them myself, and model output varies between runs.

## Tips for asking
- Name the play and the character. Use concrete words from the text.
- Ask narrow questions: "what terms of address does Nora use for Helmer?" works better than "what did Nora call Torvald?".
- Ask for a passage by its citation ID, for example DH-A2-NO-031.

## Demo
![demo](assets/demo.gif)

## Future work
- Stage directions as evidence; measurable "high point" features per act.
- Embedding rerank; conversation memory for follow-up questions.
