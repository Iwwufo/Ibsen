from characters import card_context, detect_plays, find_characters, load_cards
from chatbot import build_context
from retrieve import PairRetriever
from structure import add_act_end

retriever = PairRetriever()
cards = load_cards()

q = "Why does Nora leave Helmer at the end of A Doll's House?"
found = find_characters(q)
plays = detect_plays(q, found)
pairs = add_act_end(retriever.search(q, k=5, plays=plays or None), q, plays)

print(plays)
print(build_context(pairs))
print(card_context(found, cards))