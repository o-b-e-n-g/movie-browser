# INFO 202 final project: movie browser

A faceted browser over 400 films from the CMU Movie Summary Corpus: 350 hand-labelled for two facets
(type of story and kind of world), plus 50 labelled by a classifier, 25 of which were checked by hand. It has metadata facets from CMU and Wikidata, and BM25 plot search.

## About this project

_To be written by Yaw._

## Open the browser

Double-click `browser/index.html`. It needs no server and no internet connection.

## Folders

| Folder | What's in it |
|---|---|
| `data/` | `labeling_sheet_split.xlsx` (the master label sheet: labels, codebook, world rules), `films_350.csv` (your 350 labels plus metadata, one row per film), `films_all.csv` (the same plus the 50 classifier-labelled films; the browser uses this), `new_films_50.csv`, `verify_25.xlsx` and `verify_25_results.csv` (the classifier-labelling experiment), CMU `movie.metadata.tsv` and its README, and the Wikidata files (`wikidata_relations.csv`, `wikidata_ids.csv`, `wikidata_query.sparql`) |
| `classifier/` | Bag-of-words logistic regression for both facets: `make_tsvs.py`, the notebook, its input TSVs and prediction CSVs, and `label_new_films.py` (labels 50 new films and picks 25 for a blind check) |
| `clustering/` | K-means and LDA notebooks and their outputs after the category split. `before_split/` holds the earlier clustering run |
| `browser/` | The browser (`index.html`), BM25 search (`bm25.js`), the scripts that build its data, and the BM25 check |
| `evaluation/` | Query set and relevance judgments |

## Rebuild the browser data

Run these from this folder after changing a label or description in `data/labeling_sheet_split.xlsx`:

```
pip install pandas openpyxl
python browser/build_films.py
python browser/make_data.py
```

`build_films.py` joins the label sheet with the CMU metadata and Wikidata and writes `data/films_350.csv`,
then adds the 50 classifier-labelled films (your labels for the 25 you checked) and writes `data/films_all.csv`.
`make_data.py` turns that file, the stop words and the codebook descriptions into `browser/films_data.js`,
which the browser loads.

## Check the BM25 search

```
pip install rank_bm25
python browser/check_bm25.py
```

Then open `browser/test_bm25.html`. It runs the browser's BM25 on the test queries in `browser/test_queries.txt`
and compares the top 10 films and scores with `rank_bm25`. BM25 uses k1 = 1.2, b = 0.75 and IDF = log10(N / n),
over each film's title and summary, with standard English stop words removed and plural endings trimmed.

## Run the classifier and clustering

- Classifier: from inside `classifier/`, run `python make_tsvs.py ../data/labeling_sheet_split.xlsx` to make the TSVs,
  then run `EObeng_facet_classifiers.ipynb` on each TSV.
- Clustering and topic model: run the notebooks in `clustering/`. They read `../data/labeling_sheet_split.xlsx`.

## Sources

- CMU Movie Summary Corpus (David Bamman, Brendan O'Connor and Noah A. Smith):
  https://www.cs.cmu.edu/~ark/personas/
- Wikidata, queried through https://query.wikidata.org on 26 Nov 2026
