# Projecte 9 · Preus dinàmics en comerç en línia

Volem decidir quin preu hauria de posar una botiga en línia a un producte cada setmana per maximitzar els ingressos esperats. TikTok Shop és un exemple d'on es podria aplicar el model.

## Carpetes

- `dades/` agrupa el fitxer original i les taules preparades.
- `model/` conté els scripts de preparació i optimització, el notebook, les proves i les dependències.
- `info/` recull l’enunciat, el lliurament de mig curs, la revisió de literatura i la gràfica de resultats.

## Dades proposades

La font inicial és [Online Retail (UCI)](https://archive.ics.uci.edu/dataset/352/online%2Bretail), de Daqing Chen (2015). Conté transaccions d'una botiga britànica de comerç en línia entre el desembre de 2010 i el desembre de 2011. Les columnes que necessitem són `InvoiceNo` per identificar cancel·lacions, `StockCode` per identificar productes, `InvoiceDate` per agrupar per setmana, `UnitPrice` per observar preus en lliures i `Quantity` per comptar unitats venudes. Podem filtrar `Country` per treballar amb un sol mercat.

1. Excloure cancel·lacions i files amb preu o quantitat no positius de l'anàlisi de vendes.
2. Triar un producte amb vendes recurrents i diversos preus observats en prou setmanes. Comprovar si hi ha descomptes per volum, perquè les comandes de majoristes poden tenir preus i quantitats molt diferents.
3. Agregar les unitats per setmana. Si en una setmana es cobren diversos preus, comprovar si podem identificar un preu representatiu o si cal restringir la mostra a setmanes amb un preu clar. Les setmanes sense transaccions no revelen quin preu estava anunciat ni si hi havia estoc.
4. Estimar com varien les unitats venudes amb el preu i reservar les darreres setmanes per comprovar l'ajust. Amb aquestes transaccions podem estimar una associació. Factors com les promocions, l'estacionalitat i el tipus de client poden influir en les vendes.

UCI no recull els preus dels competidors. Per al model de mig curs, farem servir escenaris explícits de preu competidor i els identificarem com a simulats. Si podem obtenir una sèrie històrica comparable del mateix producte i període, la podrem incorporar a la implementació.

## Model per a mig curs

- `p_t` és el preu del nostre producte la setmana `t`.
- `D(p_t)` són les unitats esperades a aquest preu. El model ajusta la recta `a − b·p_t` per producte, exigeix `b > 0` i prediu amb `max(0, a − b·p_t)`. El paràmetre `b` indica quant baixa la demanda estimada quan pugem el preu una unitat monetària, mentre la demanda estimada sigui positiva.
- Els ingressos esperats de la setmana són `p_t · D_t(p_t)`. Volem maximitzar la suma d'aquests ingressos.
- Els preus candidats han de ser positius, dins del rang que podem estudiar amb les dades i iguals o inferiors a `c_t`, el preu del competidor de referència aquella setmana.

La revisió de literatura i l'anàlisi teòrica han de justificar la funció de demanda i explicar què passa quan varia la sensibilitat al preu o el límit que imposa el competidor. La guia també demana una presentació de mig curs.

## Anàlisi principal i validació ampliada

La mostra principal és el Regne Unit. Per reproduir-la des de l'Excel i examinar el producte `22342`:

```powershell
python -m pip install -r model/requirements.txt
python model/pipeline_dades.py
python model/preus_dinamics.py --weekly dades/data_neta_uk/taula_setmanal.csv --product 22342 --min-train-weeks 20 --min-distinct-prices 3 --validation-weeks 6 --competitor-price 2 --simulated-competitor --rolling-validation
```

El pipeline escriu a `dades/data_neta_uk`. Amb `--country all` escriu una mostra de tots els mercats a `dades/data_neta_all`. Per a un altre país cal indicar també `--output carpeta`. La carpeta `dades/data_neta` i el notebook mantenen l'anàlisi anterior de tots els mercats. El lector directe `--uci` aplica un filtratge diferent del pipeline, descrit més avall, i els seus resultats no són equivalents als de la taula preparada.

L'opció `--rolling-validation` ajusta successivament amb totes les observacions anteriors a cada bloc de validació de la mida indicada. Informa de les dates, els preus, l'error davant la mediana i l'òptim de cada tall. Un bloc final incomplet queda fora. La selecció del `22342` és exploratòria, feta amb tota la base. El pipeline també elimina compres si hi troba cancel·lacions posteriors, de manera que la neteja pot incorporar informació posterior a cada tall. Per a una validació estricta caldria reconstruir la neteja i seleccionar els productes amb les dades disponibles en cada tall.

El camp `best_fixed_comparison` compara les tres polítiques en les mateixes setmanes viables per a la mediana i el preu dinàmic. El millor preu fix es calcula amb el model entrenat i el límit més baix de les setmanes comparables. Suposa coneguts els límits i les setmanes comparables de l'escenari. Les vendes de validació no intervenen en aquesta selecció. Els ingressos són estimacions del model per a preus alternatius.

Amb la mostra UK i els paràmetres anteriors hi ha dos blocs de validació per al `22342`. Els errors del model són 14,98 i 7,83 unitats, davant 12,83 i 8,50 de la mediana. En el darrer bloc el model millora lleugerament la referència, mentre que en el primer l'error és més alt.

### Referències per al model

- [Online Retail, UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/352/online%2Bretail) descriu la font transaccional i el període de les dades.
- [Fisher, Gallino i Li, Competition-Based Dynamic Pricing in Online Retailing](https://www.tuck.dartmouth.edu/uploads/content/gallino_retail_pricing.pdf) estudia preus de competidors i explica el problema d'estimar sensibilitat al preu amb dades observacionals. Els preus poden estar correlacionats amb canvis de demanda no observats.
- [Cao, Zhao i Wu, Dynamic pricing with Bayesian demand learning and reference price effect](https://doi.org/10.1016/j.ejor.2019.06.033) estudia com l'aprenentatge de la demanda, l'inventari i el preu de referència poden influir en les decisions de preu. El model d'aquest repositori utilitza una corba fixa per fer l'anàlisi inicial.

## Execució del model de comerç

L'entrada del Projecte 9 és `model/preus_dinamics.py`. Cal Python 3.10 o posterior. El lector d'UCI requereix `openpyxl`, que s'instal·la amb la primera comanda.

```powershell
python -m pip install -r model/requirements.txt
python model/preus_dinamics.py --demo
python -m unittest discover -s model -v
```

### Dades de vendes i de competidors

- **Base preparada del projecte.** `--weekly dades/data_neta/taula_setmanal.csv` llegeix directament les columnes `codi_producte,setmana,preu,unitats` generades per `pipeline_dades.py`. Cada fila representa una setmana amb vendes a un únic preu observat. La taula agrega els mercats i cobreix 51 setmanes completes, del 6 de desembre de 2010 al 4 de desembre de 2011.
- **Taula setmanal.** `--weekly vendes.csv` llegeix un CSV UTF-8 separat per comes amb les columnes següents. Cal una fila per producte i setmana. Els codis es llegeixen com a text, la setmana és la data del dilluns, el preu és positiu i les unitats venudes són no negatives. Fes servir el punt decimal.

  ```csv
  producte,setmana,preu_unitari,unitats_venudes
  001,2026-01-05,4.00,80
  001,2026-01-12,6.00,70
  ```

- **Transaccions d'UCI.** `--uci online+retail.zip` llegeix el ZIP del repositori. També es pot passar l'Excel directament. El programa descarta cancel·lacions (factures que comencen per `C`) i transaccions amb preu o quantitat no positius. Suma les unitats per `StockCode` i setmana, i exclou les setmanes amb més d'un preu entre les transaccions vàlides. `excluded_multi_price_weeks` n'indica el recompte per producte. Les setmanes sense transaccions vàlides queden fora de la mostra. `--country "United Kingdom"` limita les transaccions a aquest mercat.
- **Competidor.** Amb `--competitor-price 8`, s'aplica el mateix límit a les setmanes de validació de cada producte. Amb `--competitor-table competidors.csv`, les files de la taula defineixen els escenaris de cada producte, incloses setmanes futures si s'hi especifiquen. El format segueix les mateixes convencions de codis, dates i decimals. El límit ha de ser no negatiu i hi pot haver una sola fila per producte i setmana. Fes servir `--simulated-competitor` quan els preus aportats siguin simulats. `--demo` sense preus aportats genera i etiqueta automàticament dos escenaris simulats.

  ```csv
  producte,setmana,preu_competidor
  001,2026-02-02,8.00
  001,2026-02-09,3.00
  ```

### Ajust i comparació

El programa ordena les observacions de cada producte per setmana. Reserva les últimes dues per a validació i exigeix, per defecte, almenys quatre setmanes i dos preus diferents a l'entrenament. Els arguments `--validation-weeks`, `--min-train-weeks` i `--min-distinct-prices` permeten canviar els llindars. Repeteix `--product Codi` per seleccionar diversos productes. Si omets aquesta opció, el programa processa tots els codis de la font de vendes filtrada.

Per ajustar els llindars per producte, passa `--product-settings ajustos.json`. Les claus opcionals de cada producte són `min_train_weeks`, `validation_weeks` i `min_distinct_prices`. Les claus omeses prenen els valors de la línia d'ordres o els valors per defecte.

```json
{"001": {"min_train_weeks": 8, "validation_weeks": 4}, "002": {"min_distinct_prices": 3}}
```

```powershell
python model/preus_dinamics.py --weekly vendes.csv --competitor-table competidors.csv --product 001 --product 002 --product-settings ajustos.json
```

Cada producte té els seus coeficients `a` i `b`, ajustats per mínims quadrats, i el seu rang admissible, delimitat pels preus mínim i màxim d'entrenament. Amb un model vàlid, el preu dinàmic surt de limitar `a/(2b)` al rang viable. El preu fix és la mediana dels preus setmanals d'entrenament. Si hi ha un nombre parell de setmanes s'escull el valor central inferior. Els càlculs treballen amb preus continus.

### Sortida

El programa escriu JSON a la sortida estàndard. Afegeix `> resultat.json` per desar-lo.

- `validation.mae_units` és l'error absolut mitjà en unitats, calculat amb els preus històrics de les setmanes reservades. `validation.baseline_mae_units` calcula el mateix error quan es prediu sempre la mediana de les unitats d'entrenament. `validation.distinct_prices` mostra quants preus històrics diferents hi ha a la validació.
- `weekly` mostra per setmana el preu del competidor, el preu recomanat, les unitats i els ingressos esperats, i si el límit del competidor canvia la recomanació o impedeix qualsevol preu viable. També mostra la viabilitat del preu fix i els seus ingressos esperats.
- `comparison` suma els ingressos esperats de cada política en les mateixes setmanes, sempre que totes dues siguin viables. Mostra el nombre de setmanes comparables i excloses. Sense setmanes comparables, els totals són `null`.
- `insufficient_weeks`, `insufficient_distinct_prices` i `non_descending_demand` indiquen el motiu pel qual un producte queda sense model ni recomanacions. `no_feasible_price` indica una restricció incompatible amb la política. Si la demanda és zero a tot el rang viable, `zero_demand` indica que s'ha triat el preu viable més baix i que els ingressos esperats són zero.

Els ingressos de les polítiques a preus alternatius són estimacions del model. L'ajust amb UCI mesura una associació que pot reflectir promocions, estacionalitat o composició de la clientela.

### Comprovació amb l'exemple simulat

Amb els preus d'entrenament `[4, 6, 8, 10]` i les vendes `[80, 70, 60, 50]`, s'obté `a = 100` i `b = 5`. Amb el competidor a 8 £, el model recomana 8 £, amb 60 unitats i 480 £ d'ingressos esperats. Amb el competidor a 3 £, la setmana és inviable i queda exclosa de la comparació.

### Ajust amb la base preparada

```powershell
python model/preus_dinamics.py --weekly dades/data_neta/taula_setmanal.csv --product 85015 --min-train-weeks 16 --min-distinct-prices 3 --validation-weeks 6 --competitor-price 2.50 --simulated-competitor
```

El producte `85015` té 48 setmanes amb vendes. Després d'excloure'n 17 amb diversos preus, l'ajust fa servir 25 setmanes amb 4 preus i en reserva 6 per validar. S'obté `a = 87,22` i `b = 32,63`. L'error mitjà és de 38,17 unitats, davant les 63,83 de la predicció constant. Les sis setmanes reservades tenen un mateix preu de 0,65 £, de manera que la validació només comprova la predicció a aquest preu.

Amb el competidor simulat a 2,50 £, l'òptim estimat és d'aproximadament 1,34 £. Aquest preu queda entre dos preus d'entrenament i els ingressos a aquest preu depenen de la forma de la corba ajustada.

### Revisió de la neteja

Les 492.848 transaccions netes coincideixen amb el resultat de reproduir el filtratge de l'Excel. Les agregacions coincideixen per producte i setmana. Les claus setmanals són úniques i els camps que entren al model són complets, amb preus i quantitats positius. De les 95.821 combinacions de producte i setmana amb vendes, 52.027 tenen un sol preu.

Falten 122.932 identificadors de client a les vendes netes. El filtratge de l'Excel troba una compra candidata per a 2.798 de les 9.251 línies de cancel·lació que queden després de deduplicar. Aquestes coincidències corresponen a 2.761 línies de compra diferents: el criteri de data i coincidència exacta pot reutilitzar una compra i deixa fora les devolucions parcials. Les quantitats extremes arriben a 4.800 unitats en una sola línia. L'ajust pot reflectir descomptes per volum i canvis en la composició de la clientela.

### Execució amb dades reals d'UCI

```powershell
python model/preus_dinamics.py --uci online+retail.zip --country "United Kingdom" --product 21135 --min-train-weeks 8 --min-distinct-prices 3 --validation-weeks 4 --competitor-price 3 --simulated-competitor
```

El producte `21135` té 42 setmanes d'entrenament amb 4 preus diferents i 4 setmanes de validació. S'han exclòs 5 setmanes amb més d'un preu. L'ajust dona `a = 32,5560` i `b = 1,2381`, amb un rang d'entrenament d'1,04 £ a 25,49 £. L'error absolut mitjà als preus històrics és de 7,23 unitats.

Amb el competidor simulat a 3 £, la recomanació és de 3 £ a cada setmana de validació, amb 28,84 unitats i 86,53 £ d'ingressos esperats per setmana. El preu fix d'entrenament és d'1,69 £. Les quatre setmanes són comparables i sumen 346,10 £ d'ingressos esperats amb la política dinàmica i 205,93 £ amb la fixa.
