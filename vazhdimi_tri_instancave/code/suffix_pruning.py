"""Cache an official prefix to test late deletions faster; fully replay every new best."""
import time,random
import numpy as np
from runtime import ROOT,State,official,json_write

def search(state,seconds=60,window=1200,seed=13901):
    start=time.perf_counter();deadline=start+seconds;rng=random.Random(seed)
    initial=state.fitness;cut=max(0,(len(state.best)-1)//2-window)
    prefix=np.concatenate([state.best[:2*cut],[-1]])
    state.set_prefix(prefix)
    trials=improvements=0
    # Try each late actor's interleaved round trips and all late commands.
    k=state.best.copy();commands=k[:-1].reshape(-1,2)
    cubes=official.ProgrammableCubes(state.fast_positions)
    indices={i:[] for i in range(len(state.types))}
    seen={i:{tuple(p):0} for i,p in enumerate(state.fast_positions)}
    proposals=set()
    for i,(a,m) in enumerate(commands[cut:],start=cut):
        a=int(a);cubes.apply_single_update_step(a,int(m));indices[a].append(i)
        point=tuple(cubes.cube_position[a])
        if point in seen[a]:
            group=tuple(indices[a][seen[a][point]:])
            if group:proposals.add(group)
        seen[a][point]=len(indices[a])
    proposals.update(tuple(v) for v in indices.values() if v)
    for group in sorted(proposals,key=lambda g:-len(g)):
        if time.perf_counter()>=start+seconds*.5:break
        mask=np.ones(len(commands),dtype=np.bool_);mask[list(group)]=False
        candidate=np.concatenate([commands[mask].ravel(),[-1]])
        f,p=state.evaluate(candidate);trials+=1
        if f<state.fitness-1e-12 and state.count(p)>=state.correct:
            if state.promote(candidate,'cached_suffix_actor_pruning',dict(seed=seed,cut=cut,removed=len(group))):
                improvements+=1
                # Group indices refer to this sequence; rebuild on a later run.
                break
    for size in (1,2,4,8,16,32,64):
        if time.perf_counter()>=deadline:break
        phase_end=min(deadline,time.perf_counter()+seconds/14)
        again=True
        while again and time.perf_counter()<phase_end:
            again=False;k=state.best.copy();n=(len(k)-1)//2
            starts=list(range(cut,max(cut,n-size+1)));rng.shuffle(starts)
            for i in starts:
                if time.perf_counter()>=phase_end:break
                candidate=np.concatenate([k[:2*i],k[2*(i+size):]])
                f,p=state.evaluate(candidate);trials+=1
                if f<state.fitness-1e-12 and state.count(p)>=state.correct:
                    if state.promote(candidate,'cached_suffix_block_pruning',dict(seed=seed,cut=cut,index=i,block=size)):
                        improvements+=1;again=True;break
    report=dict(method='cached_suffix_pruning',name=state.name,seed=seed,window=window,cut=cut,
                seconds=time.perf_counter()-start,trials=trials,improvements=improvements,before=initial,after=state.fitness)
    json_write(ROOT/'logs'/('suffix_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('SUFFIX RESULT',report,flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='Enterprise');p.add_argument('--seconds',type=float,default=60)
    a=p.parse_args();search(State(a.name),a.seconds)
