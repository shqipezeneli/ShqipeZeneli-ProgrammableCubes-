"""Final command cleanup without reducing the number of correctly typed cubes."""
import time
from runtime import ROOT,State,json_write
import prune,actor_cycles
from route_compression import shkurto_rruget

def search(state,seconds=60):
    before=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    start=time.perf_counter()
    prune.remove_loops(state)
    actor_cycles.search(state,seconds,seed=1191)
    result=shkurto_rruget(state.full,state.best,state.initial,sekonda=seconds)
    state.promote(result['kromozomi'],'consecutive_route_compression',dict(seconds=seconds,graphs=result.get('grafe_bfs')))
    prune.search(state,seconds,seed=1192)
    record=dict(method='final_polish',name=state.name,seconds=time.perf_counter()-start,before=before,
                after=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2))
    json_write(ROOT/'logs'/('polish_'+state.name+'_'+str(time.time_ns())+'.json'),record)
    print('FINAL POLISH',record,flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='ISS');p.add_argument('--seconds',type=float,default=60)
    a=p.parse_args();search(State(a.name),a.seconds)
