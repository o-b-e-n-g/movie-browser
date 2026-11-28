// BM25 search for the movie browser (INFO 202, Class 18 slides).
//
// score(D, Q) = sum over query words q of
//     IDF(q) * f(q, D) * (k1 + 1) / ( f(q, D) + k1 * (1 - b + b * |D| / avgdl) )
//
//   f(q, D)  how many times word q appears in film D (title + summary)
//   |D|      number of words in film D, after removing stop words
//   avgdl    average |D| over all films
//   IDF(q)   log10(N / n(q)), where N = number of films and n(q) = films that contain q
//            (the IDF from the tf-idf slides)
//   k1 = 1.2, b = 0.75

const K1 = 1.2;
const B = 0.75;

// Harman's S-stemmer: only removes plural endings, so "brothers" matches "brother".
function stem(w) {
  if (w.length > 3 && w.endsWith("ies") && !w.endsWith("eies") && !w.endsWith("aies")) return w.slice(0, -3) + "y";
  if (w.length > 3 && w.endsWith("es") && !w.endsWith("aes") && !w.endsWith("ees") && !w.endsWith("oes")) return w.slice(0, -1);
  if (w.length > 2 && w.endsWith("s") && !w.endsWith("us") && !w.endsWith("ss")) return w.slice(0, -1);
  return w;
}

// Lowercase, split into words, drop stop words, stem.
function tokenize(text, stopwords) {
  const words = String(text).toLowerCase().match(/[a-z0-9]+/g) || [];
  return words.filter(w => !stopwords.has(w)).map(stem);
}

class BM25 {
  constructor(docs, stopwords) {           // docs: array of strings, one per film
    this.stopwords = stopwords;
    this.tf = [];                          // tf[d] = Map(word -> count) for film d
    this.len = [];                         // len[d] = |D|
    const df = new Map();                  // df(word) = number of films containing it
    for (const text of docs) {
      const counts = new Map();
      const toks = tokenize(text, stopwords);
      for (const t of toks) counts.set(t, (counts.get(t) || 0) + 1);
      for (const t of counts.keys()) df.set(t, (df.get(t) || 0) + 1);
      this.tf.push(counts);
      this.len.push(toks.length);
    }
    this.N = docs.length;
    this.avgdl = this.len.reduce((a, b) => a + b, 0) / this.N;
    this.idf = new Map();
    for (const [t, n] of df) this.idf.set(t, Math.log10(this.N / n));
  }

  // Returns [{doc, score}] for every film with score > 0, highest first.
  search(query) {
    const q = tokenize(query, this.stopwords);
    const out = [];
    for (let d = 0; d < this.N; d++) {
      let s = 0;
      for (const t of q) {
        const f = this.tf[d].get(t) || 0;
        if (!f) continue;
        s += this.idf.get(t) * (f * (K1 + 1)) / (f + K1 * (1 - B + B * this.len[d] / this.avgdl));
      }
      if (s > 0) out.push({ doc: d, score: s });
    }
    return out.sort((a, b) => b.score - a.score || a.doc - b.doc);
  }
}

if (typeof module !== "undefined") module.exports = { BM25, tokenize, stem };
