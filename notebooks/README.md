# Notebooks

## `01_association_practice.ipynb` (reference)

Copie du notebook du cours (`C:\Users\eyram\datamining\`, le 2026-12-05), gardee
telle quelle. C'est la **methodologie de reference** du projet : Apriori sur
`retail_dataset.csv`, encodage one-hot des transactions,
`mlxtend.frequent_patterns.apriori`, puis `association_rules` sur support /
confidence / lift.

Son `pd.read_csv('data/retail_dataset.csv')` pointe vers un CSV absent de ce
depot : les cellules de donnees ne s'executeront pas telles quelles. Le notebook
est conserve pour ses sorties, deja enregistrees.

## `02_pipeline_expliquee.ipynb`

Le projet deroule fonction par fonction, des CSV MovieLens jusqu'au JSON de
recommandation, en suivant l'ordre des cellules du notebook 1. Chaque partie
indique la cellule du notebook de reference dont elle s'inspire, et le fichier
du projet concerne.

Deja execute : les sorties sont enregistrees, il se lit sans rien relancer.

| Partie | Sujet |
|---|---|
| 1 | Imports et chemins |
| 2 | Charger les transactions (format long vs large) |
| 3 | Du format long au one-hot (boucle manuelle, puis `pivot_table`) |
| 4 | Itemsets frequents (`apriori`) |
| 5 | Regles d'association, et pourquoi le lift prime sur la confidence |
| 6 | Le catalogue : traduire les movieId en titres |
| 7 | Les artifacts parquet, et le piege du round-trip numpy |
| 8 | Chargement cote API et index inverse (235 ms -> 6 ms) |
| 9 | Le score de classement |
| 10 | La recommandation pas a pas |
| 11 | Le repli par genre puis popularite |
| 12 | Les affiches TMDB |
| 13 | L'API de bout en bout avec `TestClient` |

Prerequis : les artifacts doivent exister (`python -m pipeline.train_apriori`).

Pour l'executer :

```bash
pip install -r requirements-dev.txt
jupyter lab notebooks/02_pipeline_expliquee.ipynb
```
