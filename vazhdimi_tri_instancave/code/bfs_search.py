
from time import perf_counter
import numpy as np

from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen, gjej_rrugen


def kerko_bfs(
    vlereso,
    kromozomi_fillestar,
    tipat,
    objektivat,
    tipat_objektiv,
    max_komanda,
    max_grafe=300,
    sekonda=120,
    kur_permiresohet=None
):
    fillimi = perf_counter()

    best = np.asarray(
        kromozomi_fillestar, dtype=np.int64
    ).copy()

    fitness_best, gjendja = vlereso(best)
    fitness_best = float(fitness_best)
    gjendja = gjendja.copy()

    tipat = np.asarray(tipat).reshape(-1)
    tipat_objektiv = np.asarray(tipat_objektiv).reshape(-1)

    caqet = {
        int(t): set(map(tuple, objektivat[tipat_objektiv == t]))
        for t in np.unique(tipat_objektiv)
    }

    grafe = 0
    vleresime = 1
    historia = []
    arsyeja = "Nuk u gjet përmirësim me rrugë direkte."

    def rezultat(arsye):
        return {
            "kromozomi": best.copy(),
            "fitness": fitness_best,
            "vleresime": vleresime,
            "grafe_bfs": grafe,
            "historia": historia.copy(),
            "arsyeja_ndalimit": arsye
        }

    while True:
        if perf_counter() - fillimi >= sekonda:
            arsyeja = "U arrit kufiri kohor i kontrolluar mes grafeve."
            break

        if grafe >= max_grafe:
            arsyeja = "U arrit kufiri i grafeve BFS."
            break

        te_zena = set(map(tuple, gjendja))
        punet = []

        for kubi in kubet_e_levizshme(gjendja):
            tipi = int(tipat[kubi])

            if tuple(gjendja[kubi]) in caqet[tipi]:
                continue

            te_lira = caqet[tipi] - te_zena

            if te_lira:
                largesia = min(
                    int(np.abs(gjendja[kubi] - np.array(g)).sum())
                    for g in te_lira
                )
                punet.append((largesia, kubi, sorted(te_lira)))

        punet.sort(key=lambda pune: (pune[0], pune[1]))
        ndryshoi = False

        for _, kubi, te_lira in punet:
            if (
                grafe >= max_grafe
                or perf_counter() - fillimi >= sekonda
            ):
                break

            pema = nderto_pemen(gjendja, kubi)
            grafe += 1

            historia.append({
                "ngjarja": "graf_bfs",
                "kubi": int(kubi),
                "pozicione_te_arritshme": len(pema[0]),
                "grafi": grafe
            })

            rruget = []

            for objektivi in te_lira:
                rruga = gjej_rrugen(pema, objektivi, kubi)

                if rruga:
                    rruget.append((len(rruga), objektivi, rruga))

            rruget.sort(key=lambda r: (r[0], r[1]))

            for _, objektivi, rruga in rruget:
                komanda_gjithsej = (
                    (len(best) - 1) // 2 + len(rruga)
                )

                if komanda_gjithsej > max_komanda:
                    continue

                kandidat = np.concatenate([
                    best[:-1],
                    np.asarray(rruga, dtype=np.int64).reshape(-1),
                    np.array([-1], dtype=np.int64)
                ])

                fitness_ri, gjendja_re = vlereso(kandidat)
                fitness_ri = float(fitness_ri)
                vleresime += 1

                # Kontrollojmë parashikimin e BFS kundrejt ESA-s.
                parashikimi = gjendja.copy()
                parashikimi[kubi] = objektivi

                if not np.array_equal(parashikimi, gjendja_re):
                    raise RuntimeError(
                        "Rruga BFS nuk përputhet me simulatorin zyrtar."
                    )

                permiresim = fitness_ri < fitness_best - 1e-12

                historia.append({
                    "ngjarja": "rruge_e_vleresuar",
                    "kubi": int(kubi),
                    "objektivi": [int(x) for x in objektivi],
                    "gjatesia_rruges": len(rruga),
                    "fitness": fitness_ri,
                    "pranohet": bool(permiresim)
                })

                if permiresim:
                    best = kandidat.copy()
                    fitness_best = fitness_ri
                    gjendja = gjendja_re.copy()
                    ndryshoi = True

                    if kur_permiresohet is not None:
                        kur_permiresohet(
                            rezultat("Checkpoint gjatë kërkimit."),
                            perf_counter() - fillimi
                        )

                    break

            if ndryshoi:
                # Pas ndryshimit rindërtojmë punët nga gjendja e re.
                break

        if not ndryshoi:
            if grafe >= max_grafe:
                arsyeja = "U arrit kufiri i grafeve BFS."
            elif perf_counter() - fillimi >= sekonda:
                arsyeja = "U arrit kufiri kohor."
            break

    return rezultat(arsyeja)
