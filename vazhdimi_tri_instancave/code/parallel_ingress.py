"""Read-only global incumbent plus a private, officially verified parallel search.

This process never publishes a global best. Its candidate must be merged by a
single writer after the main JWST worker has yielded and a fresh ESA replay passes.
"""
import time,uuid,json,os,contextlib
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
from runtime import ROOT,SOURCE,State,json_write,digest
import goal_excavation
from search_policy import settings


class PrivateState(State):
    def __init__(self,name,directory):
        super().__init__(name)
        self.private_directory=Path(directory).resolve()
        if not self.private_directory.is_relative_to(ROOT):raise ValueError('Private output must stay inside the isolated workspace')
        self.private_directory.mkdir(parents=True,exist_ok=True)
    def promote(self,k,method,details=None):
        k=np.asarray(k);self.validate(k);predicted,expected=self.evaluate(k)
        if predicted>=self.fitness-1e-12:return False
        fitness,positions=self.full(k)
        if abs(fitness-predicted)>1e-12 or not np.array_equal(positions,expected):raise RuntimeError('Parallel candidate failed independent ESA replay')
        folder=self.private_directory/'results'/uuid.uuid4().hex;folder.mkdir(parents=True)
        file=folder/'chromosome.npy'
        with file.open('xb') as stream:np.save(stream,k,allow_pickle=False);stream.flush();os.fsync(stream.fileno())
        np.save(folder/'final_positions.npy',positions,allow_pickle=False)
        report=dict(instanca=self.name,kube_sakte=self.count(positions),kube_gjithsej=len(self.types),
            fitness_zyrtar=fitness,komanda=(len(k)-1)//2,metoda=method,parametrat=details or {},
            chromosome=file.relative_to(ROOT).as_posix(),chromosome_sha256=digest(file),
            koha_utc=datetime.now(timezone.utc).isoformat(),verifikuar_me_simulatorin_zyrtar=True,
            algorithm_source_snapshot=self.source_snapshot.relative_to(ROOT).as_posix(),
            simulator_sha256=digest(SOURCE/'simulation'/'programmable_cubes_UDP.py'),
            scope='parallel_candidate_not_global_best')
        json_write(folder/'verification.json',report);json_write(self.private_directory/'best.json',report)
        self.best=k.copy();self.positions=positions.copy();self.fitness=fitness;self.correct=self.count(positions)
        print('VERIFIED PRIVATE CANDIDATE',self.name,self.correct,self.fitness,'not yet a global promotion',flush=True)
        return True


def run(seconds=1800,seed=1615001,directory=None,depth=5,beam=8):
    folder=Path(directory).resolve() if directory else ROOT/'parallel_trials'/'JWST'/uuid.uuid4().hex
    if not folder.is_relative_to(ROOT/'parallel_trials'/'JWST'):raise ValueError('Private trial directory outside isolated output')
    folder.mkdir(parents=True)
    progress=folder/'progress.json';output=folder/'stdout.log'
    report=dict(status='starting',seed=seed,scope='private_candidate_only',
        merging='Only after the global JWST worker yields; compare against its latest official best.')
    json_write(progress,report);started=time.perf_counter()
    try:
        with output.open('x',encoding='utf-8',buffering=1) as stream:
            with contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):state=PrivateState('JWST',folder)
            report.update(status='running',initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2))
            effective=settings('private',seed,seconds,depth,beam)
            report['effective_search_settings']=effective
            json_write(progress,report);print('PARALLEL GUIDED SEARCH',folder.name,state.correct,state.fitness,flush=True)
            with contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
                result=goal_excavation.search(state,effective['seconds'],seed,effective['depth'],effective['beam'],effective['ingress_guided'])
            report.update(status=result['status'],result=result,
                candidate_manifest=(folder/'best.json').relative_to(ROOT).as_posix() if (folder/'best.json').exists() else None)
    except BaseException as error:
        report.update(status='interrupted' if isinstance(error,KeyboardInterrupt) else 'failed',error=repr(error));raise
    finally:report['seconds']=time.perf_counter()-started;json_write(progress,report)
    print('PARALLEL SEARCH ENDED',report['status'],report.get('candidate_manifest'),flush=True)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--seconds',type=float,default=1800);p.add_argument('--seed',type=int,default=1615001)
    p.add_argument('--directory');p.add_argument('--depth',type=int,default=5);p.add_argument('--beam',type=int,default=8)
    a=p.parse_args();run(a.seconds,a.seed,a.directory,a.depth,a.beam)
