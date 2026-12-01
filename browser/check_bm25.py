"""Check the browser's BM25 against rank_bm25, a standard Python BM25 library.

rank_bm25 scores each film with the same formula as bm25.js. Its own IDF is a different
variant, so we swap in the IDF from the class slides, log10(N / n). Everything else
(term frequency, k1, b, document length) is the library's own code.

Writes browser/expected_bm25.js. Open browser/test_bm25.html to compare it with bm25.js.

Run from the project folder:
    pip install rank_bm25
    python browser/check_bm25.py
"""
import json, math, re
import pandas as pd
from rank_bm25 import BM25Okapi

K1, B, TOP = 1.2, 0.75, 10

films = pd.read_csv("data/films_all.csv", keep_default_na=False)
stopwords = set(open("browser/stopwords.txt", encoding="utf-8").read().split())
queries = [q.strip() for q in open("browser/test_queries.txt", encoding="utf-8")
           if q.strip() and not q.startswith("#")]


def stem(w):  # Harman S-stemmer, same rules as bm25.js
    if len(w) > 3 and w.endswith("ies") and not w.endswith(("eies", "aies")):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("es") and not w.endswith(("aes", "ees", "oes")):
        return w[:-1]
    if len(w) > 2 and w.endswith("s") and not w.endswith(("us", "ss")):
        return w[:-1]
    return w


def tokenize(text):
    return [stem(w) for w in re.findall(r"[a-z0-9]+", str(text).lower()) if w not in stopwords]


class CourseBM25(BM25Okapi):
    def _calc_idf(self, nd):  # IDF from the slides: log10(N / n)
        for word, n in nd.items():
            self.idf[word] = math.log10(self.corpus_size / n)


docs = [tokenize(t + " " + s) for t, s in zip(films["title"], films["summary"])]
bm25 = CourseBM25(docs, k1=K1, b=B)

expected = {}
for q in queries:
    scores = bm25.get_scores(tokenize(q))
    order = sorted(range(len(scores)), key=lambda d: (-scores[d], d))
    top = [{"doc": d, "score": round(float(scores[d]), 6)} for d in order[:TOP] if scores[d] > 0]
    expected[q] = top
    print(f"\n{q}")
    for r in top[:5]:
        print(f"   {r['score']:.3f}  {films['title'][r['doc']]}")

with open("browser/expected_bm25.js", "w", encoding="utf-8") as f:
    f.write("window.EXPECTED = " + json.dumps(expected) + ";\n")
print("\nSaved browser/expected_bm25.js. Now open browser/test_bm25.html.")
