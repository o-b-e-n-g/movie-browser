"""Let the classifier label 50 new films, and set aside 25 of them for a blind check.

1. Picks 50 films at random from the CMU corpus: not in the 350, with a plot summary
   of 23 to 378 words (the same range as the 350).
2. Trains the bag-of-words classifier on all 350 hand labels (same setup as the HW3
   notebook) and labels the 50 for type of story and kind of world, with a confidence.
3. Picks 25 of the 50 at random for you to label blind.

Writes:
  data/new_films_50.csv   the 50 films with the classifier's labels and the check flag
  data/verify_25.xlsx     the 25 to check, WITHOUT the classifier's labels

Run from the project folder:  python classifier/label_new_films.py
"""
import html, re, sys
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression

SHEET = "data/labeling_sheet_split.xlsx"
CMU = "data/movie.metadata.tsv"
PLOTS = sys.argv[1] if len(sys.argv) > 1 else "../Projects/MovieSummaries/plot_summaries.txt"
SEED = 202                     # fixed, so the same 50 and 25 come out every run
N_NEW, N_CHECK = 50, 25
MIN_WORDS, MAX_WORDS = 23, 378


def clean(text):
    """Remove leftover Wikipedia markup, same rules as browser/build_films.py."""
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


# ---------- 1. Pick 50 new films ----------
lab = pd.read_excel(SHEET, sheet_name="label")
plots = pd.read_csv(PLOTS, sep="\t", header=None, names=["wiki_id", "summary"], quoting=3)
cmu = pd.read_csv(CMU, sep="\t", header=None, usecols=[0, 2], names=["wiki_id", "title"])
pool = plots.merge(cmu, on="wiki_id")
pool = pool[~pool["wiki_id"].isin(lab["Wiki_ID"])]
pool["summary"] = pool["summary"].map(clean)
words = pool["summary"].str.split().str.len()
pool = pool[(words >= MIN_WORDS) & (words <= MAX_WORDS)]
new = pool.sample(N_NEW, random_state=SEED).reset_index(drop=True)
print(f"Pool: {len(pool)} films. Picked {len(new)}.")

# ---------- 2. Train on the 350 and label the 50 ----------
train_text = lab["Summary"].map(clean)
for facet, col in [("story", "Final category"), ("world", "Kind of world")]:
    vec = CountVectorizer(binary=True, min_df=2, stop_words="english", token_pattern=r"[A-Za-z0-9']+")
    X = vec.fit_transform(train_text)
    clf = LogisticRegression(C=1.0, solver="lbfgs", max_iter=10000, class_weight="balanced")
    clf.fit(X, lab[col])
    proba = clf.predict_proba(vec.transform(new["summary"]))
    new[f"classifier_{facet}"] = clf.classes_[proba.argmax(1)]
    new[f"{facet}_confidence"] = proba.max(1).round(3)

# ---------- 3. Pick 25 for the blind check ----------
check = np.random.default_rng(SEED).choice(len(new), N_CHECK, replace=False)
new["check"] = ""
new.loc[check, "check"] = "Yes"

cols = ["wiki_id", "title", "check", "classifier_story", "story_confidence",
        "classifier_world", "world_confidence", "summary"]
new[cols].to_csv("data/new_films_50.csv", index=False, encoding="utf-8")

# The verification sheet: summaries only, no classifier labels.
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

stories = pd.read_excel(SHEET, sheet_name="codebook")
stories = [c for c in stories["Category"].dropna() if c in set(lab["Final category"])]
worlds = sorted(lab["Kind of world"].unique(), key=lambda w: ["Our world", "Our world, but something impossible happens", "A made-up world"].index(w))

wb = Workbook()
ws = wb.active
ws.title = "verify"
head = ["#", "Wiki_ID", "Title", "Summary", "Your type of story", "Your kind of world", "Notes"]
ws.append(head)
for i, r in enumerate(new.loc[sorted(check)].itertuples(), 1):
    ws.append([i, r.wiki_id, r.title, r.summary, None, None, None])
for c in ws[1]:
    c.font = Font(bold=True)
for col, w in zip("ABCDEFG", [5, 11, 30, 90, 32, 32, 30]):
    ws.column_dimensions[col].width = w
for row in ws.iter_rows(min_row=2):
    for c in row:
        c.alignment = Alignment(wrap_text=True, vertical="top")
ws.freeze_panes = "E2"
lists = wb.create_sheet("lists")
for i, s in enumerate(stories, 1):
    lists.cell(i, 1, s)
for i, w in enumerate(worlds, 1):
    lists.cell(i, 2, w)
lists.sheet_state = "hidden"
for col, ref in [("E", f"lists!$A$1:$A${len(stories)}"), ("F", f"lists!$B$1:$B${len(worlds)}")]:
    dv = DataValidation(type="list", formula1=ref, allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"{col}2:{col}{N_CHECK + 1}")
wb.save("data/verify_25.xlsx")

print("Saved data/new_films_50.csv and data/verify_25.xlsx")
print("\nClassifier labels for the 50:")
print(new["classifier_story"].value_counts().to_string())
print(new["classifier_world"].value_counts().to_string())
