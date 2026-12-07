"""Iterated search retaining several temporarily inferior, distinct configurations."""
import time, random, gc, hashlib
import numpy as np
from runtime import ROOT, State, json_write
from levizjet import levizjet_e_lejuara
from gjeometria import kubet_e_levizshme
from bfs_search import kerko_bfs
from continuous_search import wide_gateway_class

Gateway = wide_gateway_class()

def search(state, seconds=300, seed=731001):
    rng=random.Random(seed)
    start=time.perf_counter()
    deadline=start+seconds
    history=[]
    trials=0
    pool=[]
    base_fitness=state.fitness
    base_correct=state.correct
    while time.perf_counter()<deadline:
        trial_start=time.perf_counter()
        trials+=1
        # Alternate restarts from the incumbent and promising distinct intermediates.
        if pool and trials%3:
            selected=rng.choice(pool)
            k=selected['k'].copy()
        else:
            k=state.best.copy()
        state.set_prefix(k)
        f,p=state.evaluate(k)
        visited={hashlib.blake2b(p.tobytes(),digest_size=16).digest()}
        steps=1+rng.randrange(6)
        applied=0
        for _ in range(steps):
            if time.perf_counter()>=deadline or (len(k)-1)//2>=state.max_commands:
                break
            moves=levizjet_e_lejuara(p)
            if not moves:
                break
            occupied={tuple(point):int(t) for point,t in zip(p,state.types)}
            goals=np.asarray([point for point,t in state.target_map.items() if occupied.get(point)!=t],dtype=np.int64)
            near=[]
            for actor,cmd in moves:
                if len(goals) and int(np.abs(goals-p[actor]).sum(axis=1).min())<=3:
                    near.append((actor,cmd))
            choices=near if near and rng.random()<0.8 else moves
            choices=list(choices);rng.shuffle(choices)
            for actor,cmd in choices[:24]:
                candidate=np.concatenate([k[:-1],[actor,cmd,-1]]).astype(np.int64)
                f0,p0=state.evaluate(candidate)
                key=hashlib.blake2b(p0.tobytes(),digest_size=16).digest()
                if key not in visited:
                    k,f,p=candidate,f0,p0
                    visited.add(key);applied+=1
                    break
            state.promote(k,'escape_perturbation',dict(seed=seed,trial=trials,steps=applied))
        for layer in range(4):
            remaining=deadline-time.perf_counter()
            if remaining<=0:
                break
            def checkpoint(result, elapsed):
                state.promote(result['kromozomi'],'escape_bfs',dict(seed=seed,trial=trials,layer=layer))
            result=kerko_bfs(state.evaluate,k,state.types,state.targets,state.target_types,state.max_commands,
                             max_grafe=1500,sekonda=min(12,remaining),kur_permiresohet=checkpoint)
            k=result['kromozomi'].copy()
            state.promote(k,'escape_bfs',dict(seed=seed,trial=trials,layer=layer))
            remaining=deadline-time.perf_counter()
            if remaining<=0:
                break
            motor=Gateway(vlereso=state.evaluate,kromozomi=k,tipat=state.types,objektivat=state.targets,
                          tipat_objektiv=state.target_types,max_komanda=state.max_commands,
                          sekonda=min(18,remaining),max_grafe=2000,seed=seed+trials*100+layer)
            motor.parking_width=6+2*(trials%4)
            result=motor.kerko(max_pune=800)
            k=result['kromozomi'].copy()
            state.promote(k,'escape_gateway',dict(seed=seed,trial=trials,layer=layer))
            del motor
        f,p=state.evaluate(k)
        correct=state.count(p)
        key=hashlib.blake2b(p.tobytes(),digest_size=16).hexdigest()
        if correct>=state.correct-5:
            movable=set(kubet_e_levizshme(p))
            movable_wrong=sum(i in movable and state.target_map.get(tuple(p[i]))!=int(state.types[i]) for i in range(len(p)))
            entry=dict(k=k.copy(),key=key,f=float(f),correct=correct,movable_wrong=movable_wrong)
            pool=[e for e in pool if e['key']!=key]
            pool.append(entry)
            # Preserve high-fitness states and some structurally different ones.
            pool.sort(key=lambda e:(-e['correct'],e['f']))
            head=pool[:3]
            tail=sorted(pool[3:],key=lambda e:(-e['movable_wrong'],e['f']))[:3]
            pool=head+tail
        history.append(dict(trial=trials,seed=seed,perturbation_steps=applied,temporary_correct=correct,
                            temporary_fitness=float(f),best_fitness=state.fitness,best_correct=state.correct,
                            pool_size=len(pool),seconds=time.perf_counter()-trial_start))
        json_write(ROOT/'logs'/('escape_'+state.name+'_'+str(seed)+'.json'),dict(
            method='iterated_perturbation_with_intermediate_pool',name=state.name,seed=seed,
            history=history,initial_fitness=base_fitness,initial_correct=base_correct,
            best_fitness=state.fitness,best_correct=state.correct,elapsed=time.perf_counter()-start))
        print('ESCAPE',state.name,history[-1],flush=True)
        gc.collect()
    return history

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='JWST');p.add_argument('--seconds',type=float,default=300);p.add_argument('--seed',type=int,default=731001)
    a=p.parse_args();s=State(a.name);search(s,a.seconds,a.seed)
