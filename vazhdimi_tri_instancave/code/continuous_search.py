
"""Resumable search with official best verification."""

import gzip
import hashlib
import json
import os
import time
import uuid
from pathlib import Path

import numpy as np


def atomic_json(path, value):
    path = Path(path)

    temporary = path.with_name(
        path.name + "." + uuid.uuid4().hex + ".tmp"
    )

    with temporary.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())

    os.replace(temporary, path)


def process_token(pid):
    try:
        boot = Path(
            "/proc/sys/kernel/random/boot_id"
        ).read_text().strip()

        stat = Path(
            f"/proc/{pid}/stat"
        ).read_text().rsplit(")", 1)[1].split()

        return boot + ":" + stat[19]

    except OSError:
        return None


def wide_gateway_class():
    from gateway import Gateway
    from gjeometria import kubet_e_levizshme
    from bfs_routes import gjej_rrugen

    class WideGateway(Gateway):
        def parqet(self, gjendja, kubi, objektivi):
            self.kontrollo_buxhetin()

            if kubi not in kubet_e_levizshme(gjendja):
                return []

            tree = self.pema(gjendja, kubi)
            points = list(tree[0])

            pool = points[:100] + self.rng.sample(
                points, min(150, len(points))
            )

            choices = []

            for point in {
                tuple(p): p for p in pool
            }.values():
                if tuple(point) == tuple(gjendja[kubi]):
                    continue

                if np.abs(
                    point - np.asarray(objektivi)
                ).sum() < 3:
                    continue

                route = gjej_rrugen(tree, point, kubi)

                if route:
                    choices.append((
                        len(route), tuple(point), route
                    ))

            choices.sort()
            count = self.parking_width

            near = choices[:max(1, count // 2)]
            rest = choices[len(near):]

            return near + self.rng.sample(
                rest,
                min(count - len(near), len(rest))
            )

    return WideGateway


class ContinuousSearch:
    PLAN = [
        ("JWST", "gateway"),
        ("Enterprise", "gateway"),
        ("JWST", "bfs"),
        ("Enterprise", "bfs"),
        ("JWST", "compression"),
        ("Enterprise", "compression")
    ]

    def __init__(
        self,
        root,
        contexts,
        batch_seconds=180,
        graph_budget=30000
    ):
        if batch_seconds <= 0 or graph_budget < 1:
            raise ValueError("Invalid batch budget.")

        self.root = Path(root).resolve()
        self.contexts = contexts
        self.seconds = batch_seconds
        self.graph_budget = graph_budget

        self.directory = (
            self.root / "reports" / "continuous_search_v1"
        )
        self.directory.mkdir(parents=True, exist_ok=True)

        self.state_path = self.directory / "state.json"
        self.lock = self.directory / "writer.lock"

    def _inside(self, relative):
        path = (self.root / relative).resolve()

        if not path.is_relative_to(self.root):
            raise ValueError("Checkpoint outside project.")

        return path

    def _verify(self, name, chromosome, expected=None):
        context = self.contexts[name]
        k = np.asarray(chromosome)
        n = len(context["tipat"])

        if (
            k.ndim != 1 or k.dtype.kind not in "iu"
            or not len(k) or len(k) % 2 != 1
            or k[-1] != -1
            or np.any(k[:-1] < 0)
            or np.any(k[:-1:2] >= n)
            or np.any(k[1:-1:2] > 5)
            or (len(k) - 1) // 2 > context["max_komanda"]
        ):
            raise ValueError("Invalid chromosome.")

        fitness, positions = context["vlereso"](k)
        fitness = float(fitness)

        if not np.isfinite(fitness):
            raise ValueError("Nonfinite official fitness.")

        if expected is not None and not np.isclose(
            fitness, expected, rtol=0, atol=1e-12
        ):
            raise ValueError("Official fitness mismatch.")

        targets = {
            tuple(p): int(t)
            for p, t in zip(
                context["objektivat"],
                np.asarray(context["tipat_objektiv"]).reshape(-1)
            )
        }

        correct = sum(
            targets.get(tuple(p)) == int(t)
            for p, t in zip(
                positions,
                np.asarray(context["tipat"]).reshape(-1)
            )
        )

        if len(set(map(tuple, positions))) != n:
            raise ValueError("Repeated final positions.")

        return {
            "fitness_zyrtar": fitness,
            "kube_sakte": int(correct),
            "kube_gjithsej": n,
            "komanda": (len(k) - 1) // 2
        }

    def _record(self, name, method, result, seconds, parameters):
        report = self._verify(
            name, result["kromozomi"], result["fitness"]
        )

        context = self.contexts[name]
        improved = (
            report["fitness_zyrtar"] < context["fitness"] - 1e-12
        )

        folder = (
            self.root / "experiments" / name
            / ("continuous_" + method + "_" + uuid.uuid4().hex)
        )
        folder.mkdir(parents=True, exist_ok=False)

        solution = folder / "chromosome.npy"

        with solution.open("xb") as stream:
            np.save(stream, result["kromozomi"], allow_pickle=False)
            stream.flush()
            os.fsync(stream.fileno())

        report.update(
            instanca=name,
            metoda="continuous_" + method,
            koha_ekzekutimit_te_matur_sekonda=float(seconds),
            vleresime_kerkimi=int(result["vleresime"]),
            verifikime_shtese_para_ruajtjes=1,
            parametrat=parameters,
            arsyeja_ndalimit=result["arsyeja_ndalimit"],
            permiresim=improved,
            koha_utc=time.strftime(
                "%Y-%m-%dT%H:%M:%SZ", time.gmtime()
            ),
            chromosome_sha256=hashlib.sha256(
                solution.read_bytes()
            ).hexdigest(),
            controller_sha256=hashlib.sha256(
                Path(__file__).read_bytes()
            ).hexdigest()
        )

        for key in ("grafe_bfs", "pune_provuara", "cifte_parkimi"):
            if key in result:
                report[key] = int(result[key])

        with gzip.open(
            folder / "history.json.gz", "wt", encoding="utf-8"
        ) as stream:
            json.dump(
                result.get("historia", []),
                stream, ensure_ascii=False
            )

        atomic_json(folder / "result.json", report)

        if improved:
            pointer = dict(
                report,
                chromosome=str(solution.relative_to(self.root))
            )

            atomic_json(
                self.directory / (name + "_best.json"), pointer
            )

            context.update(
                best=np.asarray(result["kromozomi"]).copy(),
                fitness=report["fitness_zyrtar"],
                kube_sakte=report["kube_sakte"],
                burimi_best=solution
            )

            print(
                f"BEST I RI {name}: "
                f"{report['kube_sakte']}/{report['kube_gjithsej']}, "
                f"fitness {report['fitness_zyrtar']}, "
                f"komanda {report['komanda']}",
                flush=True
            )

        return report

    def _restore(self):
        for name in ("JWST", "Enterprise"):
            context = self.contexts[name]

            base = self._verify(
                name, context["best"], context["fitness"]
            )
            context["kube_sakte"] = base["kube_sakte"]

            path = self.directory / (name + "_best.json")

            if not path.exists():
                continue

            pointer = json.loads(
                path.read_text(encoding="utf-8")
            )

            solution = self._inside(pointer["chromosome"])

            if hashlib.sha256(
                solution.read_bytes()
            ).hexdigest() != pointer["chromosome_sha256"]:
                raise ValueError("Saved checkpoint checksum mismatch.")

            k = np.load(solution, allow_pickle=False)

            checked = self._verify(
                name, k, pointer["fitness_zyrtar"]
            )

            if (
                checked["kube_sakte"] != pointer["kube_sakte"]
                or checked["komanda"] != pointer["komanda"]
            ):
                raise ValueError("Saved checkpoint metrics mismatch.")

            if checked["fitness_zyrtar"] < context["fitness"] - 1e-12:
                context.update(
                    best=k.copy(),
                    fitness=checked["fitness_zyrtar"],
                    kube_sakte=checked["kube_sakte"],
                    burimi_best=solution
                )

        # Rikuperojmë edhe rezultate të plota të ruajtura
        # para një ndërprerjeje gjatë përditësimit të referencës.
        for name in ("JWST", "Enterprise"):
            context = self.contexts[name]
            candidates = []

            for path in (
                self.root / "experiments" / name
            ).glob("continuous_*/result.json"):
                metadata = json.loads(
                    path.read_text(encoding="utf-8")
                )

                if metadata["fitness_zyrtar"] < context["fitness"] - 1e-12:
                    candidates.append((
                        metadata["fitness_zyrtar"], path, metadata
                    ))

            if not candidates:
                continue

            _, path, metadata = min(
                candidates, key=lambda item: item[0]
            )

            solution = path.parent / "chromosome.npy"

            if hashlib.sha256(
                solution.read_bytes()
            ).hexdigest() != metadata["chromosome_sha256"]:
                raise ValueError("Recovery result checksum mismatch.")

            k = np.load(solution, allow_pickle=False)

            checked = self._verify(
                name, k, metadata["fitness_zyrtar"]
            )

            if (
                checked["kube_sakte"] != metadata["kube_sakte"]
                or checked["komanda"] != metadata["komanda"]
            ):
                raise ValueError("Recovery result metrics mismatch.")

            pointer = dict(
                metadata,
                chromosome=str(solution.relative_to(self.root))
            )

            atomic_json(
                self.directory / (name + "_best.json"), pointer
            )

            context.update(
                best=k.copy(),
                fitness=checked["fitness_zyrtar"],
                kube_sakte=checked["kube_sakte"],
                burimi_best=solution
            )

    def _proposal(self, name, method, parameters):
        from bfs_search import kerko_bfs
        from route_compression import shkurto_rruget

        c = self.contexts[name]

        common = dict(
            vlereso=c["vlereso"],
            kromozomi_fillestar=c["best"].copy(),
            tipat=c["tipat"],
            objektivat=c["objektivat"],
            tipat_objektiv=c["tipat_objektiv"],
            max_komanda=c["max_komanda"]
        )

        if method == "gateway":
            common["kromozomi"] = common.pop(
                "kromozomi_fillestar"
            )

            motor = wide_gateway_class()(
                **common,
                sekonda=self.seconds,
                max_grafe=self.graph_budget,
                seed=parameters["seed"]
            )

            motor.parking_width = parameters["parking_width"]

            return motor.kerko(
                max_pune=parameters["max_pune"]
            )

        if method == "bfs":
            def checkpoint(result, seconds):
                self._record(
                    name, "bfs_checkpoint",
                    result, seconds, parameters
                )

            return kerko_bfs(
                **common,
                max_grafe=self.graph_budget,
                sekonda=self.seconds,
                kur_permiresohet=checkpoint
            )

        return shkurto_rruget(
            c["vlereso"],
            c["best"].copy(),
            c["fillestaret"],
            sekonda=self.seconds
        )

    def run(self, max_batches=None):
        if max_batches is not None and max_batches < 0:
            raise ValueError("Invalid batch count.")

        if self.lock.exists():
            owner = json.loads(self.lock.read_text())
            token = process_token(owner["pid"])

            alive = (
                token == owner["process_token"]
                if token is not None
                else (
                    owner["pid"] == os.getpid()
                    or os.name != "posix"
                )
            )

            if alive:
                raise RuntimeError(
                    "Another controller may still be running. Stop it first."
                )

            self.lock.rename(
                self.directory
                / ("stale_lock_" + uuid.uuid4().hex + ".json")
            )

        with self.lock.open("x", encoding="utf-8") as stream:
            json.dump({
                "pid": os.getpid(),
                "process_token": process_token(os.getpid())
            }, stream)

        try:
            self._restore()

            state = (
                json.loads(self.state_path.read_text())
                if self.state_path.exists()
                else {"next_batch": 0}
            )

            done = 0

            while max_batches is None or done < max_batches:
                index = state["next_batch"]
                name, method = self.PLAN[index % len(self.PLAN)]
                c = self.contexts[name]

                parameters = dict(
                    seed=270000 + index,
                    batch=index,
                    parking_width=(
                        4 + 2 * ((index // len(self.PLAN)) % 5)
                    ),
                    max_pune=(
                        1000 + 500 * ((index // len(self.PLAN)) % 8)
                    ),
                    sekonda_per_batch=self.seconds,
                    max_grafe=self.graph_budget,
                    nisja=str(
                        Path(c["burimi_best"]).relative_to(self.root)
                    )
                )

                state = dict(
                    next_batch=index + 1,
                    last_batch=index,
                    status="reserved_before_search",
                    recovery=(
                        "Reverify saved best; discard interrupted "
                        "frontiers and proceed to the next batch."
                    )
                )

                atomic_json(self.state_path, state)

                print(
                    f"\nBATCH {index}: {name}, {method}, "
                    f"seed {parameters['seed']}",
                    flush=True
                )

                start = time.perf_counter()

                result = self._proposal(
                    name, method, parameters
                )

                seconds = time.perf_counter() - start

                report = self._record(
                    name, method, result, seconds, parameters
                )

                state.update(
                    status="completed",
                    last_result_fitness=report["fitness_zyrtar"],
                    last_seconds=seconds
                )

                atomic_json(self.state_path, state)

                print(
                    f"Përfundoi: {report['arsyeja_ndalimit']} | "
                    f"Best {name}: {c['kube_sakte']}, "
                    f"fitness {c['fitness']}",
                    flush=True
                )

                done += 1

        except KeyboardInterrupt:
            print(
                "\nU ndal nga përdoruesi. "
                "Best-et e konfirmuara mbeten të ruajtura.",
                flush=True
            )

        finally:
            self.lock.unlink()