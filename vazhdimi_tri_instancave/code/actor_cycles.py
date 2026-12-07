"""Remove cube round trips interleaved with moves of other cubes."""
import time
import numpy as np
from runtime import ROOT, State, official, json_write

def groups(state):
    commands=state.best[:-1].reshape(-1,2)
    cubes=official.ProgrammableCubes(state.initial)
    histories={i:{tuple(p):0} for i,p in enumerate(state.initial)}
    indices={i:[] for i in range(len(state.types))}
    proposals=set()
    for index,(actor,move) in enumerate(commands):
        actor=int(actor);move=int(move)
        cubes.apply_single_update_step(actor,move)
        indices[actor].append(index)
        point=tuple(cubes.cube_position[actor])
        if point in histories[actor]:
            group=tuple(indices[actor][histories[actor][point]:])
            if group:proposals.add(group)
        histories[actor][point]=len(indices[actor])
    for group in indices.values():
        if group:proposals.add(tuple(group))
    return sorted(proposals,key=lambda x:(-len(x),x))

def search(state,seconds=180,seed=333):
    start=time.perf_counter();deadline=start+seconds;trials=improvements=0
    original=state.fitness
    while time.perf_counter()<deadline:
        proposals=groups(state);found=False
        commands=state.best[:-1].reshape(-1,2)
        for group in proposals:
            if time.perf_counter()>=deadline:break
            mask=np.ones(len(commands),dtype=np.bool_);mask[list(group)]=False
            k=np.concatenate([commands[mask].ravel(),[-1]])
            f,p=state.full(k);trials+=1
            if f<state.fitness-1e-12 and state.count(p)>=state.correct:
                if state.promote(k,'interleaved_actor_cycle_pruning',dict(seed=seed,removed_commands=len(group),indices=list(group))):
                    improvements+=1;found=True;break
        if not found:break
    report=dict(method='interleaved_actor_cycle_pruning',name=state.name,seed=seed,trials=trials,
                improvements=improvements,before=original,after=state.fitness,seconds=time.perf_counter()-start)
    json_write(ROOT/'logs'/('actor_cycles_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('ACTOR CYCLE RESULT',report,flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='ISS');p.add_argument('--seconds',type=float,default=180)
    a=p.parse_args();search(State(a.name),a.seconds)
