"""Turn data/films_all.csv, stopwords.txt, the codebook and the world rules into films_data.js, which the browser and test page load.

A .js file (not .json) so the pages work by double-clicking, with no web server.
Run from the project folder:  python browser/make_data.py
"""
import json
import pandas as pd

films = pd.read_csv("data/films_all.csv", keep_default_na=False)
stopwords = [w for w in open("browser/stopwords.txt", encoding="utf-8").read().split() if w]

# Rule-card text for each type of story, from the codebook tab (rows for the 6 categories).
codebook = pd.read_excel("data/labeling_sheet_split.xlsx", sheet_name="codebook")
codebook = codebook[codebook["S/N"].astype(str).str.fullmatch(r"\d+")]
categories = [{"name": r["Category"],
               "description": r["Short description (browser)"],
               "not_this": r["Not included"]} for _, r in codebook.iterrows()]
assert len(categories) == 6, "expected 6 categories in the codebook tab"
assert set(c["name"] for c in categories) == set(films["type_of_story"]), "codebook names don't match the labels"

# Rule-card text for each kind of world, from the world rules tab.
world = pd.read_excel("data/labeling_sheet_split.xlsx", sheet_name="world rules")
world = world[world["Short description (browser)"].notna()]
worlds = [{"name": r["Value"], "description": r["Short description (browser)"]} for _, r in world.iterrows()]
assert set(w["name"] for w in worlds) == set(films["kind_of_world"]), "world names don't match the labels"

with open("browser/films_data.js", "w", encoding="utf-8") as f:
    f.write("window.FILMS = " + json.dumps(films.to_dict("records"), ensure_ascii=False) + ";\n")
    f.write("window.STOPWORDS = " + json.dumps(stopwords) + ";\n")
    f.write("window.CATEGORIES = " + json.dumps(categories, ensure_ascii=False) + ";\n")
    f.write("window.WORLDS = " + json.dumps(worlds, ensure_ascii=False) + ";\n")
print("Saved browser/films_data.js with", len(films), "films,", len(stopwords), "stop words,", len(categories), "categories and", len(worlds), "worlds")
