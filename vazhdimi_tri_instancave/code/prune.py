"""Officially verified sequence pruning, permitting equally good typed placements."""
import time, hashlib, random
import numpy as np
from runtime import ROOT, State, official, json_write

def remove_loops(state):
    start=time.perf_counter()
    cubes=official.ProgrammableCubes(state.initial)
    commands=[]
    def key():
        return hashlib.blake2b(cubes.cube_position.tobytes(),digest_size=20).digest()
    hashes=[key()]
    seen={hashes[0]:0}
    ineffective=loops=0
    for actor,move in state.best[:-1].reshape(-1,2):
        moved=cubes.apply_single_update_step(int(actor),int(move))
        if not moved:
            ineffective+=1
            continue
        commands.append((int(actor),int(move)))
        fingerprint=key()
        if fingerprint in seen:
            index=seen[fingerprint]
            loops+=len(commands)-index
            for h in hashes[index+1:]:
                seen.pop(h,None)
            commands=commands[:index]
            hashes=hashes[:index+1]
        else:
            hashes.append(fingerprint)
            seen[fingerprint]=len(commands)
    k=np.concatenate([np.asarray(commands,dtype=np.int64).ravel(),[-1]])
    if not np.array_equal(cubes.cube_position,state.positions):
        raise RuntimeError('Official replay endpoint differs')
    changed=state.promote(k,'remove_ineffective_and_state_cycles',dict(ineffective=ineffective,loop_commands=loops))
    report=dict(method='remove_ineffective_and_state_cycles',name=state.name,ineffective=ineffective,
                loop_commands=loops,improved=changed,seconds=time.perf_counter()-start)
    print('LOOP PRUNING',report,flush=True)
    return report

def search(state,seconds=120,seed=101):
    start=time.perf_counter()
    rng=random.Random(seed)
    before=state.fitness
    evaluations=0
    changes=0
    sizes=[1,2,4,8,16,32,64,128]
    for block in sizes:
        # Each size has its own share; a large block cannot exhaust all time.
        deadline=min(start+seconds,time.perf_counter()+seconds/len(sizes))
        again=True
        while again and time.perf_counter()<deadline:
            again=False
            k=state.best.copy()
            n=(len(k)-1)//2
            starts=list(range(max(0,n-block+1)))
            rng.shuffle(starts)
            for i in starts:
                if time.perf_counter()>=deadline:
                    break
                candidate=np.concatenate([k[:2*i],k[2*(i+block):]])
                f,p=state.full(candidate)
                evaluations+=1
                if f<state.fitness-1e-12 and state.count(p)>=state.correct:
                    if state.promote(candidate,'typed_fitness_block_pruning',dict(seed=seed,index=i,block=block)):
                        changes+=1
                        again=True
                        break
    report=dict(method='typed_fitness_block_pruning',name=state.name,seed=seed,before=before,after=state.fitness,
                evaluations=evaluations,improvements=changes,seconds=time.perf_counter()-start)
    json_write(ROOT/'logs'/('pruning_'+state.name+'_'+str(seed)+'.json'),report)
    print('PRUNING RESULT',report,flush=True)
    return report

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='ISS');p.add_argument('--seconds',type=float,default=120)
    a=p.parse_args();s=State(a.name);remove_loops(s);search(s,a.seconds)
