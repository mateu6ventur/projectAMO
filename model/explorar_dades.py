from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

FITXER = Path(__file__).resolve().parents[1] / "dades" / "Online Retail.xlsx"
PRODUCTE = "85015"

#%% 1. Carregar
df = pd.read_excel(FITXER, dtype={"InvoiceNo": str, "StockCode": str})
print(df.shape)
print(df.head().to_string())
print(df.InvoiceDate.min(), "->", df.InvoiceDate.max())

#%% 2. Problemes
cancel = df.InvoiceNo.str.startswith("C")
no_prod = ~df.StockCode.str.match(r"^\d{5}[A-Za-z]*$")
print("Cancel·lacions:", cancel.sum())
print("Quantitat <= 0:", (df.Quantity <= 0).sum())
print("Preu <= 0:", (df.UnitPrice <= 0).sum())
print("Duplicats exactes:", df.duplicated().sum())
print("Codis no estàndard:", no_prod.sum())
print("Sense client:", df.CustomerID.isna().sum())
print(df[no_prod].StockCode.value_counts().head(10))
print(df.nlargest(8, "Quantity")[["InvoiceNo", "StockCode", "Description", "Quantity", "UnitPrice"]].to_string(index=False))

#%% 3. Neteja i setmanes completes
v = df[~cancel & ~no_prod & (df.Quantity > 0) & (df.UnitPrice > 0)].drop_duplicates()
v = v.assign(setmana=v.InvoiceDate.dt.to_period("W").dt.start_time)
v = v[(v.setmana >= "2010-12-06") & (v.setmana < "2011-12-05")]
print("Files netes:", len(v), "| productes:", v.StockCode.nunique(), "| setmanes:", v.setmana.nunique())

#%% 4. Filtre d'un únic preu per setmana
w = v.groupby(["StockCode", "setmana"]).agg(n_preus=("UnitPrice", "nunique"), preu=("UnitPrice", "first"), unitats=("Quantity", "sum")).reset_index()
u = w[w.n_preus == 1]
print("Setmanes-producte amb un únic preu:", round(100 * len(u) / len(w), 1), "%")

resum = pd.DataFrame({"setmanes": w.groupby("StockCode").size(), "utils": u.groupby("StockCode").size()})
rep = u.groupby(["StockCode", "preu"]).size()
resum["preus_repetits"] = rep[rep >= 3].groupby("StockCode").size()
resum = resum.fillna(0).astype(int)
resum["nom"] = v.groupby("StockCode").Description.first()
print("Amb 40 setmanes o més:", (resum.setmanes >= 40).sum())
print("... i 20 útils o més:", ((resum.setmanes >= 40) & (resum.utils >= 20)).sum())
candidats = resum[(resum.setmanes >= 40) & (resum.utils >= 20) & (resum.preus_repetits >= 3)].sort_values("utils", ascending=False)
print("... i 3 preus repetits:", len(candidats))
print(candidats.to_string())

#%% 5. Un producte en detall
p = v[v.StockCode == PRODUCTE]
setm = w[w.StockCode == PRODUCTE]
un = u[u.StockCode == PRODUCTE]
print(resum.loc[PRODUCTE])
print(un.groupby("preu").agg(setmanes=("unitats", "size"), mediana_unitats=("unitats", "median"), primera=("setmana", "min"), ultima=("setmana", "max")))

comandes = p.groupby("setmana").InvoiceNo.nunique()
print("Comandes per setmana (mediana), 1 preu:", comandes[un.setmana].median())
print("Comandes per setmana (mediana), diversos preus:", comandes[setm[setm.n_preus > 1].setmana].median())

#%% 6. Gràfics
moda = p.groupby("setmana").UnitPrice.agg(lambda x: x.mode()[0])
total = p.groupby("setmana").Quantity.sum()

fig, ax = plt.subplots(2, 2, figsize=(12, 8))
ax[0, 0].scatter(un.preu, un.unitats)
ax[0, 0].set(title="Un únic preu", xlabel="Preu (£)", ylabel="Unitats")
ax[0, 1].scatter(moda, total)
ax[0, 1].set(title="Preu més freqüent (totes les setmanes)", xlabel="Preu (£)", ylabel="Unitats")
ax[1, 0].plot(moda.index, moda, marker="o")
ax[1, 0].set(title="Preu més freqüent al llarg del temps", ylabel="Preu (£)")
ax[1, 1].bar(total.index, total, width=5)
ax[1, 1].set(title="Unitats per setmana", ylabel="Unitats")
for a in ax[1]:
    a.tick_params(axis="x", rotation=45)
fig.suptitle(f"{PRODUCTE} - {resum.nom[PRODUCTE]}")
plt.tight_layout()
plt.show()
