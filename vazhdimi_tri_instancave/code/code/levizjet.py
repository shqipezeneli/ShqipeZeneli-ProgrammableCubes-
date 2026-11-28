
import numpy as np

from CubeMoveset import MoveSetRev
from programmable_cubes_UDP import check_if_move_is_valid
from gjeometria import kubet_e_levizshme

MODELET = MoveSetRev()


def levizjet_e_lejuara(pozicionet):
    """Kthen çiftet [ID e kubit, ID e komandës] të lejuara."""

    kandidate = kubet_e_levizshme(pozicionet)
    te_zena = set(map(tuple, pozicionet))

    diferencat = np.asarray(
        MODELET.diffs_to_surrounding,
        dtype=np.int64
    )

    levizjet = []

    for kubi in kandidate:
        pozicioni = pozicionet[kubi]

        # Kubi që lëviz përjashtohet nga struktura fikse.
        fikse = te_zena - {tuple(pozicioni)}

        for boshti in range(3):
            fqinjet_e_zene = np.array([
                tuple(pozicioni + ndryshimi) in fikse
                for ndryshimi in diferencat[boshti]
            ], dtype=np.bool_)

            for drejtimi in range(2):
                lejohet, modeli = check_if_move_is_valid(
                    drejtimi,
                    fqinjet_e_zene,
                    MODELET.move_pattern_mapping,
                    MODELET.move_patterns_occupied,
                    MODELET.move_patterns_empty
                )

                if lejohet and modeli is not None:
                    komanda = boshti * 2 + drejtimi
                    levizjet.append([int(kubi), int(komanda)])

    return levizjet
