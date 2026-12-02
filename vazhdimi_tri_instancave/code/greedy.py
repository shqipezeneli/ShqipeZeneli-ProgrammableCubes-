
import numpy as np


def kerko_greedy(
    vlereso,
    numri_kubeve,
    max_iteracione=5,
    max_vleresime=1800
):
    """Shton çdo herë komandën me përmirësimin më të madh."""

    if max_vleresime < 1:
        raise ValueError("Duhet të lejohet të paktën një vlerësim.")

    kromozomi = np.array([-1], dtype=np.int64)
    fitness = float(vlereso(kromozomi))
    vleresime = 1

    historia = [{
        "iteracioni": 0,
        "fitness": fitness,
        "komanda": 0,
        "vleresime": vleresime
    }]

    arsyeja = "U arrit kufiri i iteracioneve."

    for iteracioni in range(1, max_iteracione + 1):

        # Fillojmë vetëm nëse mund ta kontrollojmë gjithë lagjen.
        if vleresime + numri_kubeve * 6 > max_vleresime:
            arsyeja = "Buxheti nuk mjafton për një iteracion të plotë."
            break

        kandidati_me_mire = None
        fitness_me_mire = fitness

        for kubi in range(numri_kubeve):
            for komanda in range(6):

                kandidati = np.concatenate([
                    kromozomi[:-1],
                    np.array([kubi, komanda, -1], dtype=np.int64)
                ])

                fitness_kandidat = float(vlereso(kandidati))
                vleresime += 1

                if fitness_kandidat < fitness_me_mire - 1e-12:
                    kandidati_me_mire = kandidati
                    fitness_me_mire = fitness_kandidat

        if kandidati_me_mire is None:
            arsyeja = "Asnjë komandë e vetme nuk dha përmirësim."
            break

        kromozomi = kandidati_me_mire
        fitness = fitness_me_mire

        historia.append({
            "iteracioni": iteracioni,
            "fitness": fitness,
            "komanda": int((len(kromozomi) - 1) // 2),
            "vleresime": vleresime
        })

    return {
        "kromozomi": kromozomi,
        "fitness": fitness,
        "vleresime": vleresime,
        "historia": historia,
        "arsyeja_ndalimit": arsyeja
    }
