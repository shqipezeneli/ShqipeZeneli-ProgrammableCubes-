"""Test type-preserving permutation cycles of two to six interleaved actors."""
import time
import numpy as np
from runtime import ROOT, State, official, json_write
from prune import remove_loops


def proposals(state,deadline,max_cycle=6,anchor_count=20):
    commands=state.best[:-1].reshape(-1,2);n=len(state.types)
    stride=max(1,len(commands)//anchor_count)
    cubes=official.ProgrammableCubes(state.initial)
    anchors=[];indices=[[] for _ in range(n)];result={}
    for index,(actor,move) in enumerate(commands):
        if time.perf_counter()>=deadline:break
        if index%stride==0:
            anchors.append(dict(left=index,lookup={tuple(p):i for i,p in enumerate(cubes.cube_position)},edges=np.arange(n)))
        actor=int(actor);cubes.apply_single_update_step(actor,int(move));indices[actor].append(index)
        point=tuple(cubes.cube_position[actor]);right=index+1
        for anchor in anchors:
            other=anchor['lookup'].get(point,-1)
            if other>=0 and state.types[other]!=state.types[actor]:other=-1
            edges=anchor['edges'];edges[actor]=other
            if other<0 or other==actor:continue
            cycle=[actor];current=other
            while current>=0 and current not in cycle and len(cycle)<max_cycle:
                cycle.append(int(current));current=int(edges[current])
            if current!=actor or len(cycle)<2:continue
            left=anchor['left'];actors=tuple(sorted(cycle))
            group=tuple(i for cube in cycle for i in indices[cube] if left<=i<right)
            if len(group)<=len(cycle):continue
            key=(left,right,actors)
            result[key]=dict(left=left,right=right,actors=actors,
                remap={int(a):int(edges[a]) for a in cycle},group=group,removed=len(group))
    return sorted(result.values(),key=lambda r:-r['removed'])


def search(state,seconds=180,seed=1115001,anchor_count=20,max_cycle=6):
    started=time.perf_counter();deadline=started+seconds
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    trials=generated=improvements=0;remove_loops(state)
    while time.perf_counter()<deadline:
        candidates=proposals(state,deadline,max_cycle,anchor_count);generated+=len(candidates);found=False
        commands=state.best[:-1].reshape(-1,2)
        print('MULTI TYPE CANDIDATES',state.name,len(candidates),flush=True)
        for candidate in candidates:
            if time.perf_counter()>=deadline:break
            rewritten=commands.copy();permutation=np.arange(len(state.types))
            for a,b in candidate['remap'].items():permutation[a]=b
            tail=rewritten[candidate['right']:,0];tail[:]=permutation[tail]
            keep=np.ones(len(commands),dtype=np.bool_);keep[list(candidate['group'])]=False
            k=np.concatenate([rewritten[keep].ravel(),[-1]])
            f,p=state.full(k);trials+=1
            if f<state.fitness-1e-12 and state.count(p)>=state.correct:
                details=dict(seed=seed,**{k:v for k,v in candidate.items() if k!='group'})
                if state.promote(k,'typed_subset_cycle_pruning',details):
                    remove_loops(state);improvements+=1;found=True;break
        if not found:break
    report=dict(method='typed_subset_cycle_pruning',name=state.name,seed=seed,
        seconds=time.perf_counter()-started,budget_seconds=seconds,initial=initial,anchor_count=anchor_count,max_cycle=max_cycle,
        generated_candidates=generated,trials=trials,improvements=improvements,
        correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    json_write(ROOT/'logs'/('typed_multi_cycles_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('MULTI TYPE RESULT',report,flush=True)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='ISS');p.add_argument('--seconds',type=float,default=180)
    p.add_argument('--seed',type=int,default=1115001);p.add_argument('--anchors',type=int,default=20)
    p.add_argument('--max-cycle',type=int,default=6);a=p.parse_args();search(State(a.name),a.seconds,a.seed,a.anchors,a.max_cycle)
