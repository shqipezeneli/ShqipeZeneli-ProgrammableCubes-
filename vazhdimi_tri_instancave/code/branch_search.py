"""Try another route from a recent checkpoint, preserving the global incumbent."""
import time, json, uuid
import numpy as np
from runtime import ROOT, State, json_write, digest
import paid_bridge, multi_bridge, relay_bridge, diverse_gateway
from run_series import bfs_closure


class Branch:
    def __init__(self, incumbent, path, seed):
        self.incumbent=incumbent;self.seed=seed
        self.directory=ROOT/'branches'/incumbent.name/uuid.uuid4().hex
        self.directory.mkdir(parents=True,exist_ok=False)
        self.best=np.load(path,allow_pickle=False)
        self.fitness,self.positions=incumbent.full(self.best)
        self.correct=incumbent.count(self.positions);self.accepted=0
        json_write(self.directory/'origin.json',dict(chromosome=str(path.relative_to(ROOT)),
            seed=seed,correct=self.correct,fitness=self.fitness,
            global_fitness=incumbent.fitness,global_correct=incumbent.correct))

    def __getattr__(self,key):return getattr(self.incumbent,key)

    def promote(self,k,method,details=None):
        predicted,p=self.incumbent.evaluate(k)
        if predicted>=self.fitness-1e-12:return False
        actual,verified=self.incumbent.full(k)
        if abs(predicted-actual)>1e-12 or not np.array_equal(p,verified):
            raise RuntimeError('Branch full replay mismatch')
        self.accepted+=1
        folder=self.directory/str(self.accepted);folder.mkdir(exist_ok=False)
        np.save(folder/'chromosome.npy',k,allow_pickle=False)
        json_write(folder/'verification.json',dict(method=method,parameters=details,
            correct=self.incumbent.count(verified),fitness=actual,commands=(len(k)-1)//2,
            chromosome_sha256=digest(folder/'chromosome.npy'),global_promotion=actual<self.incumbent.fitness-1e-12))
        self.incumbent.promote(k,'branch_'+method,dict(branch_seed=self.seed,branch=str(self.directory.relative_to(ROOT)),operator=details))
        self.best=np.asarray(k).copy();self.positions=verified.copy()
        self.fitness=actual;self.correct=self.incumbent.count(verified)
        print('BRANCH ACCEPT',self.name,self.correct,self.fitness,'GLOBAL',self.incumbent.correct,self.incumbent.fitness,flush=True)
        return True


def search(name,seed=1105001,rollback=4):
    state=State(name);initial=dict(correct=state.correct,fitness=state.fitness)
    candidates=[]
    for path in (ROOT/'results'/name).glob('*/verification.json'):
        metadata=json.loads(path.read_text(encoding='utf-8'))
        if metadata['kube_sakte']<=state.correct-rollback:
            candidates.append((metadata['fitness_zyrtar'],path.parent/'chromosome.npy'))
    if not candidates:raise RuntimeError('No recent rollback checkpoint')
    _,path=min(candidates,key=lambda x:x[0]);branch=Branch(state,path,seed)
    started=time.perf_counter();history=[]
    plan=[('diverse_gateway',diverse_gateway.search,60),('paid_bridge',paid_bridge.search,90),
          ('multi_bridge',lambda s,t,r:multi_bridge.search(s,t,r,True,4,2),120),
          ('relay_bridge',relay_bridge.search,90),('bfs',bfs_closure,30)]
    for index,(method,function,seconds) in enumerate(plan):
        before=dict(correct=branch.correct,fitness=branch.fitness)
        t=time.perf_counter();function(branch,seconds,seed+index)
        history.append(dict(method=method,seed=seed+index,budget_seconds=seconds,seconds=time.perf_counter()-t,
            before=before,after=dict(correct=branch.correct,fitness=branch.fitness),
            global_best=dict(correct=state.correct,fitness=state.fitness)))
        json_write(ROOT/'logs'/('branch_'+name+'_'+str(seed)+'.json'),dict(method='recent_checkpoint_branch',
            name=name,seed=seed,rollback=rollback,status='running',initial=initial,history=history))
    report=dict(method='recent_checkpoint_branch',name=name,seed=seed,rollback=rollback,status='completed',
        initial=initial,history=history,seconds=time.perf_counter()-started,correct=state.correct,fitness=state.fitness)
    json_write(ROOT/'logs'/('branch_'+name+'_'+str(seed)+'.json'),report)
    print('BRANCH COMPLETE',report,flush=True)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='Enterprise');p.add_argument('--seed',type=int,default=1105001)
    p.add_argument('--rollback',type=int,default=4);a=p.parse_args();search(a.name,a.seed,a.rollback)
