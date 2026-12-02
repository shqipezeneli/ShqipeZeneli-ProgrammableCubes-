
import numpy as np
from numba import njit

from CubeMoveset import MoveSetRev
from programmable_cubes_UDP import check_if_move_is_valid

MODELET = MoveSetRev()


@njit(cache=True)
def bfs(
    fikse, fillimi, diferencat, zhvendosjet,
    mapping, required, empty, numri_modeleve
):
    low = np.empty(3, dtype=np.int64)
    shape = np.empty(3, dtype=np.int64)

    # Zona e eksplorimit përcaktohet nga struktura fikse.
    for k in range(3):
        low[k] = np.min(fikse[:, k]) - 3
        shape[k] = np.max(fikse[:, k]) - low[k] + 4

    occupied = np.zeros(
        (shape[0], shape[1], shape[2]), dtype=np.bool_
    )

    for p in fikse:
        occupied[
            p[0] - low[0],
            p[1] - low[1],
            p[2] - low[2]
        ] = True

    parent = np.full(
        (shape[0], shape[1], shape[2]), -1, dtype=np.int64
    )
    moves = np.full_like(parent, -1)

    queue = np.empty(
        (shape[0] * shape[1] * shape[2], 3),
        dtype=np.int64
    )

    queue[0] = fillimi - low
    parent[queue[0, 0], queue[0, 1], queue[0, 2]] = 0

    head = 0
    tail = 1

    while head < tail:
        point = queue[head].copy()

        for axis in range(3):
            occ = np.zeros(24, dtype=np.bool_)

            for j in range(24):
                x = point[0] + diferencat[axis, j, 0]
                y = point[1] + diferencat[axis, j, 1]
                z = point[2] + diferencat[axis, j, 2]

                if (
                    0 <= x < shape[0]
                    and 0 <= y < shape[1]
                    and 0 <= z < shape[2]
                ):
                    occ[j] = occupied[x, y, z]

            for direction in range(2):
                legal, which = check_if_move_is_valid(
                    direction, occ, mapping, required, empty
                )

                if legal and which is not None:
                    d = zhvendosjet[axis * numri_modeleve + which]

                    x = point[0] + d[0]
                    y = point[1] + d[1]
                    z = point[2] + d[2]

                    if (
                        0 <= x < shape[0]
                        and 0 <= y < shape[1]
                        and 0 <= z < shape[2]
                        and parent[x, y, z] < 0
                    ):
                        parent[x, y, z] = head
                        moves[x, y, z] = axis * 2 + direction

                        queue[tail, 0] = x
                        queue[tail, 1] = y
                        queue[tail, 2] = z
                        tail += 1

        head += 1

    return queue[:tail] + low, parent, moves, low


def nderto_pemen(pozicionet, kubi):
    """Eksploron rrugët e një kubi, me kubet e tjera fikse."""

    return bfs(
        np.delete(pozicionet, kubi, axis=0),
        pozicionet[kubi],
        np.asarray(MODELET.diffs_to_surrounding, dtype=np.int64),
        np.asarray(MODELET.displacements, dtype=np.int64),
        MODELET.move_pattern_mapping,
        MODELET.move_patterns_occupied,
        MODELET.move_patterns_empty,
        int(MODELET.number_moves)
    )


def gjej_rrugen(pema, objektivi, kubi):
    """Kthen komandat drejt objektivit, ose None kur s'arrihet."""

    points, parent, moves, low = pema
    q = np.asarray(objektivi, dtype=np.int64) - low

    if np.any(q < 0) or np.any(q >= np.array(parent.shape)):
        return None

    if parent[tuple(q)] < 0:
        return None

    rruga = []

    while moves[tuple(q)] >= 0:
        rruga.append([int(kubi), int(moves[tuple(q)])])
        q = points[parent[tuple(q)]] - low

    return rruga[::-1]
