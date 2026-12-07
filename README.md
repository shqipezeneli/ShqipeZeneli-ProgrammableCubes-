# ESA SpOC3 — Programmable Cubes

Projekt për Dizajnin dhe Analizën e Algoritmeve: ISS, JWST dhe Enterprise.

## Notebooku dhe rezultatet

[Notebooku kryesor](esa-programmable-cubes-final-26.ipynb) ruan të gjitha 177 qelizat e skedarit të punës të dërguar, në të njëjtin rend, dhe shton vazhdimin në fund. 163 qelizat e versionit të mëparshëm në GitHub kanë të njëjtin kod si fillimi i kësaj historie.

| Instanca | Kube të sakta | Komanda | Fitness zyrtar |
|---|---:|---:|---:|
| ISS | 148/148 | 587 | -0.9872316284538508 |
| JWST | 627/643 | 7246 | -0.9334875703703704 |
| Enterprise | 1445/1472 | 17328 | -0.95128441314554 |

Fitness më i ulët është më i mirë. Optimaliteti global nuk është provuar; këto nuk janë pozicione zyrtare në leaderboard.

## Ekzekutimi nga një sesion i pastër

Për verifikim të shpejtë dhe rigjenerim figurash, ekzekuto [Verifikimi_i_Rezultateve.ipynb](Verifikimi_i_Rezultateve.ipynb). Nuk nis kërkim të gjatë. Kodi kontrollon hash-et, rivlerëson kromozomet me simulatorin zyrtar dhe krahason fitness-in, kubet e sakta dhe pozicionet finale.

Notebooku kryesor përmban historinë e sesioneve, rikthimet dhe prova të gjata. Qelizat historike nuk janë një skript i vetëm për Run All. Kapitulli i shtuar në fund ka përgatitje dhe verifikim të pavarur nga variablat e vjetra. Notebookët e tjerë në rrënjë ruhen si faza të mëparshme të projektit.

Në kompjuter, instalo bibliotekat e requirements.txt dhe hape notebookun nga rrënja e repository-t. Në Kaggle bashkëngjit kopjen e plotë të repository-t ose paketën e plotë si dataset. Qeliza e përgatitjes krijon kopje të re në Working; dataset-i nuk mbishkruhet.

## Algoritmet dhe ecuria

Greedy, Simulated Annealing dhe Beam Search ndërtojnë fazat fillestare. BFS kërkon rrugë të vlefshme me kubet e tjera fikse. Zhvendosjet me ndihmës dhe urat strukturore hapin rrugë për kube që më parë ishin pika artikulimi. Gjendjet e përkohshme lejojnë eksplorim jashtë përmirësimit të menjëhershëm. Shkurtimi i cikleve dhe rishkrimi me BFS ulin komandat.

Gjendja e provës dhe best-i ruhen veçmas. Një kandidat promovohet vetëm pas rivlerësimit të plotë nga konfigurimi fillestar. Parametrat, farat, hash-et dhe provat pa përmirësim mbeten në raporte.

Grafikët sipas metodës përfaqësojnë faza që nisen nga gjendje të ndryshme. Nuk pretendohet krahasim me buxhet të barabartë. Kohët janë intervale muri të mjediseve përkatëse, mund të përfshijnë pauza dhe nuk duhen mbledhur nga checkpoint-e kumulative.

## Struktura e vazhdimit

- [code](vazhdimi_tri_instancave/code): implementimet ekzistuese dhe shtesat e optimizimit.
- [simulation](vazhdimi_tri_instancave/simulation): simulatori dhe datasetet zyrtare.
- [champions](vazhdimi_tri_instancave/champions): kromozomet, pozicionet finale dhe verifikimet.
- [reports](vazhdimi_tri_instancave/reports): rezultatet, katalogu i provave, analiza dhe kontrollet.
- [figures/final](vazhdimi_tri_instancave/figures/final): progresi, algoritmet, pamjet 3D dhe shembulli real i urës.
- [experiments](vazhdimi_tri_instancave/experiments): arkivat e provave dhe checkpoint-eve.

Burimi i problemit, simulatorit dhe dataseteve është [ESA SpOC3](https://github.com/esa/SpOC3), me licencë GPL-3.0. Të 17 skedarët u krahasuan me hash-et e burimit zyrtar. Versionet e testuara dhe kufijtë e verifikimit dokumentohen te reports.
