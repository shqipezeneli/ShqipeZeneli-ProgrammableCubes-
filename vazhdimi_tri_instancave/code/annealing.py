
import math
import random
import numpy as np

from levizjet import levizjet_e_lejuara


def kerko_annealing(
    vlereso,
    kromozomi_fillestar,
    max_komanda,
    iteracione=500,
    temperatura_fillestare=0.02,
    ftohja=0.94,
    seed=42
):
    """Simulated Annealing me ruajtje të best-it veçmas."""

    if temperatura_fillestare <= 0 or not 0 < ftohja <= 1:
        raise ValueError("Parametra të pavlefshëm të temperaturës.")

    rng = random.Random(seed)

    aktual = np.asarray(
        kromozomi_fillestar, dtype=np.int64
    ).copy()

    fitness_aktual, pozicionet = vlereso(aktual)
    pozicionet = pozicionet.copy()

    best = aktual.copy()
    fitness_best = float(fitness_aktual)

    historia = []
    vleresime = 1
    arsyeja = "U arrit kufiri i iteracioneve."

    for hapi in range(iteracione):
        if (len(aktual) - 1) // 2 >= max_komanda:
            arsyeja = "U arrit kufiri zyrtar i komandave."
            break

        levizjet = levizjet_e_lejuara(pozicionet)

        if not levizjet:
            arsyeja = "Nuk u gjetën lëvizje të lejuara."
            break

        kubi, komanda = rng.choice(levizjet)

        kandidat = np.concatenate([
            aktual[:-1],
            np.array([kubi, komanda, -1], dtype=np.int64)
        ])

        fitness_ri, pozicionet_reja = vlereso(kandidat)
        fitness_ri = float(fitness_ri)
        vleresime += 1

        temperatura = max(
            temperatura_fillestare * ftohja ** hapi,
            1e-9
        )

        delta = fitness_ri - fitness_aktual

        pranohet = (
            delta <= 0
            or rng.random() < math.exp(
                -min(700.0, max(0.0, delta) / temperatura)
            )
        )

        # Mbajmë best-in pavarësisht gjendjes aktuale.
        if fitness_ri < fitness_best - 1e-12:
            best = kandidat.copy()
            fitness_best = fitness_ri

        if pranohet:
            aktual = kandidat
            fitness_aktual = fitness_ri
            pozicionet = pozicionet_reja.copy()

        historia.append({
            "iteracioni": hapi + 1,
            "temperatura": temperatura,
            "fitness_kandidat": fitness_ri,
            "fitness_best": fitness_best,
            "pranohet": bool(pranohet),
            "kubi": kubi,
            "komanda": komanda
        })

    return {
        "kromozomi": best,
        "fitness": fitness_best,
        "vleresime": vleresime,
        "historia": historia,
        "arsyeja_ndalimit": arsyeja
    }
