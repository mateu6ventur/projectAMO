# Informe de mig curs · Projecte 9: Preus dinàmics en comerç en línia

Autor: Oriol Xifra · 3 de desembre de 2026

## 1. Introducció i context

Volem decidir quin preu ha de posar una botiga en línia a un producte cada setmana per maximitzar els ingressos, sense ser més cara que la competència. És el problema 9 de l'assignatura, preus dinàmics en comerç en línia. Plataformes com TikTok Shop o Amazon Marketplace hi són un exemple, perquè hi canviar el preu costa molt poc i els preus dels rivals són visibles.

Aquest primer lliurament cobreix la fase de modelatge: les dades que farem servir, la revisió de literatura, el model matemàtic, un exemple il·lustratiu amb dades reals i l'anàlisi teòrica del model. La implementació en Python es farà al projecte de final de curs.

## 2. Dades

Fem servir el dataset [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) de la UCI (Chen, 2015), que ja és al repositori. Conté 541.909 línies de factura d'una botiga en línia britànica d'articles de regal, de l'1/12/2010 al 9/12/2011. Cada línia té el número de factura, el codi i la descripció del producte, la quantitat, la data, el preu unitari en lliures, el client i el país.

**Neteja.** Apliquem quatre filtres:

| Filtre | Motiu | Línies afectades |
| --- | --- | --- |
| Factures que comencen per "C" | Són cancel·lacions, no vendes | 9.288 |
| Quantitat ≤ 0 | Devolucions i ajustos d'estoc | 10.624 (moltes coincideixen amb les cancel·lacions) |
| Preu ≤ 0 | Regals, errors o ajustos | 2.517 |
| Només Regne Unit i clients registrats | Un sol mercat i compradors identificats | queden 354.321 línies |

Després dels tres primers filtres queden 530.104 línies i 3.922 productes diferents.

**Preu de cada setmana.** Un mateix producte es ven a diversos preus la mateixa setmana, perquè la botiga fa descomptes per volum als majoristes. Per tenir un sol preu per setmana, prenem el *preu estàndard*: el preu que apareix en més línies aquella setmana. Les unitats setmanals són les venudes a aquest preu. Així evitem barrejar el preu de llista amb els descomptes per quantitat.

**Criteris per triar el producte.** Busquem un producte que:

1. Es vengui gairebé totes les setmanes (com a mínim 30 setmanes amb vendes).
2. Tingui almenys dos preus estàndard diferents, cadascun durant 5 setmanes o més.
3. Mostri una relació negativa entre preu i unitats, com espera el model.

Les setmanes sense vendes no s'utilitzen, perquè no sabem quin preu hi havia anunciat ni si hi havia estoc.

## 3. Revisió de literatura

La literatura avala un model senzill de demanda lineal amb un límit de preu fixat pel competidor. Els punts principals són aquests (la versió completa és a [revisio_literatura.md](revisio_literatura.md)):

- **Origen i ús.** El *dynamic pricing* neix al *revenue management* d'aerolínies i hotels (Talluri i van Ryzin, 2004). El comerç minorista l'adopta perquè ara té més dades i pot canviar preus fàcilment (Elmaghraby i Keskinocak, 2003).
- **Polítiques senzilles.** Gallego i van Ryzin (1994) demostren que, quan les vendes són grans, una política de preus senzilla és gairebé òptima. A la pràctica, Ferreira, Lee i Simchi-Levi (2016) van augmentar els ingressos d'una botiga en línia al voltant d'un 9,7% amb optimització de preus.
- **Model de demanda.** La demanda lineal, D(p) = a − b·p, és la forma de partida habitual i dona un preu òptim tancat (Phillips, 2021).
- **Estimar amb dades reals.** El preu no s'assigna a l'atzar, i les promocions i l'estacionalitat poden distorsionar l'estimació de b. Hendel i Nevo (2006) troben que els models estàtics sobreestimen l'elasticitat al voltant d'un 30%. den Boer (2015) revisa com aprendre la demanda mentre es fixen preus.
- **Competència.** Chen, Mislove i Wilson (2016) van detectar 543 venedors amb preus algorítmics a Amazon. Modelar la reacció del rival és complex (van de Geer et al., 2018), per això el tractem com un límit superior.

**Referències principals:** Talluri i van Ryzin (2004), *The Theory and Practice of Revenue Management*, Springer · Elmaghraby i Keskinocak (2003), *Management Science* 49(10) · Gallego i van Ryzin (1994), *Management Science* 40(8) · Ferreira, Lee i Simchi-Levi (2016), *MSOM* 18(1) · Phillips (2021), *Pricing and Revenue Optimization*, 2a ed. · Hendel i Nevo (2006), *Econometrica* 74(6) · den Boer (2015), *Surveys in OR and Management Science* 20(1) · Chen, Mislove i Wilson (2016), WWW 2016 · van de Geer et al. (2018), arXiv:1804.03219 · Chen, Sain i Guo (2012), *J. of Database Marketing & Customer Strategy Management* 19(3).

## 4. Model matemàtic

El model tria un preu per a cada setmana que maximitza els ingressos esperats, amb la demanda lineal i el preu del competidor com a límit.

**Conjunts i índexs**

- t = 1, …, T: setmanes de l'horitzó de planificació.

**Paràmetres**

| Símbol | Significat | D'on surt |
| --- | --- | --- |
| aₜ | Demanda base de la setmana t (unitats si el preu fos 0) | Estimat amb les dades UCI |
| b > 0 | Sensibilitat al preu: unitats que es perden per cada £1 de pujada | Estimat amb les dades UCI |
| cₜ | Preu del competidor de referència la setmana t (£) | Simulat (la UCI no en té) |
| p_min, p_max | Preus mínim i màxim observats per al producte (£) | Dades UCI |

**Variables de decisió**

- pₜ: preu del producte la setmana t (£).

**Funció de demanda**

$$
D_t(p_t) = \max\{0,\; a_t - b\,p_t\}
$$

**Funció objectiu:** maximitzar els ingressos totals.

$$
\max_{p_1,\dots,p_T} \; R = \sum_{t=1}^{T} p_t\,(a_t - b\,p_t)
$$

**Restriccions**

$$
p_t \le c_t, \qquad p_{\min} \le p_t \le p_{\max}, \qquad a_t - b\,p_t \ge 0 \qquad \forall t
$$

La primera restricció manté el preu competitiu. La segona evita extrapolar fora del rang de preus on la recta s'ha estimat. La tercera assegura que la demanda no és negativa.

**Solució.** Com que les setmanes no estan lligades entre si (no hi ha estoc limitat), el problema se separa en T problemes d'una sola variable. Derivant pₜ(aₜ − b·pₜ) i igualant a zero surt el preu òptim sense restriccions, aₜ/(2b). Amb les restriccions, el preu òptim és aquest valor retallat a l'interval permès:

$$
p_t^{*} = \min\left\{ \max\left( \frac{a_t}{2b},\; p_{\min} \right),\; c_t,\; p_{\max} \right\}
$$

## 5. Exemple il·lustratiu amb dades reals

Amb el producte **22115, METAL SIGN EMPIRE TEA** (un rètol metàl·lic decoratiu), el model recomana un preu de **£1,70**, que donaria uns ingressos de **£58,8 per setmana**. És més del doble del que s'ingressava al preu original (£27,4).

**Per què aquest producte.** Compleix els tres criteris de la secció 2: té vendes en 48 setmanes i el seu preu estàndard va canviar de cop la setmana del 4 de juliol de 2011, de £2,95 a £0,79. Això ens dona dos períodes llargs amb preus molt diferents (24 i 23 setmanes), ideals per estimar la sensibilitat al preu.

| Setmana (inici) | Preu estàndard (£) | Unitats venudes |
| --- | --- | --- |
| 06/06/2011 | 2,95 | 3 |
| 13/06/2011 | 2,95 | 2 |
| 20/06/2011 | 2,95 | 1 |
| 27/06/2011 | 2,95 | 18 |
| 04/07/2011 | 0,79 | 78 |
| 11/07/2011 | 0,79 | 60 |
| 18/07/2011 | 0,79 | 69 |
| 25/07/2011 | 0,79 | 96 |

De mitjana, a £2,95 es venien 9,3 unitats per setmana i a £0,79, 53,0 unitats. Hem descartat una única setmana a £2,55, perquè un preu que només apareix una vegada no és representatiu.

**Estimació de la demanda.** Ajustem una recta per mínims quadrats a les 47 setmanes. Surt a ≈ 69,05 i b ≈ 20,26, és a dir:

$$
D(p) = 69\text{,}05 - 20\text{,}26\,p \qquad (R^2 = 0\text{,}47)
$$

Cada lliura de pujada fa perdre unes 20 unitats per setmana. L'R² de 0,47 indica que el preu explica aproximadament la meitat de la variació setmanal de les vendes; la resta és soroll i altres factors.

**Preu òptim sense competidor.** p* = a/(2b) = 69,05/(2 · 20,26) ≈ £1,70, amb una demanda de 34,5 unitats i un ingrés de £58,8 per setmana. Cau dins del rang observat [£0,79, £2,95], així que no extrapolem.

![](ingressos_segons_preu.png)

*Dades UCI Online Retail · producte 22115, clients registrats del Regne Unit, 47 setmanes (des. 2010 – des. 2011) · corba = model ajustat*

**Preu òptim amb un competidor simulat.** Com que la UCI no té preus de competidors, provem tres escenaris de c:

| Preu del competidor c | Preu òptim p* | Ingrés setmanal | Ingrés perdut |
| --- | --- | --- | --- |
| £2,00 | £1,70 (la restricció no actua) | £58,8 | £0,0 |
| £1,50 | £1,50 (restricció activa) | £58,0 | £0,8 |
| £1,00 | £1,00 (restricció activa) | £48,8 | £10,0 |

Quan el competidor és més car que £1,70, no ens afecta. Quan és més barat, hem de baixar fins al seu preu, i la pèrdua creix com més lluny és el seu preu del nostre òptim.

## 6. Anàlisi teòrica

El model és sempre resoluble i té una única solució, perquè l'ingrés és una paràbola còncava. Les seves limitacions principals venen de les dades, no de la matemàtica.

**Viabilitat i unicitat.** La segona derivada de l'ingrés és negativa:

$$
R(p) = a\,p - b\,p^{2}, \qquad R'(p) = a - 2b\,p, \qquad R''(p) = -2b < 0
$$

Per tant, és un problema d'optimització convex (maximitzar una funció còncava en un interval) i qualsevol màxim local és el global. El conjunt de preus permesos és l'interval [p_min, min(c, p_max)]. Només és buit si el competidor és més barat que el preu mínim que podem estudiar (c < p_min); en aquest cas el model diu que no podem competir en preu i cal una decisió de negoci.

**Elasticitat.** L'elasticitat preu de la demanda és ε = −b·p / (a − b·p). Al preu òptim sense restriccions val exactament −1. Al producte de l'exemple, a £2,95 val −6,4 (demanda molt elàstica: convé baixar el preu) i a £0,79 val −0,3 (inelàstica: convé apujar-lo). L'òptim és entre els dos.

**Sensibilitat a b.** El preu òptim baixa quan els clients són més sensibles al preu:

| Sensibilitat b | Preu òptim p* |
| --- | --- |
| 15,2 (−25%) | £2,27 |
| 20,3 (estimada) | £1,70 |
| 25,3 (+25%) | £1,36 |

Un error del 25% en b mou el preu òptim uns 35–60 cèntims. Per això cal tractar b com una estimació i donar un interval, no un sol número.

**Sensibilitat al competidor c.** Quan la restricció és activa (c < p*), l'ingrés perdut és exactament:

$$
R(p^{*}) - R(c) = b\,(p^{*} - c)^{2}
$$

La pèrdua creix amb el quadrat de la distància: un competidor 20 cèntims per sota costa £0,8 per setmana, i un 70 cèntims per sota, £10,0. Seguir un competidor proper surt barat; seguir-ne un de molt agressiu, no.

**Limitacions**

- **Dos nivells de preu.** La recta s'ajusta amb només dos preus. No podem comprovar si la demanda és realment lineal entre £0,79 i £2,95.
- **Estacionalitat.** La rebaixa va coincidir amb la segona meitat de l'any, quan la botiga ven més per Nadal. Part de l'augment de vendes pot ser estacional, i llavors b estaria sobreestimada, com adverteixen Hendel i Nevo (2006).
- **Ingressos, no benefici.** El model no té en compte el cost del producte. Amb costos, el preu òptim seria més alt.
- **Sense estoc.** Suposem que sempre hi ha estoc i que les setmanes són independents.
- **Competidor simulat.** Els escenaris de c són hipotètics; amb dades reals de competidors la conclusió podria canviar.
- **Associació, no causalitat.** L'estimació mostra com es mouen junts preu i vendes, però no aïlla l'efecte causal del preu.

## 7. Conclusions i propers passos

El model de demanda lineal amb límit del competidor és senzill, té solució tancada i ja dona resultats interpretables amb dades reals. Per al producte de l'exemple recomana un preu d'uns £1,70, entre el preu original (£2,95) i el rebaixat (£0,79), amb un ingrés estimat de £58,8 per setmana. Si un competidor ven per sota, el millor és igualar-lo, i la pèrdua és petita mentre el seu preu sigui a prop del nostre òptim.

Aquest resultat s'ha de llegir amb prudència: la sensibilitat al preu b s'ha estimat amb només dos nivells de preu i pot estar inflada per l'estacionalitat.

**Propers passos (projecte de final de curs)**

1. Implementar en Python la neteja de dades, l'agregació setmanal i l'estimació de a i b.
2. Afegir un terme d'estacionalitat a aₜ (per exemple, per mes) i comprovar si b canvia.
3. Validar l'ajust amb les darreres setmanes, que reservarem i no farem servir per estimar.
4. Aplicar el model a més productes i comparar els preus òptims.
5. Generar escenaris de preu del competidor setmana a setmana i mesurar l'ingrés perdut.
6. Si hi ha temps, afegir el cost del producte per maximitzar el benefici en lloc dels ingressos.
