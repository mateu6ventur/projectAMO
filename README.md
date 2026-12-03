# Projecte 9 · Preus dinàmics en comerç en línia

Volem decidir quin preu hauria de posar una botiga en línia a un producte cada setmana per maximitzar els ingressos esperats. TikTok Shop és un exemple d'on es podria aplicar el model.

## Dades proposades

La font inicial és [Online Retail (UCI)](https://archive.ics.uci.edu/dataset/352/online%2Bretail), de Daqing Chen (2015). Conté transaccions d'una botiga britànica de comerç en línia entre el desembre de 2010 i el desembre de 2011. Les columnes que necessitem són `InvoiceNo` per identificar cancel·lacions, `StockCode` per identificar productes, `InvoiceDate` per agrupar per setmana, `UnitPrice` per observar preus en lliures i `Quantity` per comptar unitats venudes. Podem filtrar `Country` per treballar amb un sol mercat.

1. Excloure cancel·lacions i files amb preu o quantitat no positius de l'anàlisi de vendes.
2. Triar un producte amb vendes recurrents i diversos preus observats en prou setmanes. Comprovar si hi ha descomptes per volum, perquè les comandes de majoristes poden tenir preus i quantitats molt diferents.
3. Agregar les unitats per setmana. Si en una setmana es cobren diversos preus, comprovar si podem identificar un preu representatiu o si cal restringir la mostra a setmanes amb un preu clar. Les setmanes sense transaccions no revelen quin preu estava anunciat ni si hi havia estoc.
4. Estimar com varien les unitats venudes amb el preu i reservar les darreres setmanes per comprovar l'ajust. Amb aquestes transaccions podem estimar una associació. Factors com les promocions, l'estacionalitat i el tipus de client poden influir en les vendes.

UCI no recull els preus dels competidors. Per al model de mig curs, farem servir escenaris explícits de preu competidor i els identificarem com a simulats. Si podem obtenir una sèrie històrica comparable del mateix producte i període, la podrem incorporar a la implementació.

## Model per a mig curs

- `p_t` és el preu del nostre producte la setmana `t`.
- `D_t(p_t)` són les unitats esperades a aquest preu. Un primer model és `max(0, a_t − b·p_t)`, amb `b > 0`. El paràmetre `b` indica quant baixa la demanda estimada quan pugem el preu una unitat monetària.
- Els ingressos esperats de la setmana són `p_t · D_t(p_t)`. Volem maximitzar la suma d'aquests ingressos.
- Els preus candidats han de ser positius, dins del rang que podem estudiar amb les dades i iguals o inferiors a `c_t`, el preu del competidor de referència aquella setmana.

La revisió de literatura i l'anàlisi teòrica han de justificar la funció de demanda i explicar què passa quan varia la sensibilitat al preu o el límit que imposa el competidor. La guia també demana una presentació de mig curs.

Els scripts Python existents són una prova amb dades financeres de Yahoo Finance. Les dades del model de comerç en línia es descriuen en aquest document.
