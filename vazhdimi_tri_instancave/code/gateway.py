
import random
from time import perf_counter
import numpy as np

from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen, gjej_rrugen


class KufiriKerkimit(Exception):
    pass


class Gateway:
    def __init__(
        self,
        vlereso,
        kromozomi,
        tipat,
        objektivat,
        tipat_objektiv,
        max_komanda,
        sekonda=180,
        max_grafe=5000,
        seed=42
    ):
        self.vlereso = vlereso
        self.best = np.asarray(
            kromozomi, dtype=np.int64
        ).copy()

        fitness, gjendja = vlereso(self.best)
        self.fitness_best = float(fitness)
        self.gjendja = gjendja.copy()

        self.tipat = np.asarray(tipat).reshape(-1)
        tipat_objektiv = np.asarray(tipat_objektiv).reshape(-1)

        self.caqet = {
            int(t): set(map(
                tuple,
                objektivat[tipat_objektiv == t]
            ))
            for t in np.unique(tipat_objektiv)
        }

        self.max_komanda = int(max_komanda)
        self.max_grafe = int(max_grafe)
        self.afati = perf_counter() + sekonda
        self.rng = random.Random(seed)

        self.grafe = 0
        self.vleresime = 1
        self.historia = []

    def kontrollo_buxhetin(self):
        if (
            self.grafe >= self.max_grafe
            or perf_counter() >= self.afati
        ):
            raise KufiriKerkimit()

    def pema(self, gjendja, kubi):
        self.kontrollo_buxhetin()

        pema = nderto_pemen(gjendja, kubi)
        self.grafe += 1

        self.historia.append({
            "ngjarja": "graf_bfs",
            "kubi": int(kubi),
            "pozicione_te_arritshme": len(pema[0]),
            "grafi": self.grafe
        })

        return pema

    def objektivat_e_lira(self, gjendja, kubi):
        te_zena = set(map(tuple, gjendja))
        tipi = int(self.tipat[kubi])
        return sorted(self.caqet[tipi] - te_zena)

    def parqet(self, gjendja, kubi, objektivi):
        self.kontrollo_buxhetin()

        if kubi not in kubet_e_levizshme(gjendja):
            return []

        pema = self.pema(gjendja, kubi)
        pikat = list(pema[0])

        # Përzgjedhja e parkimeve nga metoda ekzistuese.
        grupi = pikat[:60] + self.rng.sample(
            pikat, min(30, len(pikat))
        )

        unike = {tuple(p): p for p in grupi}
        zgjedhjet = []

        for pika in unike.values():
            if tuple(pika) == tuple(gjendja[kubi]):
                continue

            if np.abs(pika - np.asarray(objektivi)).sum() < 3:
                continue

            rruga = gjej_rrugen(pema, pika, kubi)

            if rruga:
                zgjedhjet.append((
                    len(rruga), tuple(pika), rruga
                ))

        return sorted(zgjedhjet)[:3]

    def rikthe(
        self,
        gjendja,
        komandat,
        ndihmesit,
        origjinali,
        lejo_ndermjetes=True
    ):
        if not ndihmesit:
            return gjendja, komandat

        self.kontrollo_buxhetin()

        a = ndihmesit[0]
        tipi = int(self.tipat[a])

        ishte_sakte = tuple(origjinali[a]) in self.caqet[tipi]
        eshte_sakte = tuple(gjendja[a]) in self.caqet[tipi]

        if not ishte_sakte or eshte_sakte:
            return self.rikthe(
                gjendja, komandat, ndihmesit[1:],
                origjinali, lejo_ndermjetes
            )

        if a not in kubet_e_levizshme(gjendja):
            return None

        pema_a = self.pema(gjendja, a)
        zgjedhjet = []

        for objektivi in self.objektivat_e_lira(gjendja, a):
            rruga = gjej_rrugen(pema_a, objektivi, a)

            if rruga is not None:
                zgjedhjet.append((
                    len(rruga), objektivi, rruga
                ))

        for _, objektivi, rruga in sorted(zgjedhjet)[:3]:
            pas = gjendja.copy()
            pas[a] = objektivi

            rezultat = self.rikthe(
                pas, komandat + rruga, ndihmesit[1:],
                origjinali, lejo_ndermjetes
            )

            if rezultat is not None:
                return rezultat

        if not lejo_ndermjetes:
            return None

        # Një kub i saktë i të njëjtit tip mund të ndërmjetësojë.
        ndermjetesit = [
            b for b in kubet_e_levizshme(gjendja)
            if b not in ndihmesit
            and b != a
            and self.tipat[b] == tipi
            and tuple(gjendja[b]) in self.caqet[tipi]
        ]

        self.rng.shuffle(ndermjetesit)

        for b in ndermjetesit[:6]:
            pema_b = self.pema(gjendja, b)

            for objektivi in self.objektivat_e_lira(gjendja, a)[:12]:
                self.kontrollo_buxhetin()

                rruga_pare = gjej_rrugen(
                    pema_b, objektivi, b
                )

                if not rruga_pare:
                    continue

                mesi = gjendja.copy()
                mesi[b] = objektivi

                if a not in kubet_e_levizshme(mesi):
                    continue

                rruga_dyte = gjej_rrugen(
                    self.pema(mesi, a),
                    tuple(gjendja[b]),
                    a
                )

                if rruga_dyte is None:
                    continue

                pas = mesi.copy()
                pas[a] = gjendja[b]

                rezultat = self.rikthe(
                    pas,
                    komandat + rruga_pare + rruga_dyte,
                    ndihmesit[1:],
                    origjinali,
                    False
                )

                if rezultat is not None:
                    return rezultat

        return None

    def rezultati(self, arsyeja):
        return {
            "kromozomi": self.best.copy(),
            "fitness": self.fitness_best,
            "vleresime": self.vleresime,
            "grafe_bfs": self.grafe,
            "pune_provuara": self.pune_provuara,
            "cifte_parkimi": self.cifte_parkimi,
            "historia": self.historia.copy(),
            "arsyeja_ndalimit": arsyeja
        }

    def provo_kandidatin(self, fundi, komandat, detajet):
        self.kontrollo_buxhetin()

        if (
            (len(self.best) - 1) // 2 + len(komandat)
            > self.max_komanda
        ):
            return False

        kandidat = np.concatenate([
            self.best[:-1],
            np.asarray(komandat, dtype=np.int64).reshape(-1),
            np.array([-1], dtype=np.int64)
        ])

        fitness, pozicionet = self.vlereso(kandidat)
        fitness = float(fitness)
        self.vleresime += 1

        if not np.array_equal(fundi, pozicionet):
            raise RuntimeError(
                "Kandidati me dy ndihmës nuk përputhet me ESA-n."
            )

        permiresim = fitness < self.fitness_best - 1e-12

        self.historia.append({
            "ngjarja": "kandidat_me_dy_ndihmes",
            "fitness": fitness,
            "komanda_te_shtuara": len(komandat),
            "pranohet": bool(permiresim),
            **detajet
        })

        if permiresim:
            self.best = kandidat.copy()
            self.fitness_best = fitness
            self.gjendja = pozicionet.copy()

        return permiresim

    def kerko(self, max_pune=300):
        import itertools

        self.pune_provuara = 0
        self.cifte_parkimi = 0

        gjendja = self.gjendja.copy()
        te_zena = set(map(tuple, gjendja))

        gabim = [
            a for a in range(len(gjendja))
            if tuple(gjendja[a]) not in self.caqet[int(self.tipat[a])]
        ]

        punet = []

        for tipi in sorted(self.caqet):
            for objektivi in sorted(self.caqet[tipi] - te_zena):
                largesite = np.abs(
                    gjendja - np.asarray(objektivi)
                ).sum(axis=1)

                afer = np.flatnonzero(largesite <= 2).tolist()

                for a, b in itertools.combinations(afer, 2):
                    punet.append((
                        int(largesite[a] + largesite[b]),
                        tipi, objektivi, a, b
                    ))

        punet = sorted(set(punet))

        try:
            for _, tipi, objektivi, a, b in punet[:max_pune]:
                self.kontrollo_buxhetin()
                self.pune_provuara += 1

                self.historia.append({
                    "ngjarja": "pune_me_dy_ndihmes",
                    "objektivi": [int(x) for x in objektivi],
                    "ndihmesit": [int(a), int(b)]
                })

                aktoret = [
                    x for x in gabim
                    if x not in (a, b) and self.tipat[x] == tipi
                ]

                aktoret.sort(key=lambda x: (
                    int(np.abs(
                        gjendja[x] - np.asarray(objektivi)
                    ).sum()),
                    x
                ))

                for i_pari, i_dyti in ((a, b), (b, a)):
                    for _, parkimi, rruga_pare in self.parqet(
                        gjendja, i_pari, objektivi
                    ):
                        mesi = gjendja.copy()
                        mesi[i_pari] = parkimi

                        for _, parkimi_dyte, rruga_dyte in self.parqet(
                            mesi, i_dyti, objektivi
                        ):
                            self.kontrollo_buxhetin()
                            self.cifte_parkimi += 1

                            pas = mesi.copy()
                            pas[i_dyti] = parkimi_dyte
                            te_levizshem = set(kubet_e_levizshme(pas))

                            for aktori in aktoret[:6]:
                                self.kontrollo_buxhetin()

                                if aktori not in te_levizshem:
                                    continue

                                hyrja = gjej_rrugen(
                                    self.pema(pas, aktori),
                                    objektivi,
                                    aktori
                                )

                                if not hyrja:
                                    continue

                                ardhja = pas.copy()
                                ardhja[aktori] = objektivi

                                prefiksi = (
                                    rruga_pare + rruga_dyte + hyrja
                                )

                                detajet = {
                                    "ndihmesit": [
                                        int(i_pari), int(i_dyti)
                                    ],
                                    "aktori": int(aktori),
                                    "objektivi": [
                                        int(x) for x in objektivi
                                    ]
                                }

                                # Provojmë edhe variantin pa kthim.
                                if self.provo_kandidatin(
                                    ardhja, prefiksi,
                                    {**detajet, "kthimi": False}
                                ):
                                    return self.rezultati(
                                        "Përmirësim me dy ndihmës."
                                    )

                                for rendi in (
                                    [i_dyti, i_pari],
                                    [i_pari, i_dyti]
                                ):
                                    rikthimi = self.rikthe(
                                        ardhja,
                                        prefiksi,
                                        rendi,
                                        gjendja
                                    )

                                    if rikthimi is None:
                                        continue

                                    fundi, komandat = rikthimi

                                    if self.provo_kandidatin(
                                        fundi, komandat,
                                        {**detajet, "kthimi": True}
                                    ):
                                        return self.rezultati(
                                            "Përmirësim me kthim sipas tipit."
                                        )

        except KufiriKerkimit:
            return self.rezultati(
                "U arrit kufiri kohor ose i grafeve."
            )

        return self.rezultati(
            "Nuk pati përmirësim në punët e kontrolluara."
        )
