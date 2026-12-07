"""Recheck direct routes after scaffold operators change the surface."""
import time
from runtime import ROOT,State,json_write
from run_series import bfs_closure


def search(state,seconds=60,seed=1345001):
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    started=time.perf_counter();details=bfs_closure(state,seconds,seed)
    report=dict(method='direct_bfs_closure',name=state.name,seed=seed,initial=initial,
        seconds=time.perf_counter()-started,budget_seconds=seconds,
        correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2,**details)
    json_write(ROOT/'logs'/('followup_bfs_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('FOLLOWUP BFS RESULT',report,flush=True)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='JWST');p.add_argument('--seconds',type=float,default=60)
    p.add_argument('--seed',type=int,default=1345001);a=p.parse_args();search(State(a.name),a.seconds,a.seed)
