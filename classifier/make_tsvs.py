"""Make the classifier input files from labeling_sheet_split.xlsx.

Each .tsv has two columns and no header: label, then summary (the format the HW3 notebook reads).
films_lookup.csv keeps wiki_id and title for each summary, so predictions can be saved with titles.
"""
import html, re, sys
import pandas as pd

SHEET = sys.argv[1]

def clean(text):
    t = html.unescape(str(text))
    for _ in range(5):
        t = re.sub(r"\{\{[^{}]*\}\}", " ", t)
    t = re.sub(r"^\s*\{\{[^|]*\|[a-z]*", " ", t)      # maintenance tag at the start
    t = re.sub(r"\{\{.*", " ", t, flags=re.S)          # unclosed footnote: drop the rest
    t = re.sub(r"<ref[^}<]*?\}\}", " ", t)                       # citation ending in }}
    t = re.sub(r"<ref[^<]*?Retrieved [\d-]+\.?", " ", t)          # citation ending in a retrieval date
    t = re.sub(r"<ref name[^|<]*\|[a-z]+ ", " ", t)                # citation cut off after its name
    t = re.sub(r"<ref[^>]*>.*?(</ref>|$)", " ", t, flags=re.S)
    t = re.sub(r"\[\[|\]\]", "", t)
    t = re.sub(r"https?://\S+|www\.\S+", " ", t)
    t = re.sub(r"[\t\r\n]+", " ", t)
    t = re.sub(r"\s+([,.;:!?])", r"\1", t)
    t = re.sub(r"\s{2,}", " ", t)
    return t.strip().strip('"').strip()

lab = pd.read_excel(SHEET, sheet_name="label")
lab["summary_clean"] = lab["Summary"].map(clean)
assert lab["summary_clean"].str.len().min() > 50, "a summary came out empty"
assert lab["summary_clean"].is_unique, "two films share a summary"

world_merged = lab["Kind of world"].where(lab["Kind of world"] == "Our world", "Not our world")

def write(labels, path):
    out = pd.DataFrame({"label": labels, "text": lab["summary_clean"]})
    assert out["label"].notna().all(), f"blank labels in {path}"
    out.to_csv(path, sep="\t", header=False, index=False, quoting=3)
    print(path, len(out), "films:", out["label"].value_counts().to_dict())

write(lab["Final category"], "story_350.tsv")
write(lab["Kind of world"], "world_350.tsv")
write(world_merged, "world_350_merged.tsv")

pd.DataFrame({"wiki_id": lab["Wiki_ID"], "title": lab["Title"], "text": lab["summary_clean"],
              "fresh_start": lab["Fresh start"], "secret_revealed": lab["Tag"]}).to_csv("films_lookup.csv", index=False)
print("films_lookup.csv", len(lab))
