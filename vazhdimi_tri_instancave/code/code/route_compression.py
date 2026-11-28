
from time import perf_counter
import numpy as np

from programmable_cubes_UDP import ProgrammableCubes
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen, gjej_rrugen


def shkurto_rruget(
    vlereso,
    kromozomi,
    pozicionet_fillestare,
    sekonda=180
):
    fillimi = perf_counter()
    origjinali = np.asarray(kromozomi, dtype=np.int64).copy()

    fitness_fillestar, fundi_reference = vlereso(origjinali)
    komandat = origjinali[:-1].reshape(-1, 2)

    simulatori = ProgrammableCubes(
        pozicionet_fillestare.copy()
    )

    dalja = []
    historia = []
    grafe = 0
    indeksi = 0
    arsyeja = "Përfundoi kontrolli i të gjitha grupeve."

    while indeksi < len(komandat):
        if perf_counter() - fillimi >= sekonda:
            dalja.extend(komandat[indeksi:].tolist())
            arsyeja = "U arrit kufiri kohor; pjesa tjetër u ruajt."
            break

        kubi = int(komandat[indeksi, 0])
        fundi = indeksi + 1

        while (
            fundi < len(komandat)
            and komandat[fundi, 0] == kubi
        ):
            fundi += 1

        grupi = komandat[indeksi:fundi].tolist()
        para = simulatori.cube_position.copy()

        # Ekzekutojmë grupin origjinal dhe heqim komandat pa efekt.
        efektive = []

        for a, komanda in grupi:
            pozicioni_para = simulatori.cube_position[a].copy()

            simulatori.apply_single_update_step(
                int(a), int(komanda)
            )

            if not np.array_equal(
                pozicioni_para,
                simulatori.cube_position[a]
            ):
                efektive.append([int(a), int(komanda)])

        pas = simulatori.cube_position.copy()
        zevendesimi = efektive

        if (
            len(efektive) > 1
            and kubi in kubet_e_levizshme(para)
        ):
            pema = nderto_pemen(para, kubi)
            grafe += 1

            rruga = gjej_rrugen(pema, pas[kubi], kubi)

            if rruga is not None and len(rruga) < len(zevendesimi):
                zevendesimi = rruga

        # Kontrollojmë që zëvendësimi jep të njëjtën gjendje.
        kontrolli = ProgrammableCubes(para.copy())

        for a, komanda in zevendesimi:
            kontrolli.apply_single_update_step(
                int(a), int(komanda)
            )

        if not np.array_equal(kontrolli.cube_position, pas):
            raise RuntimeError("Zëvendësimi ndryshoi gjendjen.")

        dalja.extend(zevendesimi)

        historia.append({
            "kubi": kubi,
            "indeksi_fillestar": indeksi,
            "komanda_para": len(grupi),
            "komanda_pas": len(zevendesimi)
        })

        indeksi = fundi

    kandidat = np.concatenate([
        np.asarray(dalja, dtype=np.int64).reshape(-1),
        np.array([-1], dtype=np.int64)
    ])

    fitness_ri, fundi_ri = vlereso(kandidat)

    if not np.array_equal(fundi_ri, fundi_reference):
        raise RuntimeError("Pozicionet finale nuk përputhen.")

    if fitness_ri > fitness_fillestar + 1e-12:
        raise RuntimeError("Shkurtimi e përkeqësoi fitness-in.")

    return {
        "kromozomi": kandidat,
        "fitness": float(fitness_ri),
        "vleresime": 2,
        "grafe_bfs": grafe,
        "historia": historia,
        "arsyeja_ndalimit": arsyeja
    }
