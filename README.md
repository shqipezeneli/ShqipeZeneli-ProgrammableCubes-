# ESA SpOC3 — Programmable Cubes

Projekt për lëndën **Dizajni dhe Analiza e Algoritmeve**, me tri instanca: **ISS, JWST dhe Enterprise**. Projekti studion planifikimin e lëvizjeve të kubeve të lidhura në hapësirë dhe kombinon algoritme kërkimi me optimizim heuristik, ruajtje të progresit dhe verifikim me simulatorin zyrtar.

**Për ta hapur punën:** [notebooku kryesor](esa-programmable-cubes-final-26.ipynb). **Për ta testuar shpejt:** [notebooku i verifikimit](Verifikimi_i_Rezultateve.ipynb). Udhëzimet për Kaggle dhe kompjuterin lokal janë më poshtë.

![Rezultatet e tri instancave](vazhdimi_tri_instancave/figures/final/02_rezultatet_perfundimtare.png)

## 1. Tema dhe formulimi i problemit

Programmable Cubes është problem i riorganizimit të një strukture me kube. Nga një konfigurim fillestar duhet të ndërtohet sa më mirë një konfigurim i synuar duke përdorur lëvizjet që pranon simulatori ESA. Këtu ISS, JWST dhe Enterprise janë emra të tri konfigurimeve të problemit.

Çdo kub ka një pozicion me koordinata të plota `(x, y, z)` dhe një tip. Një kub numërohet i saktë kur zë një pozicion të synuar që kërkon po atë tip. **Kubet e të njëjtit tip janë të këmbyeshme**: nuk kërkohet që një ID e caktuar të përfundojë në një pozicion të caktuar.

Planifikimi vështirësohet nga kufizimet gjeometrike dhe strukturore. Një lëvizje duhet të ketë mbështetjen dhe hapësirën e nevojshme, të shmangë përplasjet dhe të respektojë lidhshmërinë sipas rregullave të simulatorit. Prandaj një objektiv i lirë nuk është domosdoshmërisht i arritshëm menjëherë.

Një pengesë e rëndësishme është **pika e artikulimit**: në grafikun e fqinjësisë, largimi i atij kubi do ta ndante strukturën. Në këto raste nevojitet një rrugë alternative lidhjeje, për shembull një urë e përkohshme me kube ndihmëse.

Zgjidhja përfaqësohet me një **kromozom komandash**:

```text
[ID_kubi, ID_komande, ID_kubi, ID_komande, ..., -1]
```

ID-të e komandave janë nga `0` deri në `5`, për rrotullimet në dy drejtime rreth tri boshteve. `-1` shënon përfundimin. Kromozomi ruhet si varg NumPy; fjala “kromozom” përdoret edhe për zgjidhjet që nuk janë prodhuar nga algoritmi evolucionar.

## 2. Funksioni objektiv: çfarë optimizohet?

Simulatori kthen një fitness që **minimizohet**. Duke shënuar me `C` numrin e kubeve të sakta, `N` numrin e përgjithshëm, `L` numrin e hapave të numëruar nga simulatori, `M` kufirin zyrtar të komandave dhe `o` offset-in e instancës, formula në implementimin ESA është:

```text
fitness = - [0.9 × (C/N) + 0.1 × (1 - L/M) - o] / (1 - o)
```

Parametrat e secilës instancë lexohen nga `simulation/problems/<instanca>.json`. Në raportet finale jepet edhe gjatësia e kromozomit në çifte komandash; vlera e fitness-it merret nga ekzekutimi zyrtar, jo nga një përllogaritje zëvendësuese.

Formula shpërblen konfigurimin e saktë dhe penalizon lëvizjet. Për këtë arsye:

- Më shumë kube të sakta zakonisht sjellin përmirësimin kryesor, por kostoja e lëvizjeve duhet kontrolluar.
- Me të njëjtin numër kube të sakta, më pak hapa përmirësojnë fitness-in.
- Edhe me `148/148` kube ISS, fitness-i nuk është domosdoshmërisht `-1`, sepse realizimi ka kosto lëvizjesh.
- Best-i zgjidhet sipas **fitness-it zyrtar**, jo vetëm sipas numrit të kubeve.

## 3. Rezultatet përfundimtare të verifikuara

| Instanca | Kube të sakta | Saktësia | Kube të mbetura | Komanda | Fitness zyrtar |
|---|---:|---:|---:|---:|---:|
| ISS | 148/148 | 100.00% | 0 | 587 | -0.9872316284538508 |
| JWST | 627/643 | 97.51% | 16 | 7246 | -0.9334875703703704 |
| Enterprise | 1445/1472 | 98.17% | 27 | 17328 | -0.95128441314554 |

Këto janë rezultatet e kësaj pune, të rivlerësuara nga konfigurimet fillestare me simulatorin zyrtar. Nuk pretendohet optimalitet global dhe nuk paraqiten si renditje zyrtare në leaderboard. Përqindja e kubeve të sakta dhe fitness-i janë dy matje të ndryshme.

Burimi i tabelës: [final_results.json](vazhdimi_tri_instancave/reports/final_results.json) dhe [final_results.csv](vazhdimi_tri_instancave/reports/final_results.csv). Zgjidhjet konkrete ndodhen te [champions](vazhdimi_tri_instancave/champions).

## 4. Ecuria e punës

Puna u zhvillua gradualisht. Fillimisht u lexuan të dhënat, u kontrolluan tipat e kubeve dhe u mat konfigurimi pa lëvizje. Pastaj u provuan Greedy, Simulated Annealing dhe Beam Search. Këto faza shërbyen për të kuptuar sjelljen e funksionit objektiv dhe kufizimet e kërkimit lokal.

Më pas u shtua planifikimi me BFS, i cili gjen rrugë për një kub kur pjesa tjetër e strukturës mbahet fikse. Kur rrugët direkte nuk mjaftonin, u përdorën zhvendosje të përkohshme, një ose disa ndihmës dhe ura strukturore. Faza të tjera eksploruan degë alternative, riparim të gjendjeve, hyrje te objektivat, A* bashkëpunues dhe kërkim evolucionar memetik. Shkurtimi i komandave u përdor për të përmirësuar koston e zgjidhjes.

Kërkimet e gjata organizohen në seri provash. Çdo provë ka parametra dhe kriter ndalimi; seria mund të vazhdojë nga checkpoint-i i ruajtur. Koha e gjatë nuk garanton përmirësim: kur lagjja e eksploruar nuk jep kandidat më të mirë, best-i mbetet i pandryshuar.

![Progresi i best-it](vazhdimi_tri_instancave/figures/final/01_progresi_i_bestit.png)

Boshti horizontal i kësaj figure tregon përmirësimet e regjistruara, jo sekondat. Një checkpoint është ruajtje e progresit dhe nuk përbën domosdoshmërisht një eksperiment të pavarur.

## 5. Algoritmet: veçoritë dhe roli i tyre

| Algoritmi ose familja | Si punon në këtë projekt | Veçoria kryesore | Kufizimi kryesor |
|---|---|---|---|
| **Greedy** | Provon çiftet kub–komandë dhe shton komandën me përmirësimin më të madh të menjëhershëm. | I thjeshtë dhe i kuptueshëm; përzgjedh përmirësimin më të mirë në lagjen e kontrolluar. | Ndalon kur asnjë lëvizje e vetme nuk përmirëson fitness-in, edhe nëse një sekuencë më e gjatë do të ndihmonte. |
| **Simulated Annealing** | Gjeneron variante dhe mund të pranojë përkohësisht edhe një kandidat më të dobët, sipas temperaturës. | Mund të largohet nga një optimum lokal; për një rritje `Δf`, probabiliteti tipik i pranimit është `exp(-Δf/T)`. | Rezultati varet nga temperatura, mutacionet, fara dhe buxheti; nuk ka garanci optimaliteti në provat e kufizuara. |
| **Beam Search** | Zgjeron disa kandidatë në çdo nivel dhe ruan vetëm një numër të kufizuar prej tyre. | Shqyrton disa vazhdime njëkohësisht, me kontroll të kujtesës. | Mund të heqë herët një degë që do të bëhej e dobishme më vonë. |
| **BFS** | Ndërton grafikun e pozicioneve të arritshme për një kub me kubet e tjera fikse dhe rindërton rrugën. | Jep rrugën më të shkurtër në grafikun e eksploruar me hapa me kosto të barabartë. | Garancia vlen për atë nënproblem; BFS me një kub nuk zgjidh vetë riorganizimin e të gjithë strukturës. |
| **Zhvendosje e përkohshme / gateway** | Parkon kube penguese, lëviz kubin e synuar dhe kërkon rikthim ose riparim sipas tipit. | Hap rrugë që nuk ekzistojnë në konfigurimin e pandryshuar. | Kërkon zgjedhje të përshtatshme të ndihmësve dhe parkimeve; shton komanda. |
| **Ura strukturore dhe scaffold** | Vendos ndihmës që krijojnë lidhje ose mbështetje alternative te burimi, rruga ose destinacioni. | Mundëson trajtimin e kubeve të bllokuara nga lidhshmëria. | Numri i kombinimeve rritet me numrin e ndihmësve. |
| **A* bashkëpunues** | Kërkon në gjendje të përbashkëta të një grupi prej 2–6 kubesh, me funksion vlerësimi të gjendjes. | Mund të koordinojë disa lëvizje që BFS i një kubi nuk i përfaqëson. | Hapësira e gjendjeve rritet shumë shpejt; nuk pretendohet optimalitet për konfigurimet heuristike dhe kufijtë e përdorur. |
| **Degë alternative, perturbim dhe destroy–repair** | Lejon gjendje të ndërmjetme dhe tenton rindërtim ose riparim nga to. | Eksploron jashtë përmirësimit strikt të menjëhershëm. | Një degë mund të shpenzojë kohë pa prodhuar përmirësim të pranueshëm. |
| **Kërkim evolucionar memetik** | Përdor popullatë, përzgjedhje, kryqëzim, mutacion dhe elitizëm mbi receta operatorësh, të kombinuara me kërkim lokal. | Ndryshon mënyrën e planifikimit dhe kombinon operatorë. | Nuk garanton rezultat më të mirë; provat pa përmirësim mbeten pjesë e dokumentimit. |
| **Pruning, heqje ciklesh dhe rishkrim rrugësh** | Provon heqjen e segmenteve ose zëvendësimin e rrugëve me variante më të shkurtra. | Përmirëson fitness-in përmes uljes së komandave, edhe pa rritur numrin e kubeve. | Një segment që duket i tepërt mund të jetë i nevojshëm për lëvizjet pas tij; kandidati duhet rivlerësuar i plotë. |

Te kërkimi evolucionar nuk bashkohen verbërisht dy histori komandash që nisen nga gjendje të papajtueshme. Gjenomi përmban receta operatorësh dhe fara; kromozomi i komandave që prodhohet kontrollohet me simulatorin zyrtar.

Kontrolluesit `continuous_search.py`, `continuation_worker.py` dhe `cooperative_supervisor.py` organizojnë ciklet, ruajtjen dhe vazhdimin. Ata kombinojnë operatorët e mësipërm dhe nuk përfaqësojnë një provë të optimalitetit global.

![Rrjedha e algoritmit hibrid](vazhdimi_tri_instancave/figures/final/06_rrjedha_e_algoritmit.png)

## 6. Analiza e kompleksitetit

Kompleksiteti varet nga numri i kandidatëve, madhësia e grafikut dhe kostoja e simulatorit. Për të mos e trajtuar gabimisht rivlerësimin si veprim me kosto konstante, përdoren këto shënime:

- `N`: numri i kubeve; `L`: gjatësia e sekuencës së komandave.
- `F(N,L)`: kostoja e një rivlerësimi të plotë me simulatorin zyrtar.
- `V`, `E`: pozicionet dhe lidhjet e grafikut të një kërkimi BFS; `Q`: vëllimi i kutisë tredimensionale të eksplorimit.
- `I`: iteracionet; `w`: gjerësia e beam-it; `b`: degëzimi; `d`: thellësia.
- `P`: madhësia e popullatës; `G`: gjeneratat; `h`: numri i ndihmësve; `p`: alternativa parkimi për ndihmës.

| Metoda | Kostoja kohore orientuese | Kujtesa dhe interpretimi |
|---|---|---|
| Greedy | `O(I × 6N × [F(N,L) + L])` | Kandidatët kontrollohen njëri pas tjetrit; kopjimi i kromozomit kushton `O(L)`, përveç kujtesës së simulatorit dhe historisë. |
| Simulated Annealing | `O(I × [F(N,L) + kostoja e mutacionit])` | Ruan kandidatin aktual, best-in dhe historinë; nuk ruan të gjithë pemën e kërkimit. |
| Beam Search | Afërsisht `O(d × [w b F(N,L) + w b log(w b)])`, plus gjenerimi dhe kopjimi i gjendjeve | Kandidatët e një niveli mund të kërkojnë `O(w b (N+L))` hapësirë. |
| BFS i një kubi | `O(V+E)` për përshkimin; në implementimin me vargje përfshihet edhe inicializimi `O(Q+N)` | `O(Q+N)` për matricat, radhën, prindërit dhe strukturën fikse. Me numër të kufizuar komandash për pozicion, `E=O(V)`. |
| Prova me ndihmës | Kostoja për kombinim shumëzuar me numrin e kombinimeve të provuara | Për një përzgjedhje të thjeshtë kombinimet mund të rriten si `O(N^h p^h)`; filtrat dhe buxhetet kufizojnë eksplorimin praktik. |
| A* / kërkim i përbashkët | Për deri në `S` gjendje dhe `E_s` tranzicione, operacionet e radhës me përparësi japin afërsisht `O((S+E_s) log S)`, plus kontrolli i lëvizjeve | Ruan gjendje të vizituara dhe frontierë. Për `k` kube me nga `V` pozicione të mundshme, hapësira teorike mund të arrijë rendin `V^k`. |
| Evolucion memetik | `O(G × P × T_individ)` | `T_individ` përfshin operatorët lokalë dhe verifikimin; ruajtja e recetave është më e vogël se ruajtja e të gjitha gjendjeve të eksploruara. |
| Shkurtim komandash | `O(K × F(N,L))`, plus ndërtimi i kandidatëve | `K` është numri i heqjeve/zëvendësimeve të testuara; jo çdo metodë kontrollon të gjitha nënsekuencat. |

Këto janë kufij dhe modele analitike për pjesët e algoritmit, jo kohë të matura në sekonda. `F(N,L)` nuk është konstante: simulatori përpunon komandat, fqinjësitë dhe lidhshmërinë; numërimi zyrtar i përputhjeve përdor edhe kërkime në lista. Në veçanti, një kontroll i plotë i konfigurimit mund të përfshijë punë kuadratike në `N`.

BFS është linear në madhësinë e grafikut që përshkon, por grafiku i riorganizimit të shumë kubeve mund të jetë shumë i madh. Kjo shpjegon pse zgjerimi nga një kub te disa kube është i kushtueshëm edhe kur përdoret i njëjti parim kërkimi.

## 7. Si ruhet best-i dhe si verifikohet një përmirësim?

Gjendja e përkohshme e një prove mbahet veçmas nga zgjidhja më e mirë e konfirmuar. Kandidatët mund të kalojnë në konfigurime më të dobëta gjatë eksplorimit, por këto nuk zëvendësojnë automatikisht best-in.

Për pranimin e një best-i kontrollohen fitness-i dhe vlefshmëria me simulatorin. Verifikimi përfundimtar nis nga konfigurimi fillestar i instancës dhe kontrollon:

1. Hash-in SHA-256 të skedarit të kromozomit.
2. Tipin dhe formën e vargut, ID-të e kubeve dhe komandave, terminuesin `-1` dhe kufirin e komandave.
3. Fitness-in e kthyer nga simulatori zyrtar.
4. Numrin e pozicioneve me tip të saktë dhe numrin e komandave.
5. Barazinë e pozicioneve finale të rivlerësuara me ato të ruajtura.

Për çdo instancë, folderi `champions/<instanca>/final/` përmban:

| Skedari | Përmbajtja |
|---|---|
| `best.npy` | Kromozomi konkret që ekzekutohet. |
| `final_positions.npy` | Pozicionet që duhet të prodhojë rivlerësimi. |
| `verification.json` | Metrikat dhe hash-i i zgjidhjes së ruajtur. |

Ruajtja në një sesion pune dhe një kopje rezervë jashtë sesionit janë dy gjëra të ndryshme. Për vazhdim të sigurt duhet ruajtur bashkë kromozomi, kodi dhe raporti që i referohet atij; vetëm një pamje e output-it nuk mjafton për të rindërtuar zgjidhjen.

## 8. Ku gjenden kodet, provat dhe të dhënat?

```text
.
├── esa-programmable-cubes-final-26.ipynb   # historia dhe vazhdimi i dokumentuar
├── Verifikimi_i_Rezultateve.ipynb         # test i shkurtër, pa rinisur kërkimin
├── README.md
├── requirements.txt
├── LICENSE.txt
├── SHTO_NE_KAGGLE.py                     # mjet ndihmës për integrimin e rezultateve
└── vazhdimi_tri_instancave/
    ├── ESA_FINAL_MANIFEST.json
    ├── code/                            # implementimet Python
    ├── simulation/                      # burimi ESA dhe të dhënat zyrtare
    │   ├── CubeMoveset.py
    │   ├── programmable_cubes_UDP.py
    │   ├── problems/                    # parametrat JSON të tri instancave
    │   └── data/                        # konfigurimet dhe tipat NumPy
    ├── champions/                       # zgjidhjet përfundimtare
    ├── reports/                         # rezultatet dhe regjistrat e provave
    ├── figures/final/                   # grafikët dhe animacioni
    └── experiments/                     # arkivat e eksperimenteve të përfshira
```

Folderat dhe notebookët e mëparshëm ISS në rrënjë dokumentojnë fazat e hershme. Pika e hyrjes për rezultatet përfundimtare të tri instancave është notebooku kryesor dhe `vazhdimi_tri_instancave/`.

**Kodet kryesore:**

- `greedy.py`, `annealing.py`, `beam.py`: metodat fillestare.
- `bfs_routes.py`, `bfs_search.py`, `followup_bfs.py`: ndërtimi dhe përdorimi i rrugëve BFS.
- `displacement.py`, `gateway.py`, `diverse_gateway.py`: zhvendosjet dhe ndihmësit.
- `scaffold.py`, `multi_bridge.py`, `dual_scaffold.py`, `multi_target_scaffold.py`, `target_corridor.py`: mbështetja dhe urat strukturore.
- `pair_astar.py`, `cooperative_astar.py`: kërkimi i përbashkët i disa kubeve.
- `branch_search.py`, `destroy_repair.py`, `goal_excavation.py`, `elite_branch_repair.py`: degët alternative dhe riparimi.
- `evolutionary_search.py`: implementimi evolucionar memetik.
- `pruning.py`, `prune.py`, `route_compression.py`, `rewrite_routes.py`, `actor_cycles.py`, `typed_cycles.py`: shkurtimi i komandave.
- `runtime.py`: gjendja, rivlerësimi dhe pranimi i checkpoint-eve.
- `final_tools.py`: funksionet `verify_all()` dhe `figures()`.
- `bridge_case.py`, `animate_solution.py`: shembulli real i urës dhe animacioni i riekzekutimit ISS.

**Provat dhe raportet:**

- [experiment_catalog.json](vazhdimi_tri_instancave/reports/experiment_catalog.json): katalogu i rezultateve dhe checkpoint-eve.
- [experiment_summary.json](vazhdimi_tri_instancave/reports/experiment_summary.json): përmbledhja e fazave, parametrave, provave dhe statuseve të ruajtura.
- `ditari_fazave_ISS.csv`, `ditari_fazave_JWST.csv`, `ditari_fazave_Enterprise.csv`: ditarët sipas instancës.
- `ditari_rezultateve_<instanca>.csv`: ecuria e rezultateve të regjistruara.
- [kerkimi_historik_notebook_stdout.txt](vazhdimi_tri_instancave/reports/kerkimi_historik_notebook_stdout.txt) dhe [kerkimi_historik_github_stdout.txt](vazhdimi_tri_instancave/reports/kerkimi_historik_github_stdout.txt): daljet historike të ruajtura të kërkimeve të gjata.
- `official_reference.json`, `official_source_integrity.json`: referencat e integritetit të burimit zyrtar.
- `tested_versions.txt`: versionet e mjedisit të testuar.

Regjistrat mund të përfshijnë nënfaza dhe checkpoint-e të së njëjtës provë; këto nuk numërohen dy herë si eksperimente të pavarura. Një fazë me status të ndërprerë përshkruan atë ekzekutim historik dhe nuk do të thotë se një proces po punon aktualisht. Katalogu përmban metadata; prania e një rreshti nuk garanton që çdo skedar i madh i një sesioni të vjetër është përfshirë në këtë repository.

## 9. Testimi në Kaggle — nga një sesion i pastër

### A. Verifikimi i shpejtë i rezultateve

1. Shkarko repository-n dhe shpaketo ZIP-in në kompjuter.
2. Në Kaggle krijo një notebook të ri testimi dhe importo `Verifikimi_i_Rezultateve.ipynb`.
3. Bashkëngjit si dataset **një paketë finale të plotë**, që përmban `ESA_FINAL_MANIFEST.json` dhe folderat `code`, `simulation`, `champions`, `reports`. Mund të përdoret ZIP-i i plotë i repository-t, i shpaketuar nga Kaggle si dataset. Mos bashkëngjit disa kopje të së njëjtës paketë finale.
4. Përdor sesion Python me CPU; GPU nuk kërkohet nga këto kode. Kontrollo importet e `numpy`, `numba`, `matplotlib` dhe `PIL`. Nëse mungojnë, instalo varësitë e `requirements.txt` në mjedisin e testimit.
5. Ekzekuto **Run All** në këtë notebook të shkurtër. Ai ka tri qeliza kodi: përgatitjen, verifikimin dhe gjenerimin e figurave.
6. Qeliza e parë gjen manifestin dhe kopjon paketën nga Input në një folder të ri Working. Qeliza e dytë duhet të japë pikërisht:

```text
ISS: VERIFIKUAR | 148/148 | fitness -0.9872316284538508 | 587 komanda
JWST: VERIFIKUAR | 627/643 | fitness -0.9334875703703704 | 7246 komanda
Enterprise: VERIFIKUAR | 1445/1472 | fitness -0.95128441314554 | 17328 komanda
```

7. Qeliza e tretë rigjeneron figurat nga të dhënat reale dhe shtyp folderin e tyre. Ky është verifikim dhe vizualizim; nuk rinis kërkimin shumëorësh.
8. Ruaj versionin dhe kontrollo që output-et dhe skedarët e gjeneruar gjenden te versioni i ruajtur. Për ndryshime të rëndësishme mbaj edhe kopje të shkarkuar jashtë sesionit.

### B. Testimi i pjesës përfundimtare në notebookun kryesor

Notebooku kryesor ka **251 qeliza**. Të parat **177** janë ruajtur nga notebooku i punës, në të njëjtin rend; ato përmbajnë histori nga sesione të ndryshme, rikthime dhe kërkime të gjata. Nuk trajtohen si një skript i vetëm që garantohet të ekzekutohet me Run All nga fillimi.

1. Importo `esa-programmable-cubes-final-26.ipynb` në një notebook të ri testimi dhe bashkëngjit të njëjtën paketë finale.
2. Gjej kapitullin **“Vazhdimi i dokumentuar: optimizimi strukturor dhe analiza”**, pas pjesës historike.
3. Zgjidh qelizën e parë të përgatitjes së këtij kapitulli. Në këtë version është qeliza **180**, që fillon me `from pathlib import Path`, pastaj `import sys, json, shutil` dhe `from uuid import uuid4`.
4. Përdor **Run → Run current and after**, që të ekzekutosh pjesën e shtuar deri në fund.
5. Kjo pjesë përgatit paketën, përkufizon implementimet, lexon rezultatet historike, rivlerëson best-et dhe shfaq grafikët. Daljet e provave të ruajtura janë të shënuara si të tilla; leximi i tyre nuk është një ekzekutim i ri i optimizimit.

Përkufizimi `def` ose `class` ngarkon një funksion apo klasë; kërkimi fillon vetëm kur thirret funksioni përkatës. Prandaj një mesazh si “operatori u përkufizua; kërkimi nuk u nis” shpjegon çfarë bëri ajo qelizë dhe nuk mohon ekzekutimet historike të regjistruara.

### C. Nëse shfaqet gabim

| Mesazhi ose situata | Çfarë të kontrollohet |
|---|---|
| “Pritej një paketë finale; u gjetën 0” | Dataset-i duhet të përmbajë manifestin dhe paketën, jo vetëm notebookun ose të dhënat fillestare ESA. |
| “U gjetën 2” ose më shumë paketa | Në notebookun e testimit mbaj bashkëngjitur vetëm një kopje finale. |
| `ModuleNotFoundError` | Kontrollo varësitë dhe ekzekuto fillimisht qelizën e përgatitjes. |
| Hash ose rezultat ndryshe nga ai i ruajtur | Ndal verifikimin dhe kontrollo që kodi, kromozomi dhe raporti vijnë nga e njëjta paketë. Mos ndrysho numrat për ta kaluar kontrollin. |
| Output-i shfaq “truncated” | Hap output-in e plotë ose lexo ditarin në `reports`; ndërfaqja mund të shkurtojë shfaqjen e një daljeje të gjatë. |
| Figura nuk shfaqet në GitHub | Kontrollo që folderi `vazhdimi_tri_instancave/figures/final/` dhe emri i figurës janë ngarkuar bashkë me README-n. |

## 10. Testimi në kompjuterin lokal

Përdor një kopje të shpaketuar të repository-t dhe një mjedis Python të izoluar. Nga rrënja e projektit, në PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install notebook
.\.venv\Scripts\python.exe -m notebook
```

Nëse komanda `python` nuk njihet, përdor rrugën e instalimit tënd Python. Bibliotekat e paketës janë NumPy, Numba, Matplotlib dhe Pillow; `notebook` nevojitet për ndërfaqen lokale Jupyter. Versionet e provuara dokumentohen te `reports/tested_versions.txt`; varësitë në `requirements.txt` japin kufij minimalë.

Hap `Verifikimi_i_Rezultateve.ipynb` nga rrënja e repository-t dhe ekzekuto tri qelizat e kodit. Për verifikim pa ndërfaqen Jupyter mund të përdoret nga e njëjta rrënjë:

```python
from pathlib import Path
import sys

projekti = Path("vazhdimi_tri_instancave").resolve()
sys.path.insert(0, str(projekti / "code"))
from final_tools import verify_all, figures

rezultatet, gjendjet = verify_all(projekti)
folderi = figures(projekti, rezultatet, gjendjet)
print(folderi)
```

Gjenerimi i figurave shkruan te `figures/final/` i kopjes që po ekzekuton. Në ekzekutimin e parë Numba mund të përpilojë funksione dhe Matplotlib të ndërtojë cache të fonteve; kjo nuk është koha e një kërkimi të ri optimizimi.

## 11. Figurat dhe interpretimi i eksperimenteve

Kodi i figurave gjendet te `code/final_tools.py` dhe në pjesën përfundimtare të notebookut kryesor. Figurat gjenerohen nga katalogu, raportet dhe riekzekutimi i zgjidhjeve.

| Figura | Çfarë paraqet |
|---|---|
| `01_progresi_i_bestit.png` | Ecurinë e kubeve të sakta dhe fitness-it në përmirësimet e regjistruara. |
| `02_rezultatet_perfundimtare.png` | Krahasimin përfundimtar të saktësisë, fitness-it dhe komandave. |
| `03_<instanca>_algoritmet.png` | Rezultatet e regjistruara sipas familjeve të metodave, veçmas për secilën instancë. |
| `04_fitness_dhe_komanda.png` | Marrëdhënien mes gjatësisë së zgjidhjes dhe fitness-it. |
| `05_<instanca>_pamje_3D.png` | Konfigurimin fillestar, rezultatin e verifikuar dhe synimin në 3D. |
| `06_rrjedha_e_algoritmit.png` | Rrjedhën e përgatitjes, kërkimit, kontrollit dhe ruajtjes. |
| `07_shembulli_real_i_ures.png` | Një shembull të rindërtuar nga komandat e një prove reale. |
| `08_kontributi_i_operatoreve.png` | Përmirësimet e regjistruara sipas operatorëve. |
| `09_ISS_riorganizimi.gif` | Gjendje të mostrave nga riekzekutimi zyrtar i zgjidhjes ISS. |
| `10_perfitimi_ne_fitness.png` | Përfitimet në funksionin objektiv sipas të dhënave të raportuara. |

![ISS sipas metodave](vazhdimi_tri_instancave/figures/final/03_ISS_algoritmet.png)

![JWST sipas metodave](vazhdimi_tri_instancave/figures/final/03_JWST_algoritmet.png)

![Enterprise sipas metodave](vazhdimi_tri_instancave/figures/final/03_Enterprise_algoritmet.png)

**Si lexohen krahasimet:** metodat kanë vazhduar nga konfigurime dhe buxhete të ndryshme. Një rezultat i një faze përfshin edhe punën e fazave të mëparshme; nuk tregon sa do të arrinte ajo metodë e vetme nga fillimi. Grafikët dokumentojnë ecurinë e projektit dhe nuk përbëjnë garë eksperimentale me kushte të barabarta. Kohët nga kompjuterë ose sesione të ndryshme nuk krahasohen drejtpërdrejt dhe kohët kumulative të checkpoint-eve nuk mblidhen si prova të veçanta.

![Shembulli real i urës](vazhdimi_tri_instancave/figures/final/07_shembulli_real_i_ures.png)

![Pamja 3D e JWST](vazhdimi_tri_instancave/figures/final/05_JWST_pamje_3D.png)

![Riekzekutimi i zgjidhjes ISS](vazhdimi_tri_instancave/figures/final/09_ISS_riorganizimi.gif)

Animacioni paraqet lëvizjet e zgjidhjes së zgjedhur, jo momentet kur kërkimi zbuloi best-e të reja. Për ecurinë e kërkimit përdoren ditarët dhe grafiku i progresit.

## 12. Kufizimet dhe përfundimet

Për ISS u arrit konfigurim plotësisht i saktë dhe më pas u ul numri i komandave. Për JWST dhe Enterprise mbeten përkatësisht 16 dhe 27 kube të pasakta. Hapësira e madhe e kombinimeve dhe varësitë strukturore e bëjnë kërkimin e mëtejshëm të kushtueshëm.

Puna tregon vlerën e kombinimit të planifikimit me BFS, ndryshimeve strukturore dhe shkurtimit të sekuencës. Njëkohësisht, demonstron dallimin mes garancive të një algoritmi në një nënproblem dhe cilësisë heuristike të zgjidhjes së plotë. Provat pa përmirësim janë të dobishme për të identifikuar kufijtë e operatorëve dhe ruhen në dokumentim.

Riekzekutimi i një kromozomi të ruajtur konfirmon rezultatin e tij, por nuk riprodhon automatikisht të gjithë procesin shumëorësh që e zbuloi. Për të përsëritur një eksperiment kërkohen edhe gjendja e nisjes, parametrat, fara, kodi dhe buxheti i asaj prove.

## 13. Burimi dhe licenca

Problemi, rregullat e lëvizjes, simulatori dhe konfigurimet fillestare e të synuara vijnë nga **[ESA SpOC3](https://github.com/esa/SpOC3)**. Të dhënat zyrtare nuk paraqiten si të krijuara nga ky projekt. Implementimet e kërkimit, eksperimentet, analizat dhe organizimi i rezultateve përbëjnë punën e zhvilluar mbi këtë problem.

Të 17 skedarët e simulatorit dhe të dhënave janë krahasuar me referencat e burimit zyrtar; detajet ruhen te `reports/official_reference.json` dhe `reports/official_source_integrity.json`. Shih [LICENSE.txt](LICENSE.txt) për kushtet e licencës GPL-3.0 dhe dokumentimin brenda `simulation/` për burimin përkatës.

