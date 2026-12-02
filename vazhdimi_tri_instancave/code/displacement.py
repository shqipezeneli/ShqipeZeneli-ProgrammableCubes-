
from time import perf_counter
import numpy as np

from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen, gjej_rrugen


def provo_zhvendosjen(
    vlereso,
    kromozomi_fillestar,
    tipat,
    objektivat,
    tipat_objektiv,
    max_komanda,
    sekonda=90,
    max_grafe=300,
    max_ndihmes=16,
    max_parqe=4,
    max_aktore=8
):
    """Kërkon një përmirësim duke përdorur një kub ndihmës."""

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

    historia = []
    grafe = 0
    vleresime = 1

    def rezultat(arsye):
        return {
            "kromozomi": best.copy(),
            "fitness": fitness_best,
            "vleresime": vleresime,
            "grafe_bfs": grafe,
            "historia": historia.copy(),
            "arsyeja_ndalimit": arsye
        }

    def ka_buxhet():
        return (
            grafe < max_grafe
            and perf_counter() - fillimi < sekonda
        )

    def pema(pozicionet, kubi):
        nonlocal grafe
        tree = nderto_pemen(pozicionet, kubi)
        grafe += 1
        historia.append({
            "ngjarja": "graf_bfs",
            "kubi": int(kubi),
            "pozicione_te_arritshme": len(tree[0]),
            "grafi": grafe
        })
        return tree

    gabim = [
        a for a in range(len(gjendja))
        if tuple(gjendja[a]) not in caqet[int(tipat[a])]
    ]

    ndihmesit = kubet_e_levizshme(gjendja)

    # Fillimisht shqyrtojmë ndihmësit e vendosur gabim.
    ndihmesit.sort(key=lambda a: (
        tuple(gjendja[a]) in caqet[int(tipat[a])],
        a
    ))

    for ndihmesi in ndihmesit[:max_ndihmes]:
        if not ka_buxhet():
            return rezultat("U arrit kufiri i kërkimit.")

        pema_ndihmesit = pema(gjendja, ndihmesi)
        origjina = tuple(gjendja[ndihmesi])

        ishte_sakte = (
            origjina in caqet[int(tipat[ndihmesi])]
        )

        parqet = [
            tuple(p) for p in pema_ndihmesit[0]
            if tuple(p) != origjina
        ]

        # Provojmë fillimisht zhvendosje të afërta.
        parqet.sort(key=lambda p: (
            sum(abs(p[k] - origjina[k]) for k in range(3)),
            p
        ))

        for parkimi in parqet[:max_parqe]:
            if not ka_buxhet():
                return rezultat("U arrit kufiri i kërkimit.")

            rruga_pare = gjej_rrugen(
                pema_ndihmesit, parkimi, ndihmesi
            )

            if not rruga_pare:
                continue

            mesi = gjendja.copy()
            mesi[ndihmesi] = parkimi

            te_levizshem = set(kubet_e_levizshme(mesi))
            te_zena = set(map(tuple, mesi))

            aktoret = [
                a for a in gabim
                if a != ndihmesi and a in te_levizshem
            ]

            for aktori in aktoret[:max_aktore]:
                if not ka_buxhet():
                    return rezultat("U arrit kufiri i kërkimit.")

                te_lira = caqet[int(tipat[aktori])] - te_zena

                if not te_lira:
                    continue

                pema_aktorit = pema(mesi, aktori)
                rruget = []

                for objektivi in sorted(te_lira):
                    rruga = gjej_rrugen(
                        pema_aktorit, objektivi, aktori
                    )
                    if rruga:
                        rruget.append((
                            len(rruga), objektivi, rruga
                        ))

                rruget.sort(key=lambda r: (r[0], r[1]))

                for _, objektivi, rruga in rruget[:2]:
                    if not ka_buxhet():
                        return rezultat("U arrit kufiri i kërkimit.")

                    fundi = mesi.copy()
                    fundi[aktori] = objektivi
                    levizjet = rruga_pare + rruga

                    if ishte_sakte:
                        if ndihmesi not in kubet_e_levizshme(fundi):
                            continue

                        if not ka_buxhet():
                            return rezultat("U arrit kufiri i kërkimit.")

                        pema_kthimit = pema(fundi, ndihmesi)
                        kthimi = gjej_rrugen(
                            pema_kthimit, origjina, ndihmesi
                        )

                        if kthimi is None:
                            continue

                        levizjet += kthimi
                        fundi[ndihmesi] = origjina

                    numri_komandave = (
                        (len(best) - 1) // 2 + len(levizjet)
                    )

                    if numri_komandave > max_komanda:
                        continue

                    kandidat = np.concatenate([
                        best[:-1],
                        np.asarray(
                            levizjet, dtype=np.int64
                        ).reshape(-1),
                        np.array([-1], dtype=np.int64)
                    ])

                    fitness_ri, gjendja_re = vlereso(kandidat)
                    fitness_ri = float(fitness_ri)
                    vleresime += 1

                    if not np.array_equal(fundi, gjendja_re):
                        raise RuntimeError(
                            "Parashikimi nuk përputhet me simulatorin ESA."
                        )

                    permiresim = fitness_ri < fitness_best - 1e-12

                    historia.append({
                        "ngjarja": "sekuence_e_vleresuar",
                        "ndihmesi": int(ndihmesi),
                        "aktori": int(aktori),
                        "parkimi": [int(x) for x in parkimi],
                        "objektivi": [int(x) for x in objektivi],
                        "komanda_te_shtuara": len(levizjet),
                        "fitness": fitness_ri,
                        "pranohet": bool(permiresim)
                    })

                    if permiresim:
                        best = kandidat.copy()
                        fitness_best = fitness_ri
                        return rezultat(
                            "U gjet një përmirësim me dy kube."
                        )

    return rezultat(
        "Nuk u gjet përmirësim në kombinimet e kontrolluara."
    )
