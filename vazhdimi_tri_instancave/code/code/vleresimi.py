
def numero_kubet_sakte(
    pozicionet,
    tipat,
    pozicionet_synuara,
    tipat_synuara
):
    """Numëron kubet që kanë pozicionin dhe tipin e kërkuar."""

    objektivat = {
        tuple(pozicioni): int(tipi)
        for pozicioni, tipi in zip(
            pozicionet_synuara,
            tipat_synuara.reshape(-1)
        )
    }

    sakte = 0

    for pozicioni, tipi in zip(
        pozicionet,
        tipat.reshape(-1)
    ):
        if objektivat.get(tuple(pozicioni)) == int(tipi):
            sakte += 1

    return sakte
