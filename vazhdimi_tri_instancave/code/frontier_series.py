"""A further finite continuation from the currently verified incumbents."""
import time
from runtime import ROOT,State,json_write
import paid_bridge,multi_bridge,diverse_gateway
from run_series import bfs_closure

def run(name):
    state=State(name);history=[]
    seed_base=974000 if name=='JWST' else 984000
    plan=[('paid_single_bridge',paid_bridge.search,120),
          ('diverse_gateway',diverse_gateway.search,90),
          ('bfs_closure',bfs_closure,20)]
    for index,(method,function,seconds) in enumerate(plan):
        start=time.perf_counter();before=dict(correct=state.correct,fitness=state.fitness)
        function(state,seconds,seed_base+index)
        history.append(dict(method=method,seed=seed_base+index,seconds=time.perf_counter()-start,before=before,
                            after=dict(correct=state.correct,fitness=state.fitness)))
        json_write(ROOT/'logs'/('frontier_'+name+'_'+str(seed_base)+'.json'),dict(name=name,method='further_frontier_series',status='running',history=history))
    start=time.perf_counter();before=dict(correct=state.correct,fitness=state.fitness)
    multi_bridge.search(state,180,seed_base+3,True,4,4)
    history.append(dict(method='paid_multi_bridge_4',seed=seed_base+3,seconds=time.perf_counter()-start,before=before,
                        after=dict(correct=state.correct,fitness=state.fitness)))
    json_write(ROOT/'logs'/('frontier_'+name+'_'+str(seed_base)+'.json'),dict(name=name,method='further_frontier_series',status='completed',history=history))
    print('FRONTIER SERIES COMPLETE',name,state.correct,state.fitness,flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='Enterprise');a=p.parse_args();run(a.name)
