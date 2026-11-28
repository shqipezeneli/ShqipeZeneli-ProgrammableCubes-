
DREJTIMET = (
    (1, 0, 0), (-1, 0, 0),
    (0, 1, 0), (0, -1, 0),
    (0, 0, 1), (0, 0, -1)
)


def eshte_e_lidhur(pozicionet):
    """Kontrollon lidhshmërinë përmes faqeve të kubeve."""

    pozicionet = [tuple(p) for p in pozicionet]
    te_zena = set(pozicionet)

    # Nuk lejojmë strukturë boshe ose pozicione të përsëritura.
    if not te_zena or len(te_zena) != len(pozicionet):
        return False

    fillimi = next(iter(te_zena))
    vizituara = {fillimi}
    stiva = [fillimi]

    while stiva:
        x, y, z = stiva.pop()

        for dx, dy, dz in DREJTIMET:
            fqinji = (x + dx, y + dy, z + dz)

            if fqinji in te_zena and fqinji not in vizituara:
                vizituara.add(fqinji)
                stiva.append(fqinji)

    return len(vizituara) == len(te_zena)


def kubet_e_levizshme(pozicionet):
    """Gjen kubet që nuk janë pika artikulimi."""

    if not eshte_e_lidhur(pozicionet):
        raise ValueError("Konfigurimi duhet të jetë i lidhur.")

    n = len(pozicionet)

    if n == 1:
        return []

    lookup = {
        tuple(pozicioni): i
        for i, pozicioni in enumerate(pozicionet)
    }

    grafi = [[] for _ in range(n)]

    for i, (x, y, z) in enumerate(pozicionet):
        for dx, dy, dz in DREJTIMET:
            fqinji = (x + dx, y + dy, z + dz)
            if fqinji in lookup:
                grafi[i].append(lookup[fqinji])

    rendi = [-1] * n
    low = [0] * n
    pika_artikulimi = set()
    numeruesi = 0

    def dfs(u, prindi):
        nonlocal numeruesi

        rendi[u] = low[u] = numeruesi
        numeruesi += 1
        femije = 0

        for v in grafi[u]:
            if rendi[v] == -1:
                femije += 1
                dfs(v, u)
                low[u] = min(low[u], low[v])

                if prindi != -1 and low[v] >= rendi[u]:
                    pika_artikulimi.add(u)

            elif v != prindi:
                low[u] = min(low[u], rendi[v])

        if prindi == -1 and femije > 1:
            pika_artikulimi.add(u)

    dfs(0, -1)

    return [
        i for i in range(n)
        if i not in pika_artikulimi
    ]
