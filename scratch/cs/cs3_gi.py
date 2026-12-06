import sys; sys.path.insert(0, "scratch/cs")
from common import *
import libpysal, esda, warnings; warnings.filterwarnings("ignore")
g = counties().reset_index(drop=True)
g["name"] = g.county_name.str.replace(" County, North Carolina", "")
w = libpysal.weights.Queen.from_dataframe(g, use_index=False); w.transform = "r"
y = "pct_vacant"
lisa = esda.Moran_Local(g[y], w, permutations=999, seed=391)
lab = {1: "High-High", 2: "Low-High", 3: "Low-Low", 4: "High-Low"}
g["lisa"] = [lab[q] if p < 0.05 else "Not significant" for q, p in zip(lisa.q, lisa.p_sim)]
print(g.lisa.value_counts())
gi = esda.G_Local(g[y], w, transform="R", permutations=999, star=True, seed=391)
g["gz"] = gi.Zs; g["gp"] = gi.p_sim
g["gi"] = ["Hot spot" if p < 0.05 and z > 0 else "Cold spot" if p < 0.05 and z < 0 else "Not significant" for z, p in zip(g.gz, g.gp)]
print(g.gi.value_counts())
print(pd.crosstab(g.lisa, g.gi))
for k in ["Hot spot", "Cold spot"]:
    print(k, sorted(g.name[g.gi == k]))
for k in ["High-High", "Low-Low", "Low-High", "High-Low"]:
    print(k, sorted(g.name[g.lisa == k]))
print(g.loc[g.lisa.isin(["Low-High", "High-Low"]) | ((g.lisa != "Not significant") != (g.gi != "Not significant")), ["name", y, "lisa", "gi", "gz", "gp"]].to_string())
order = ["Hot spot", "Cold spot", "Not significant"]
cols = {"Hot spot": "#E41A1C", "Cold spot": "#377EB8", "Not significant": "#F2F2F2"}
present = [k for k in order if (g.gi == k).sum() > 0]
fig, ax = plt.subplots(figsize=(7.6, 3.7))
tmap(ax, g, "gi", colors={k: cols[k] for k in present}, labels=[f"{k} ({(g.gi == k).sum()})" for k in present],
     title="Getis-Ord Gi* Hot and Cold Spots of Vacant Housing (p < 0.05)", legend_title="Gi* result")
import os; os.makedirs("fig", exist_ok=True)
save(fig, "cs3_gi")
