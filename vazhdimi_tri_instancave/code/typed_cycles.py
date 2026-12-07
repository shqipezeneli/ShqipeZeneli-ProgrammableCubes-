"""Prune exchanges of interchangeable cube types; replay every accepted rewrite."""
import time, hashlib
from collections import defaultdict
import numpy as np
from runtime import ROOT, State, official, json_write
from prune import remove_loops


def proposals(state, deadline):
    commands=state.best[:-1].reshape(-1,2)
    cubes=official.ProgrammableCubes(state.initial)
    positions=state.initial.copy()
    closed=[defaultdict(list) for _ in state.types]
    started=np.zeros(len(positions),dtype=np.int64)
    visitors=defaultdict(set)
    indices=[[] for _ in state.types]
    for actor,point in enumerate(positions):visitors[tuple(point)].add(actor)
    pairs={};whole=[];seen={}

    def signature(board):
        order=np.lexsort((board[:,2],board[:,1],board[:,0],state.types))
        return hashlib.blake2b(board[order].tobytes(),digest_size=20).digest()

    seen[signature(positions)]=0
    for index,(actor,move) in enumerate(commands):
        if time.perf_counter()>=deadline:break
        actor=int(actor);old=tuple(positions[actor]);right=index+1
        cubes.apply_single_update_step(actor,int(move))
        positions=cubes.cube_position.copy();new=tuple(positions[actor]);indices[actor].append(index)
        key=signature(positions)
        if key in seen and right>seen[key]:whole.append((seen[key],right))
        seen[key]=right
        if new==old:continue
        closed[actor][old].append((int(started[actor]),right));started[actor]=right
        for other in list(visitors[new]):
            if other==actor or state.types[other]!=state.types[actor]:continue
            other_point=tuple(positions[other])
            left=None
            for a,b in closed[actor].get(other_point,[])[-3:]:
                for c,d in closed[other].get(new,[])[-3:]:
                    lo=max(a,c);hi=min(b,d)
                    if lo<hi and (left is None or lo>left):left=lo
            if left is None:continue
            group=tuple(i for cube in (actor,other) for i in indices[cube] if left<=i<right)
            if len(group)<2:continue
            pair=tuple(sorted((actor,other)))
            candidate=dict(kind='pair',actors=pair,left=left,right=right,group=group,removed=len(group))
            identity=(pair,left,right)
            pairs[identity]=candidate
        visitors[new].add(actor)
    result=list(pairs.values())
    result.extend(dict(kind='whole',left=a,right=b,removed=b-a) for a,b in whole)
    result.sort(key=lambda p:-p['removed'])
    return result


def search(state,seconds=180,seed=1085001):
    started=time.perf_counter();deadline=started+seconds;trials=improvements=generated=0
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    remove_loops(state)
    while time.perf_counter()<deadline:
        candidates=proposals(state,deadline);generated+=len(candidates);found=False
        commands=state.best[:-1].reshape(-1,2)
        print('TYPE EXCHANGE CANDIDATES',state.name,len(candidates),flush=True)
        for candidate in candidates:
            if time.perf_counter()>=deadline:break
            left,right=candidate['left'],candidate['right']
            if candidate['kind']=='pair':
                a,b=candidate['actors'];rewritten=commands.copy()
                tail=rewritten[right:,0]
                tail[:]=np.where(tail==a,b,np.where(tail==b,a,tail))
                keep=np.ones(len(commands),dtype=np.bool_);keep[list(candidate['group'])]=False
                rewritten=rewritten[keep]
            else:
                def prefix_at(index):
                    k=np.concatenate([commands[:index].ravel(),[-1]])
                    return state.full(k)[1]
                earlier=prefix_at(left);later=prefix_at(right)
                lookup={tuple(p):i for i,p in enumerate(earlier)}
                if set(lookup)!=set(map(tuple,later)):continue
                permutation=np.asarray([lookup[tuple(p)] for p in later])
                if not np.array_equal(state.types,state.types[permutation]):continue
                tail=commands[right:].copy();tail[:,0]=permutation[tail[:,0]]
                rewritten=np.concatenate([commands[:left],tail])
            k=np.concatenate([rewritten.ravel(),[-1]])
            f,p=state.full(k);trials+=1
            if f<state.fitness-1e-12 and state.count(p)>=state.correct:
                details=dict(seed=seed,**{k:v for k,v in candidate.items() if k!='group'})
                if state.promote(k,'typed_exchange_cycle_pruning',details):
                    remove_loops(state)
                    found=True;improvements+=1;break
        if not found:break
    report=dict(method='typed_exchange_cycle_pruning',name=state.name,seed=seed,
        seconds=time.perf_counter()-started,budget_seconds=seconds,initial=initial,
        generated_candidates=generated,trials=trials,improvements=improvements,
        correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    json_write(ROOT/'logs'/('typed_cycles_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('TYPE EXCHANGE RESULT',report,flush=True)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='ISS');p.add_argument('--seconds',type=float,default=180)
    p.add_argument('--seed',type=int,default=1085001);a=p.parse_args();search(State(a.name),a.seconds,a.seed)
