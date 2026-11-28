"""Build films_350.csv for the browser: my labels plus year, decade, country and film type from CMU.

Run from the project folder (the one that holds data/ and browser/):
    python browser/build_films.py
"""
import html, json, re
import pandas as pd

SHEET = "data/labeling_sheet_split.xlsx"
CMU = "data/movie.metadata.tsv"
OUT = "data/films_350.csv"

# Films I checked against CMU's Animation genre on 26 Nov and marked as animated
# (not in my "Cartoon or animated" column).
ANIMATED_EXTRA = ["Santa And The Three Bears"]


def clean(text):
    """Remove leftover Wikipedia markup, same rules as classifier/make_tsvs.py."""
    t = html.unescape(str(text))
    for _ in range(5):
        t = re.sub(r"\{\{[^{}]*\}\}", " ", t)
    t = re.sub(r"^\s*\{\{[^|]*\|[a-z]*", " ", t)
    t = re.sub(r"\{\{.*", " ", t, flags=re.S)
    t = re.sub(r"<ref[^}<]*?\}\}", " ", t)
    t = re.sub(r"<ref[^<]*?Retrieved [\d-]+\.?", " ", t)
    t = re.sub(r"<ref name[^|<]*\|[a-z]+ ", " ", t)
    t = re.sub(r"<ref[^>]*>.*?(</ref>|$)", " ", t, flags=re.S)
    t = re.sub(r"\[\[|\]\]", "", t)
    t = re.sub(r"https?://\S+|www\.\S+", " ", t)
    t = re.sub(r"[\t\r\n]+", " ", t)
    t = re.sub(r"\s+([,.;:!?])", r"\1", t)
    t = re.sub(r"\s{2,}", " ", t)
    return t.strip().strip('"').strip()


def values(cell):
    """CMU stores countries and genres as {"id": "name"}; return the names."""
    return list(json.loads(cell).values()) if isinstance(cell, str) else []


lab = pd.read_excel(SHEET, sheet_name="label")
cmu = pd.read_csv(CMU, sep="\t", header=None,
                  names=["wiki_id", "fb_id", "name", "date", "revenue", "runtime",
                         "languages", "countries", "genres"])
df = lab.merge(cmu, left_on="Wiki_ID", right_on="wiki_id", how="left")
assert df["wiki_id"].notna().all(), "some films are not in the CMU metadata"

year = pd.to_numeric(df["date"].astype(str).str[:4], errors="coerce")
genres = df["genres"].map(values)
countries = df["countries"].map(values)

out = pd.DataFrame({
    "wiki_id": df["Wiki_ID"],
    "title": df["Title"],
    "year": year.astype("Int64"),
    "decade": year.map(lambda y: "Unknown" if pd.isna(y) else f"{int(y) // 10 * 10}s"),
    "countries": countries.map(lambda c: " | ".join(c) if c else "Unknown"),
    "type_of_story": df["Final category"],
    "kind_of_world": df["Kind of world"],
    "secret_revealed": df["Tag"].eq("Secret revealed").map({True: "Yes", False: ""}),
    "fresh_start": df["Fresh start"].eq("Yes").map({True: "Yes", False: ""}),
    "animated": (df["Cartoon or animated"].eq("Yes") | df["Title"].isin(ANIMATED_EXTRA)).map({True: "Yes", False: ""}),
    "documentary": genres.map(lambda g: "Documentary" in g).map({True: "Yes", False: ""}),
    "short": genres.map(lambda g: "Short Film" in g).map({True: "Yes", False: ""}),
    "summary": df["Summary"].map(clean),
})

# Relationship to other films, from Wikidata as is (data/wikidata_relations.csv, pulled 26 Nov).
# A film can have more than one value. Films with nothing listed, or not in Wikidata, are Standalone.
rel = pd.read_csv("data/wikidata_relations.csv")
is_film = rel["value_types"].fillna("").str.contains(r"\bfilm\b")
rel["relationship"] = None
rel.loc[rel["property"].isin(["P155", "P156", "P179", "P8345"]), "relationship"] = "Sequel or series"
rel.loc[(rel["property"] == "P144") & is_film, "relationship"] = "Remake"
rel.loc[(rel["property"] == "P144") & ~is_film, "relationship"] = "Based on a book or other work"
names = {"P155": "Follows", "P156": "Followed by", "P179": "Part of", "P8345": "Franchise",
         "P144": "Based on", "P4969": "Remade as"}
rel["detail"] = rel["property"].map(names) + ": " + rel["value_label"].fillna("(no English name)")
order = ["Sequel or series", "Remake", "Based on a book or other work"]
by_film = rel.dropna(subset=["relationship"]).groupby("Wiki_ID")["relationship"].agg(
    lambda v: " | ".join(x for x in order if x in set(v)))
out["relationship"] = df["Wiki_ID"].map(by_film).fillna("Standalone").values
out["relationship_detail"] = df["Wiki_ID"].map(rel.drop_duplicates(["Wiki_ID", "detail"]).groupby("Wiki_ID")["detail"].agg("; ".join)).fillna("").values

assert out["type_of_story"].notna().all() and out["kind_of_world"].notna().all(), "blank labels"
out.to_csv(OUT, index=False, encoding="utf-8")

print("Saved", OUT, "with", len(out), "films")
for col in ["decade", "type_of_story", "kind_of_world"]:
    print("\n" + col, out[col].value_counts().to_dict())
print("\nrelationship", out["relationship"].str.split(" \\| ").explode().value_counts().to_dict())
print("\nCountry Unknown:", (out["countries"] == "Unknown").sum(),
      "| more than one country:", out["countries"].str.contains(r"\|").sum())
for col in ["secret_revealed", "fresh_start", "animated", "documentary", "short"]:
    print(col, (out[col] == "Yes").sum())
