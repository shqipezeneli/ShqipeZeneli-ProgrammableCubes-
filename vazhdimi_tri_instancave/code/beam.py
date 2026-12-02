
import random
import numpy as np

from levizjet import levizjet_e_lejuara


def kerko_beam(
    vlereso,
    kromozomi_fillestar,
    max_komanda,
    thellesia=4,
    gjeresia=3,
    degezimi=8,
    seed=42
):
    if min(thellesia, gjeresia, degezimi) < 1:
        raise ValueError("Parametrat duhet të jenë pozitivë.")

    rng = random.Random(seed)

    fillestar = np.asarray(
        kromozomi_fillestar, dtype=np.int64
    ).copy()

    fitness, pozicionet = vlereso(fillestar)

    frontier = [(float(fitness), fillestar, pozicionet.copy())]
    best = fillestar.copy()
    fitness_best = float(fitness)

    vleresime = 1
    historia = []
    arsyeja = "U arrit kufiri i thellësisë."

    for niveli in range(1, thellesia + 1):
        kandidate = []

        for _, kromozomi, gjendja in frontier:
            if (len(kromozomi) - 1) // 2 >= max_komanda:
                continue

            levizjet = levizjet_e_lejuara(gjendja)
            rng.shuffle(levizjet)

            for kubi, komanda in levizjet[:degezimi]:
                kandidat = np.concatenate([
                    kromozomi[:-1],
                    np.array(
                        [kubi, komanda, -1],
                        dtype=np.int64
                    )
                ])

                fitness_ri, gjendja_re = vlereso(kandidat)
                fitness_ri = float(fitness_ri)
                vleresime += 1

                kandidate.append((
                    fitness_ri,
                    kandidat,
                    gjendja_re.copy()
                ))

                if fitness_ri < fitness_best - 1e-12:
                    best = kandidat.copy()
                    fitness_best = fitness_ri

                historia.append({
                    "niveli": niveli,
                    "fitness_kandidat": fitness_ri,
                    "fitness_best": fitness_best,
                    "kubi": kubi,
                    "komanda": komanda
                })

        if not kandidate:
            arsyeja = "Nuk ka zgjerime të tjera të disponueshme."
            break

        kandidate.sort(key=lambda kandidati: kandidati[0])
        frontier = kandidate[:gjeresia]

    return {
        "kromozomi": best,
        "fitness": fitness_best,
        "vleresime": vleresime,
        "historia": historia,
        "arsyeja_ndalimit": arsyeja
    }
