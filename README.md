# ESA SpOC3 — Programmable Cubes

Projekt universitar për analizën dhe krahasimin e algoritmave
për instancat ISS, JWST dhe Enterprise.

## Notebooku aktual

[Hap notebookun për tri instancat](esa-programmable-cubes-final-26.ipynb)

Notebookët e tjerë dokumentojnë fazat e mëparshme të punës.

## Rezultatet e ruajtura dhe të verifikuara

| Instanca | Kube të sakta | Komanda | Fitness zyrtar |
|---|---:|---:|---:|
| ISS | 148/148 | 749 | -0.9837078189300412 |
| JWST | 509/643 | 2849 | -0.7184303185185187 |
| Enterprise | 1263/1472 | 6759 | -0.8062898591549296 |

Fitness më i ulët është më i mirë.
Optimaliteti global nuk është provuar.

## Përmbajtja

Gjithë vazhdimi për tri instancat gjendet te
[vazhdimi_tri_instancave](vazhdimi_tri_instancave).

- code: implementimet e algoritmave.
- simulation: simulatori dhe datasetet zyrtare ESA.
- experiments: provat e plota në arkiva ISS.zip, JWST.zip dhe Enterprise.zip.
- champions: zgjidhjet më të mira dhe verifikimet e ruajtura.
- reports: tabelat krahasuese dhe diagnostika.
- figures: grafikët e rezultateve.

Arkivat e eksperimenteve duhen shkarkuar dhe shpaketuar
për të parë parametrat, historitë dhe checkpoint-et.

## Metodat

Greedy Search, Simulated Annealing, Beam Search, BFS,
zhvendosje të përkohshme me kube ndihmëse,
kërkim hibrid dhe shkurtim komandash.

## Burimi zyrtar

Problemi, simulatori dhe datasetet janë nga:
https://github.com/esa/SpOC3

## Statusi

Dokumentimi, figurat shtesë dhe kontrolli i ekzekutimit
nga një kopje e pastër janë ende në finalizim.
