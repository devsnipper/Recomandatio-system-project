# Notebooks

Reference material only — not imported by the API.

- `association_practice.ipynb` — copied from `C:\Users\eyram\datamining\` on 2026-12-05.
  Walkthrough of Apriori on `retail_dataset.csv`: one-hot encoding of transactions,
  `mlxtend.frequent_patterns.apriori`, then `association_rules` with support /
  confidence / lift. The same pattern the real pipeline uses in
  `pipeline/train_apriori.py` (there applied to MovieLens baskets).

Its `pd.read_csv('data/retail_dataset.csv')` path is relative to wherever the
notebook is run from and that CSV is not in this repo, so the data cells won't
execute as-is.
