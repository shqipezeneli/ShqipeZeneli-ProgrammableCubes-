Kodet ekzistuese ruhen. Operatorët strukturorë përfshijnë urat me një ose disa ndihmës, zëvendësimin sipas tipit, mbështetjen te burimi dhe destinacioni, perturbimin dhe degët e përkohshme. Shkurtimi përfshin ciklet, BFS dhe A* për 2–6 kube.
runtime.py rivlerëson kandidatët me simulatorin zyrtar dhe ruan checkpoint-e të reja.
final_tools.py verifikon rezultatet dhe rigjeneron figurat.
targeted_peeling.py liron fqinjët e bllokuesve; elite_branch_repair.py vazhdon riparimin nga degët e ruajtura. goal_excavation.py hap hyrjet te objektivat e lira; evolutionary_search.py zbaton popullatën me kryqëzim dhe mutacion. Provat, përfshirë ato pa përmirësim, dokumentohen në raporte.
Për statusin dhe kufizimet e çdo faze shih reports/experiment_summary.json.
Kërkimet janë heuristike; nuk pretendohet optimalitet global.
