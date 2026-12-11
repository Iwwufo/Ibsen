import bm25s
import re
from utils import normalize, cite_id, load_json
def pair_text(pair):
    return " ".join(s["text"] for s in pair["no"]) + " " + " ".join(s["text"] for s in pair["en"])
aligned = load_json("data/aligned.json")
def stem_tokens(text):
    words=re.findall(r"\w+",normalize(text))
    return [w[:5] for w in words]
print(stem_tokens("Hva sier Nora om hemmeligheten sin?"))
class PairRetriever:
    def __init__(self, path="data/aligned.json"):
        self.pairs=load_json(path)
        self.texts = [normalize(pair_text(pair)) for pair in self.pairs]
        tokens = [stem_tokens(t) for t in self.texts]
        self.retriever = bm25s.BM25()
        self.retriever.index(tokens)

    def search(self,query, k=5):
        q = normalize(query)
        query_tokens=[stem_tokens(query)]
        results, scores = self.retriever.retrieve(query_tokens, k=k)
        return [self.pairs[int(i)] for i in results[0]]


