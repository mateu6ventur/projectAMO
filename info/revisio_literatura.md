# Revisió de literatura · Projecte 9: Preus dinàmics en comerç en línia

Autor: Oriol Xifra · 3 de desembre de 2026

## Introducció

La literatura justifica el nostre plantejament: un model de demanda lineal, estimat amb dades de transaccions i amb un límit de preu fixat pel competidor, és el punt de partida clàssic del *dynamic pricing*. Aquesta revisió recull què diuen les fonts principals sobre cinc punts: l'origen i l'ús dels preus dinàmics, els models de demanda, l'estimació amb dades reals, el paper de la competència i el dataset que fem servir. Acaba amb les conseqüències per al nostre model de mig curs.

## 1. Dynamic pricing i revenue management

El *dynamic pricing* consisteix a canviar el preu d'un producte al llarg del temps segons la demanda, l'estoc o la competència. Va néixer en sectors amb capacitat fixa i perible, com les aerolínies, els hotels i l'electricitat, dins de la disciplina coneguda com a *revenue management* ([Talluri i van Ryzin, 2004](https://rd.springer.com/book/10.1007/b139000)).

[Elmaghraby i Keskinocak (2003)](https://econpapers.repec.org/RePEc:inm:ormnsc:v:49:y:2003:i:10:p:1287-1309) expliquen per què el comerç minorista l'ha adoptat. Hi ha tres motius: hi ha més dades de demanda, la tecnologia permet canviar preus fàcilment i existeixen eines de suport a la decisió. Això és just el cas d'una botiga en línia com la nostra o com TikTok Shop.

El treball fundacional de [Gallego i van Ryzin (1994)](https://ideas.repec.org/a/inm/ormnsc/v40y1994i8p999-1020.html) estudia com fixar el preu d'un estoc limitat abans d'una data límit amb demanda aleatòria. Una conclusió útil per a nosaltres és que, quan les vendes són grans, una política de preu fix ben triat ja és gairebé òptima. Per això té sentit començar amb un model setmana a setmana senzill.

A la pràctica, [Ferreira, Lee i Simchi-Levi (2016)](https://dspace.mit.edu/handle/1721.1/101783) van aplicar previsió de demanda i optimització de preus a Rue La La, una botiga de moda en línia. En un experiment de camp, els ingressos del grup de prova van pujar al voltant d'un 9,7% (interval de confiança del 90%: 2,3%–17,8%).

## 2. Models de demanda

La funció de resposta al preu diu quantes unitats es venen a cada preu. [Phillips (Pricing and Revenue Optimization, 2a ed.)](https://www.sup.org/books/business/pricing-and-revenue-optimization/excerpt/table-contents) en presenta les formes habituals al capítol 3 i com estimar-les per regressió al capítol 4:

| Model | Forma | Avantatge | Inconvenient |
| --- | --- | --- | --- |
| Lineal | D(p) = a − b·p | Fàcil d'estimar i d'optimitzar, té solució tancada | Només és realista en un rang de preus limitat |
| Exponencial | D(p) = a·e^(−b·p) | Sempre positiva | No lineal en els paràmetres |
| Elasticitat constant | D(p) = a·p^(−ε) | L'elasticitat ε és directa | Sense costos, l'ingrés no té cap màxim interior |
| Logit | Corba en S | Realista en tot el rang | Més paràmetres, més dades |

Triem el model lineal perquè és el més senzill d'estimar amb poques setmanes de dades i perquè l'ingrés queda com una paràbola amb un màxim únic:

$$
R(p) = p\,(a - b\,p), \qquad p^{*} = \frac{a}{2b}, \qquad D(p^{*}) = \frac{a}{2}
$$

Al preu òptim l'elasticitat val exactament −1, que és la condició clàssica de maximització d'ingressos. La limitació és que la recta només és fiable dins del rang de preus observat a les dades; per això el README restringeix els preus candidats a aquest rang.

## 3. Estimar la demanda amb dades reals

Estimar a i b amb dades històriques és possible, però el resultat és una associació, no un efecte causal net. La literatura assenyala tres problemes que afecten directament el nostre bloc 1:

- **Endogeneïtat del preu.** La botiga no tria el preu a l'atzar: pot apujar-lo quan espera més demanda. Aleshores la regressió barreja l'efecte del preu amb el de la demanda i pot subestimar b.
- **Promocions i acumulació.** [Hendel i Nevo (2006)](https://www.nber.org/papers/w11307) mostren que, amb dades de supermercat, els models estàtics sobreestimen l'elasticitat pròpia al voltant d'un 30%, perquè durant les ofertes els clients compren per acumular. Al nostre dataset hi ha majoristes, i les compres grans a preu de volum poden tenir el mateix efecte.
- **Estacionalitat i tipus de client.** Un producte de regal ven més a prop de Nadal, sigui quin sigui el preu. Si no se'n té en compte, el model atribueix al preu un efecte que és del calendari.

[den Boer (2015)](https://scispace.com/papers/dynamic-pricing-and-learning-historical-origins-current-1wboahqu5o) revisa la línia de recerca que tracta aquesta incertesa: el venedor no coneix la relació entre preu i demanda i l'ha d'anar aprenent mentre fixa preus. Per al nostre projecte n'hi ha prou amb reconèixer que b és una estimació i fer anàlisi de sensibilitat sobre el seu valor.

## 4. La competència i el límit de preu

En comerç en línia els preus dels rivals són visibles i canvien de pressa, així que la competència no es pot ignorar. [Chen, Mislove i Wilson (2016)](https://personalization.ccs.neu.edu/Projects/Amazon) van detectar més de 500 venedors d'Amazon Marketplace (543 en total) que feien servir preus algorítmics, a partir de quatre mesos de dades de 1.641 productes més venuts.

Modelar la reacció del rival és difícil. Al *Dynamic Pricing Challenge* de 2017 ([van de Geer et al., 2018](https://arxiv.org/pdf/1804.03219)), els algorismes es van provar en mercats simulats de duopoli i oligopoli, i el seu rendiment relatiu va canviar molt segons la dinàmica del mercat. Per això nosaltres no modelem la reacció del competidor, sinó que tractem el seu preu cₜ com un límit superior donat, amb escenaris simulats:

$$
p_t^{*} = \min\left( \frac{a_t}{2b},\; c_t,\; p_{\max} \right)
$$

Si el competidor és més barat que aₜ/(2b), la restricció és activa i el preu òptim queda enganxat a cₜ. En aquest cas l'ingrés perdut respecte a l'òptim sense restricció mesura el "cost" de la competència, i és una de les coses que l'anàlisi teòrica ha d'explicar.

## 5. El dataset Online Retail (UCI)

Treballem amb el dataset [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) de la UCI, creat per Daqing Chen (London South Bank University) i publicat amb llicència CC BY 4.0 (DOI 10.24432/C5BW33). Té 541.909 línies de factura d'una botiga en línia britànica, de l'1/12/2010 al 9/12/2011. La botiga ven sobretot articles de regal i molts clients són majoristes.

El dataset es va presentar a [Chen, Sain i Guo (2012)](https://openresearch.lsbu.ac.uk/item/87978), que l'utilitzen per segmentar clients amb el model RFM (recència, freqüència i valor monetari) i *k-means*. És a dir, l'ús original és el màrqueting, no la fixació de preus, i això explica dues limitacions per a nosaltres:

- No hi ha preus de competidors, per això cₜ ha de ser simulat.
- No hi ha dades d'estoc ni del preu anunciat les setmanes sense vendes, per això aquestes setmanes no diuen res sobre la demanda.

## 6. Conclusions per al nostre model

1. **Demanda lineal.** És el model de partida estàndard (Phillips) i permet una solució tancada, p\* = a/(2b). L'hem d'aplicar només dins del rang de preus observat.
2. **Preu setmana a setmana.** Gallego i van Ryzin (1994) justifiquen que una política de preus senzilla sigui gairebé òptima. Ferreira et al. (2016) mostren que aquest tipus d'eina pot millorar ingressos de forma mesurable.
3. **b és una estimació.** Per l'endogeneïtat, les promocions i l'estacionalitat (Hendel i Nevo, 2006; den Boer, 2015), cal fer anàlisi de sensibilitat: què passa amb p\* i amb l'ingrés si b és més gran o més petita.
4. **Competidor com a límit.** Modelar la reacció del rival és massa complex (van de Geer et al., 2018), així que fem servir cₜ com a límit superior en escenaris simulats i mesurem l'ingrés perdut quan la restricció és activa.
5. **Dades.** El dataset UCI és adequat per estimar una associació preu–unitats, però no té preus de competidors ni estoc. Ho hem de dir com a limitació a l'informe i a la presentació.

## Referències

- Chen, D., Sain, S. L., i Guo, K. (2012). [Data mining for the online retail industry: A case study of RFM model-based customer segmentation using data mining](https://openresearch.lsbu.ac.uk/item/87978). *Journal of Database Marketing & Customer Strategy Management*, 19(3), 197–208. doi:10.1057/dbm.2012.17
- Chen, D. (2015). [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) [dataset]. UCI Machine Learning Repository. doi:10.24432/C5BW33
- Chen, L., Mislove, A., i Wilson, C. (2016). [An empirical analysis of algorithmic pricing on Amazon Marketplace](https://www.khoury.northeastern.edu/home/cbw/static/pdf/amazon-www16.pdf). *Proceedings of the 25th International World Wide Web Conference (WWW 2016)*.
- den Boer, A. V. (2015). [Dynamic pricing and learning: Historical origins, current research, and new directions](https://scispace.com/papers/dynamic-pricing-and-learning-historical-origins-current-1wboahqu5o). *Surveys in Operations Research and Management Science*, 20(1), 1–18. doi:10.1016/j.sorms.2015.03.001
- Elmaghraby, W., i Keskinocak, P. (2003). [Dynamic pricing in the presence of inventory considerations: Research overview, current practices, and future directions](https://econpapers.repec.org/RePEc:inm:ormnsc:v:49:y:2003:i:10:p:1287-1309). *Management Science*, 49(10), 1287–1309.
- Ferreira, K. J., Lee, B. H. A., i Simchi-Levi, D. (2016). [Analytics for an online retailer: Demand forecasting and price optimization](https://dspace.mit.edu/handle/1721.1/101783). *Manufacturing & Service Operations Management*, 18(1), 69–88. doi:10.1287/msom.2015.0561
- Gallego, G., i van Ryzin, G. (1994). [Optimal dynamic pricing of inventories with stochastic demand over finite horizons](https://ideas.repec.org/a/inm/ormnsc/v40y1994i8p999-1020.html). *Management Science*, 40(8), 999–1020.
- Hendel, I., i Nevo, A. (2006). [Measuring the implications of sales and consumer inventory behavior](https://www.nber.org/papers/w11307). *Econometrica*, 74(6), 1637–1673.
- Phillips, R. L. (2021). [Pricing and Revenue Optimization](https://www.sup.org/books/business/pricing-and-revenue-optimization/excerpt/table-contents) (2a ed.). Stanford University Press.
- Talluri, K. T., i van Ryzin, G. J. (2004). [The Theory and Practice of Revenue Management](https://rd.springer.com/book/10.1007/b139000). Springer.
- van de Geer, R., den Boer, A. V., et al. (2018). [Dynamic pricing and learning with competition: Insights from the Dynamic Pricing Challenge at the 2017 INFORMS RM & Pricing Conference](https://arxiv.org/pdf/1804.03219). arXiv:1804.03219.
