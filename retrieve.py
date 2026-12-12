import bm25s
import re
from utils_play import normalize
from corpus import load_pairs

def pair_text(pair):
    no= " ".join(s["text"] for s in pair["no"])
    en= " ".join(s["text"] for s in pair["en"])
    return no + " " + en
STOP = {"what","do","does","the","a","an","is","are","was","in","of","to","and","how","who","why","about","mean",
        "og","i","jeg","det","at","en","et","er","som","på","de","med","han","av","ikke","der","så","hva","hvem","om","sier","sin","sine"}

def stem_tokens(text):
    words = re.findall(r"\w+", normalize(text))
    return [w[:5] for w in words if w not in STOP]
class PairRetriever:
    def __init__(self):
        self.pairs=load_pairs()
        tokens = [stem_tokens(pair_text(pair)) for pair in self.pairs]
        self.retriever = bm25s.BM25()
        self.retriever.index(tokens)

    def search(self,query, k=5, plays=None, speakers=None):
        query_tokens=[stem_tokens(query)]
        results, scores = self.retriever.retrieve(query_tokens, k=50)
        found= [self.pairs[int(i)] for i in results[0]]
        if plays:
            found= [p for p in found if p["play"] in plays]
        if speakers:
            mine= [p for p in found
                  if any (s["who"] in speakers for s in p["no"] + p["en"])]
            found=mine + [p for p in found if p not in mine]
        return found[:k]
if __name__ == "__main__":
    r = PairRetriever()
    first = "Why does Nora leave Helmer?"
    follow = "yes, tell me about Helmer's reaction"
    for q in [follow, first + " " + follow]:
        print(q)
        for p in r.search(q, k=5, plays={"dh"}):
            print("  ", p["act"], (p["no"] or p["en"])[0]["idx"], pair_text(p)[:70])    
    for p in r.search("What do the macaroons mean in A Doll's House?", k=5, plays={"dh"}):
        print(p["act"], (p["no"] or p["en"])[0]["idx"], pair_text(p)[:70])