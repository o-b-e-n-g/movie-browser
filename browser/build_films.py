"""Build films_350.csv (your 350 labels) and films_all.csv (plus the 50 classifier-labelled films) for the browser,
with year, decade, country and film type from CMU and links from Wikidata.

Run from the project folder (the one that holds data/ and browser/):
    python browser/build_films.py
"""
import html, json, re
import pandas as pd

SHEET = "data/labeling_sheet_split.xlsx"
CMU = "data/movie.metadata.tsv"
OUT = "data/films_350.csv"          # your 350 hand-labelled films
OUT_ALL = "data/films_all.csv"      # the 350 plus the 50 classifier-labelled films (the browser uses this)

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
rel = pd.concat([pd.read_csv("data/wikidata_relations.csv"),
                 pd.read_csv("data/wikidata_relations_new50.csv")])  # new 50 pulled 30 Nov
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
detail_by_film = rel.drop_duplicates(["Wiki_ID", "detail"]).groupby("Wiki_ID")["detail"].agg("; ".join)
out["relationship_detail"] = df["Wiki_ID"].map(detail_by_film).fillna("").values
out["labelled_by"] = "You"

assert out["type_of_story"].notna().all() and out["kind_of_world"].notna().all(), "blank labels"
out.to_csv(OUT, index=False, encoding="utf-8")

print("Saved", OUT, "with", len(out), "films")

# ---------- The 50 films labelled by the classifier (classifier/label_new_films.py) ----------
# The 25 you checked show your labels; the other 25 show the classifier's.
new = pd.read_csv("data/new_films_50.csv")
checked = pd.read_csv("data/verify_25_results.csv")[["wiki_id", "your_story", "your_world"]]
new = new.merge(checked, on="wiki_id", how="left").merge(cmu, on="wiki_id", how="left")
is_checked = new["check"].eq("Yes")
assert is_checked.sum() == new["your_story"].notna().sum() == 25, "checked films and your labels don't line up"
nyear = pd.to_numeric(new["date"].astype(str).str[:4], errors="coerce")
ngenres = new["genres"].map(values)
ncountries = new["countries"].map(values)
extra = pd.DataFrame({
    "wiki_id": new["wiki_id"],
    "title": new["title"],
    "year": nyear.astype("Int64"),
    "decade": nyear.map(lambda y: "Unknown" if pd.isna(y) else f"{int(y) // 10 * 10}s"),
    "countries": ncountries.map(lambda c: " | ".join(c) if c else "Unknown"),
    "type_of_story": new["your_story"].where(is_checked, new["classifier_story"]),
    "kind_of_world": new["your_world"].where(is_checked, new["classifier_world"]),
    "secret_revealed": "",
    "fresh_start": "",
    "animated": ngenres.map(lambda g: any(x in ("Animation", "Anime") for x in g)).map({True: "Yes", False: ""}),
    "documentary": ngenres.map(lambda g: "Documentary" in g).map({True: "Yes", False: ""}),
    "short": ngenres.map(lambda g: "Short Film" in g).map({True: "Yes", False: ""}),
    "summary": new["summary"],
    "relationship": new["wiki_id"].map(by_film).fillna("Standalone"),
    "relationship_detail": new["wiki_id"].map(detail_by_film).fillna(""),
    "labelled_by": is_checked.map({True: "Classifier, checked by you", False: "Classifier only"}),
    "classifier_story": new["classifier_story"],
    "classifier_story_confidence": new["story_confidence"],
    "classifier_world": new["classifier_world"],
})
films_all = pd.concat([out, extra], ignore_index=True)
assert films_all["wiki_id"].is_unique, "a film appears twice"
films_all.to_csv(OUT_ALL, index=False, encoding="utf-8")
print("Saved", OUT_ALL, "with", len(films_all), "films:", films_all["labelled_by"].value_counts().to_dict())
for col in ["decade", "type_of_story", "kind_of_world"]:
    print("\n" + col, out[col].value_counts().to_dict())
print("\nrelationship", out["relationship"].str.split(" \\| ").explode().value_counts().to_dict())
print("\nCountry Unknown:", (out["countries"] == "Unknown").sum(),
      "| more than one country:", out["countries"].str.contains(r"\|").sum())
for col in ["secret_revealed", "fresh_start", "animated", "documentary", "short"]:
    print(col, (out[col] == "Yes").sum())
