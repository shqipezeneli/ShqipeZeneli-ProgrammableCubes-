"""Isolated official evaluation and append-only experiment checkpoints."""
from pathlib import Path
from datetime import datetime, timezone
import os, sys, json, hashlib, time, uuid

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT
os.environ.setdefault('MPLBACKEND', 'Agg')
os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'cache' / 'matplotlib'))
os.environ.setdefault('NUMBA_CACHE_DIR', str(ROOT / 'cache' / 'numba'))
sys.dont_write_bytecode = True
sys.setrecursionlimit(20000)
for p in (SOURCE / 'code', SOURCE / 'simulation'):
    sys.path.insert(0, str(p))
import numpy as np
import programmable_cubes_UDP as official
from source_snapshot import snapshot

_SOURCE_SNAPSHOT=None

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def json_write(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    with temp.open('x', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2,
                  default=lambda v: v.tolist() if isinstance(v,np.ndarray) else v.item() if isinstance(v,np.generic) else str(v))
        f.flush(); os.fsync(f.fileno())
    os.replace(temp, path)

class State:
    def __init__(self, name):
        global _SOURCE_SNAPSHOT
        if _SOURCE_SNAPSHOT is None:
            _SOURCE_SNAPSHOT=snapshot(ROOT,Path(__file__).resolve().parent)
        self.source_snapshot=_SOURCE_SNAPSHOT
        self.name = name
        self.started = time.perf_counter()
        old = Path.cwd()
        try:
            os.chdir(SOURCE / 'simulation')
            self.problem = official.programmable_cubes_UDP(name)
        finally:
            os.chdir(old)
        self.initial = np.load(SOURCE / 'simulation' / 'data' / name / 'Initial_Config.npy')
        self.types = np.asarray(self.problem.initial_cube_types).reshape(-1)
        self.targets = self.problem.target_cube_positions.copy()
        self.target_types = np.asarray(self.problem.target_cube_types).reshape(-1)
        self.target_map = {tuple(p): int(t) for p,t in zip(self.targets, self.target_types)}
        self.max_commands = int(self.problem.setup['max_cmds'])
        self.offset = float(self.problem.setup['fitness_offset'])
        self.evaluations = 0
        self.full_replays = 0
        candidates = []
        for report in (SOURCE / 'champions' / name).glob('*/verification.json'):
            m = json.loads(report.read_text(encoding='utf-8'))
            candidates.append((float(m['fitness_zyrtar']), report.parent / 'best.npy', m))
        pointer = SOURCE / 'reports' / 'continuous_search_v1' / (name + '_best.json')
        if pointer.exists():
            m = json.loads(pointer.read_text(encoding='utf-8'))
            candidates.append((float(m['fitness_zyrtar']), SOURCE / str(m['chromosome']).replace('\\','/'), m))
        for report in (SOURCE / 'experiments' / name).glob('*/result.json'):
            m = json.loads(report.read_text(encoding='utf-8'))
            if 'fitness_zyrtar' in m:
                candidates.append((float(m['fitness_zyrtar']), report.parent / 'chromosome.npy', m))
        local = ROOT / 'results' / name / 'best.json'
        if local.exists():
            m = json.loads(local.read_text(encoding='utf-8'))
            candidates.append((float(m['fitness_zyrtar']), ROOT / str(m['chromosome']).replace('\\','/'), m))
        # A process can stop after saving an immutable checkpoint but before
        # publishing its pointer. Recover those completed records read-only.
        for report in (ROOT/'results'/name).glob('*/verification.json'):
            m=json.loads(report.read_text(encoding='utf-8'))
            candidates.append((float(m['fitness_zyrtar']),report.parent/'chromosome.npy',m))
        _, path, metadata = min(candidates, key=lambda x: x[0])
        if metadata.get('chromosome_sha256') and digest(path) != metadata['chromosome_sha256']:
            raise RuntimeError('Checksum mismatch: ' + str(path))
        self.best = np.load(path, allow_pickle=False)
        fitness, positions = self.full(self.best)
        self.fitness = fitness
        self.positions = positions.copy()
        self.correct = self.count(positions)
        if (abs(fitness - metadata['fitness_zyrtar']) > 1e-12
            or self.correct != metadata['kube_sakte']
            or (len(self.best)-1)//2 != metadata['komanda']):
            raise RuntimeError('Official baseline does not match metadata: ' + name)
        self.baseline_path = path
        self.baseline = dict(instanca=name, fitness_zyrtar=fitness, kube_sakte=self.correct,
                             komanda=(len(self.best)-1)//2, chromosome_sha256=digest(path),
                             source=str(path.relative_to(ROOT)))
        self.fast_prefix = None
        print('VERIFIED', json.dumps(self.baseline), flush=True)

    def count(self, positions):
        return sum(self.target_map.get(tuple(p)) == int(t) for p,t in zip(positions,self.types))

    def objective(self, positions, commands):
        return -((0.9*self.count(positions)/len(self.types) + 0.1*(1-commands/self.max_commands)) - self.offset)/(1-self.offset)

    def validate(self, k):
        if (k.ndim != 1 or k.dtype.kind not in 'iu' or not len(k) or len(k)%2 != 1
            or k[-1] != -1 or np.any(k[:-1] < 0)
            or np.any(k[:-1:2] >= len(self.types)) or np.any(k[1:-1:2] > 5)
            or (len(k)-1)//2 > self.max_commands):
            raise ValueError('Invalid chromosome')

    def full(self, k):
        k = np.asarray(k)
        self.validate(k)
        old = Path.cwd()
        try:
            os.chdir(SOURCE / 'simulation')
            f = float(self.problem.fitness(k)[0])
            p = self.problem.final_cube_positions.copy()
        finally:
            os.chdir(old)
        self.full_replays += 1
        self.evaluations += 1
        if not np.isfinite(f) or abs(f-self.objective(p,(len(k)-1)//2)) > 1e-12:
            raise RuntimeError('Official/formula mismatch')
        self._last_verified=(k.copy(),f,p.copy())
        return f, p

    def set_prefix(self, k):
        self.fast_prefix = np.asarray(k).copy()
        _, self.fast_positions = self.full(self.fast_prefix)

    def evaluate(self, k):
        k = np.asarray(k)
        self.validate(k)
        prefix = self.fast_prefix
        if prefix is not None and len(k) >= len(prefix) and np.array_equal(k[:len(prefix)-1],prefix[:-1]):
            suffix = k[len(prefix)-1:]
            if len(suffix) == 1:
                p = self.fast_positions.copy()
            else:
                cubes = official.ProgrammableCubes(self.fast_positions)
                cubes.apply_chromosome(suffix, False)
                p = cubes.cube_position.copy()
            self.evaluations += 1
            return self.objective(p,(len(k)-1)//2),p
        return self.full(k)

    def promote(self, k, method, details=None):
        k=np.asarray(k);self.validate(k)
        cached=getattr(self,'_last_verified',None)
        if cached is not None and np.array_equal(k,cached[0]):
            predicted,p0=cached[1],cached[2].copy()
        else:
            predicted, p0 = self.evaluate(k)
        if predicted >= self.fitness - 1e-12:
            return False
        fitness, positions = self.full(k)
        if abs(fitness-predicted) > 1e-12 or not np.array_equal(positions,p0):
            raise RuntimeError('Incremental evaluation failed independent full replay')
        correct = self.count(positions)
        stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S') + '_' + uuid.uuid4().hex[:8]
        folder = ROOT / 'results' / self.name / stamp
        folder.mkdir(parents=True,exist_ok=False)
        path = folder / 'chromosome.npy'
        with path.open('xb') as f:
            np.save(f,k,allow_pickle=False)
            f.flush(); os.fsync(f.fileno())
        np.save(folder / 'final_positions.npy', positions, allow_pickle=False)
        report = dict(instanca=self.name, fitness_zyrtar=fitness,kube_sakte=correct,
                      kube_gjithsej=len(self.types), komanda=(len(k)-1)//2,
                      metoda=method, parametrat=details or {}, koha_utc=datetime.now(timezone.utc).isoformat(),
                      chromosome=path.relative_to(ROOT).as_posix(), chromosome_sha256=digest(path),
                      algorithm_source_snapshot=self.source_snapshot.relative_to(ROOT).as_posix(),
                      simulator_sha256=digest(SOURCE/'simulation'/'programmable_cubes_UDP.py'),
                      verifikuar_me_simulatorin_zyrtar=True, full_replays=self.full_replays,
                      evaluations=self.evaluations, elapsed_seconds=time.perf_counter()-self.started)
        json_write(folder/'verification.json',report)
        json_write(ROOT/'results'/self.name/'best.json',report)
        self.best = np.asarray(k).copy()
        self.positions = positions.copy()
        self.fitness = fitness
        self.correct = correct
        print('NEW BEST', json.dumps(report,default=lambda v:v.tolist() if isinstance(v,np.ndarray) else v.item() if isinstance(v,np.generic) else str(v)), flush=True)
        return True

def verify_baselines():
    states = [State(n) for n in ('ISS','JWST','Enterprise')]
    report = {'results':[s.baseline for s in states], 'versions':{}}
    import numba, matplotlib
    report['versions'] = dict(python=sys.version,numpy=np.__version__,numba=numba.__version__,matplotlib=matplotlib.__version__)
    json_write(ROOT/'baseline_verification.json',report)
    return states

if __name__ == '__main__':
    verify_baselines()
