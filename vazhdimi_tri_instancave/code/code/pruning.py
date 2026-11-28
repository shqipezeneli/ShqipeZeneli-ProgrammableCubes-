
from time import perf_counter
import numpy as np


def shkurto_komandat(
    vlereso,
    kromozomi_fillestar,
    max_vleresime=3000,
    sekonda=60,
    kur_permiresohet=None
):
    fillimi = perf_counter()

    best = np.asarray(
        kromozomi_fillestar, dtype=np.int64
    ).copy()

    fitness_best, pozicionet_reference = vlereso(best)
    fitness_best = float(fitness_best)
    pozicionet_reference = pozicionet_reference.copy()

    vleresime = 1
    historia = []
    arsyeja = "Përfunduan kontrollet e blloqeve."

    def rezultat(arsye):
        return {
            "kromozomi": best.copy(),
            "fitness": fitness_best,
            "vleresime": vleresime,
            "historia": historia.copy(),
            "arsyeja_ndalimit": arsye
        }

    def ka_buxhet():
        return (
            vleresime < max_vleresime
            and perf_counter() - fillimi < sekonda
        )

    for madhesia in (64, 32, 16, 8, 4, 2, 1):
        ndryshoi = True

        while ndryshoi and ka_buxhet():
            ndryshoi = False
            indeksi = 0

            while ka_buxhet():
                numri_komandave = (len(best) - 1) // 2

                if indeksi + madhesia > numri_komandave:
                    break

                kandidat = np.concatenate([
                    best[:2 * indeksi],
                    best[2 * (indeksi + madhesia):]
                ])

                fitness_ri, pozicionet_reja = vlereso(kandidat)
                fitness_ri = float(fitness_ri)
                vleresime += 1

                pranohet = (
                    np.array_equal(
                        pozicionet_reja,
                        pozicionet_reference
                    )
                    and fitness_ri < fitness_best - 1e-12
                )

                historia.append({
                    "indeksi": indeksi,
                    "madhesia_bllokut": madhesia,
                    "fitness_kandidat": fitness_ri,
                    "pranohet": bool(pranohet)
                })

                if pranohet:
                    best = kandidat.copy()
                    fitness_best = fitness_ri
                    ndryshoi = True

                    if kur_permiresohet is not None:
                        kur_permiresohet(
                            rezultat("Checkpoint gjatë shkurtimit."),
                            perf_counter() - fillimi
                        )

                    # Kontrollojmë përsëri të njëjtin indeks,
                    # sepse komandat pasuese kanë lëvizur majtas.
                else:
                    indeksi += 1

        if not ka_buxhet():
            arsyeja = "U arrit kufiri kohor ose i vlerësimeve."
            break

    return rezultat(arsyeja)
