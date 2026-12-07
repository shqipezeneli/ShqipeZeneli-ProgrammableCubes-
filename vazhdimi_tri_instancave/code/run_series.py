"""Bounded, resumable local series; each new incumbent gets a full official replay."""
import sys, time, traceback
from pathlib import Path
from runtime import ROOT, State, json_write
import scaffold, multi_bridge, diverse_gateway, escape
from bfs_search import kerko_bfs

class Tee:
    def __init__(self, *streams): self.streams=streams
    def write(self,s):
        for stream in self.streams:
            stream.write(s);stream.flush()
        return len(s)
    def flush(self):
        for stream in self.streams: stream.flush()

def bfs_closure(state,seconds,seed):
    state.set_prefix(state.best)
    def checkpoint(result,elapsed):
        state.promote(result['kromozomi'],'bfs_after_scaffolding',dict(seed=seed,graphs=result['grafe_bfs']))
    result=kerko_bfs(state.evaluate,state.best,state.types,state.targets,state.target_types,state.max_commands,
                     sekonda=seconds,max_grafe=10000,kur_permiresohet=checkpoint)
    state.promote(result['kromozomi'],'bfs_after_scaffolding',dict(seed=seed,graphs=result['grafe_bfs']))
    return dict(graphs=result['grafe_bfs'],evaluations=result['vleresime'],reason=result['arsyeja_ndalimit'])

def run(name,rounds=2):
    state=State(name)
    stamp=str(time.time_ns())
    timeline=[]
    for round_index in range(rounds):
        plan=[('single_bridge',scaffold.search,240),
              ('bfs_closure',bfs_closure,45),
              ('multi_bridge',multi_bridge.search,180),
              ('bfs_closure',bfs_closure,45),
              ('diverse_gateway',diverse_gateway.search,120),
              ('intermediate_pool',escape.search,180)]
        for index,(method,function,seconds) in enumerate(plan):
            seed=820000+(0 if name=='JWST' else 10000)+round_index*100+index
            before=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
            print('SERIES START',name,round_index,method,seed,flush=True)
            start=time.perf_counter()
            try:
                result=function(state,seconds,seed)
                status='completed'
            except Exception as exc:
                traceback.print_exc()
                status='failed'
                result=dict(error=repr(exc))
            record=dict(round=round_index,method=method,seed=seed,budget_seconds=seconds,status=status,
                        seconds=time.perf_counter()-start,before=before,
                        after=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2))
            if isinstance(result,dict): record['details']=result
            timeline.append(record)
            json_write(ROOT/'logs'/('series_'+name+'_'+stamp+'.json'),timeline)
            print('SERIES END',record,flush=True)
    return state

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='Enterprise');p.add_argument('--rounds',type=int,default=2)
    a=p.parse_args()
    (ROOT/'logs').mkdir(exist_ok=True)
    with (ROOT/'logs'/('stdout_'+a.name+'_'+str(time.time_ns())+'.txt')).open('x',encoding='utf-8') as log:
        old_stdout,old_stderr=sys.stdout,sys.stderr
        sys.stdout=Tee(old_stdout,log)
        sys.stderr=Tee(old_stderr,log)
        try:
            run(a.name,a.rounds)
        finally:
            sys.stdout,sys.stderr=old_stdout,old_stderr
