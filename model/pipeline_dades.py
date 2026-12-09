import argparse
import pandas as pd
from pathlib import Path

DADES = Path(__file__).resolve().parents[1] / "dades"
FITXER = DADES / "Online Retail.xlsx"
parser = argparse.ArgumentParser(description="Prepara les vendes setmanals d'Online Retail.")
parser.add_argument("--country", default="United Kingdom", help="mercat; usa 'all' per incloure tots els països")
parser.add_argument("--output", type=Path, help="carpeta de sortida")
args = parser.parse_args()
if args.output is None and args.country not in ("United Kingdom", "all"):
    parser.error("indica --output per a aquest mercat")
SORTIDA = args.output or DADES / ("data_neta_all" if args.country == "all" else "data_neta_uk")
SORTIDA.mkdir(exist_ok=True)

df = pd.read_excel(FITXER, dtype={"InvoiceNo": str, "StockCode": str})
df["StockCode"] = df.StockCode.str.upper()
passos = [("Fitxer original", len(df))]

if args.country != "all":
    df = df[df.Country == args.country]
    if df.empty:
        parser.error(f"no hi ha transaccions per al mercat {args.country!r}")
    passos.append((f"Mercat: {args.country}", len(df)))

df = df.drop_duplicates()
passos.append(("Sense duplicats exactes", len(df)))

# compres anul·lades després: mateix client, producte, preu i quantitat
claus = ["Country", "CustomerID", "StockCode", "UnitPrice", "Quantity"]
es_c = df.InvoiceNo.str.startswith("C")
compres = df[~es_c & df.CustomerID.notna() & (df.Quantity > 0)].reset_index().sort_values("InvoiceDate")
anul = df[es_c & df.CustomerID.notna()].assign(Quantity=lambda x: -x.Quantity).sort_values("InvoiceDate")
parelles = pd.merge_asof(anul, compres[claus + ["InvoiceDate", "index"]], on="InvoiceDate", by=claus)
anulades = parelles["index"].dropna().drop_duplicates()
df = df.drop(anulades)
passos.append(("Sense compres anul·lades després", len(df)))

df = df[~df.InvoiceNo.str.startswith("C")]
passos.append(("Sense factures de cancel·lació", len(df)))

df = df[(df.Quantity > 0) & (df.UnitPrice > 0)]
passos.append(("Sense quantitats ni preus <= 0", len(df)))

df = df[df.StockCode.str.match(r"^\d{5}[A-Z]*$")]
passos.append(("Només codis de producte", len(df)))

df = df.assign(setmana=df.InvoiceDate.dt.to_period("W").dt.start_time)
df = df[(df.setmana >= "2010-12-06") & (df.setmana < "2011-12-05")]
passos.append(("Només setmanes completes", len(df)))

neteja = pd.DataFrame(passos, columns=["pas", "files"])
neteja["eliminades"] = (-neteja.files.diff()).fillna(0).astype(int)

claus = ["StockCode", "setmana"]
w = df.groupby(claus).agg(unitats=("Quantity", "sum"), n_comandes=("InvoiceNo", "nunique"), n_preus=("UnitPrice", "nunique"))
frequent = df.groupby(claus + ["UnitPrice"]).size().rename("linies").reset_index()
frequent = frequent.sort_values("linies", ascending=False, kind="stable").drop_duplicates(claus)
w["preu_frequent"] = frequent.set_index(claus).UnitPrice
w = w.reset_index().rename(columns={"StockCode": "codi_producte"})

unic = w[w.n_preus == 1].rename(columns={"preu_frequent": "preu"})
unic = unic[["codi_producte", "setmana", "preu", "unitats"]]

resum = pd.DataFrame({"setmanes_amb_vendes": w.groupby("codi_producte").size(),
                      "setmanes_utils": unic.groupby("codi_producte").size(),
                      "preus_diferents": unic.groupby("codi_producte").preu.nunique()})
rep = unic.groupby(["codi_producte", "preu"]).size()
resum["preus_repetits"] = rep[rep >= 3].groupby("codi_producte").size()
resum = resum.fillna(0).astype(int)
resum.insert(2, "setmanes_excloses", resum.setmanes_amb_vendes - resum.setmanes_utils)
resum.insert(0, "nom", df.groupby("StockCode").Description.first())
resum["candidat"] = (resum.setmanes_amb_vendes >= 40) & (resum.setmanes_utils >= 20) & (resum.preus_repetits >= 3)
resum = resum.sort_values(["candidat", "setmanes_utils"], ascending=False).rename_axis("codi_producte")

df.to_csv(SORTIDA / "vendes_netes.csv", index=False)
unic.to_csv(SORTIDA / "taula_setmanal.csv", index=False)
w.to_csv(SORTIDA / "taula_setmanal_completa.csv", index=False)
resum.to_csv(SORTIDA / "resum_productes.csv")
neteja.to_csv(SORTIDA / "resum_neteja.csv", index=False)

print(neteja.to_string(index=False))
print("Setmanes-producte:", len(w), "| amb un únic preu:", len(unic), "| excloses:", len(w) - len(unic))
print("Candidats:", resum.candidat.sum())
print(resum[resum.candidat].head(10).to_string())
if "85015" in resum.index:
    print(resum.loc[["85015"]].to_string())
