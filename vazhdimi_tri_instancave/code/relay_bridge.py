"""Repair the scaffold helper's typed slot before moving the articulation actor."""
import time,random,hashlib
from collections import OrderedDict
import numpy as np
from runtime import ROOT,State,json_write
from scaffold import bridge_cells
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen,gjej_rrugen

def search(state,seconds=180,seed=1004001):
    start=time.perf_counter();deadline=start+seconds;rng=random.Random(seed)
    graphs=relay_routes=trials=improvements=0
    while time.perf_counter()<deadline:
        base=state.best.copy();p=state.positions.copy();state.set_prefix(base)
        movable=set(kubet_e_levizshme(p))
        wrong=[i for i in range(len(p)) if state.target_map.get(tuple(p[i]))!=int(state.types[i])]
        actors=[i for i in wrong if i not in movable];rng.shuffle(actors)
        helpers=[i for i in movable if i not in wrong]
        cache=OrderedDict();found=False
        def tree(board,cube):
            nonlocal graphs
            key=(hashlib.blake2b(board.tobytes(),digest_size=16).digest(),cube)
            if key not in cache:
                cache[key]=nderto_pemen(board,cube);graphs+=1
                if len(cache)>10:cache.popitem(last=False)
            return cache[key]
        for actor in actors:
            if time.perf_counter()>=deadline:break
            for bridge in bridge_cells(p,actor):
                candidates=sorted(helpers,key=lambda h:int(np.abs(p[h]-bridge).sum()))[:6]
                others=[h for h in helpers if h not in candidates]
                candidates+=rng.sample(others,min(3,len(others)))
                for helper in candidates:
                    if time.perf_counter()>=deadline:break
                    first=gjej_rrugen(tree(p,helper),bridge,helper)
                    if not first:continue
                    p1=p.copy();p1[helper]=bridge
                    movable1=set(kubet_e_levizshme(p1))
                    vacancy=tuple(p[helper])
                    replacements=[r for r in wrong if r!=actor and r in movable1 and state.types[r]==state.types[helper]]
                    replacements.sort(key=lambda r:int(np.abs(p1[r]-p[helper]).sum()))
                    for replacement in replacements[:8]:
                        if time.perf_counter()>=deadline:break
                        second=gjej_rrugen(tree(p1,replacement),vacancy,replacement)
                        if not second:continue
                        relay_routes+=1
                        p2=p1.copy();p2[replacement]=vacancy
                        if actor not in kubet_e_levizshme(p2):continue
                        occupied=set(map(tuple,p2))
                        goals=[g for g,t in state.target_map.items() if t==int(state.types[actor]) and g not in occupied]
                        actor_tree=tree(p2,actor)
                        routes=[(len(r),g,r) for g in goals if (r:=gjej_rrugen(actor_tree,g,actor))]
                        for _,goal,third in sorted(routes)[:2]:
                            commands=first+second+third
                            if (len(base)-1)//2+len(commands)>state.max_commands:continue
                            k=np.concatenate([base[:-1],np.asarray(commands,dtype=np.int64).ravel(),[-1]])
                            f,actual=state.evaluate(k);trials+=1
                            if f<state.fitness-1e-12:
                                expected=p2.copy();expected[actor]=goal
                                if not np.array_equal(expected,actual):raise RuntimeError('Relay path differs from official simulator')
                                if state.promote(k,'relay_bridge_before_actor',dict(seed=seed,actor=actor,helper=helper,
                                      replacement=replacement,bridge=list(bridge),vacated_goal=list(vacancy),goal=list(goal),graphs=graphs)):
                                    improvements+=1;found=True;break
                        if found:break
                    if found:break
                if found:break
            if found:break
        if not found:break
    report=dict(method='relay_bridge_before_actor',name=state.name,seed=seed,seconds=time.perf_counter()-start,
                graphs=graphs,relay_routes=relay_routes,trials=trials,improvements=improvements,
                correct=state.correct,fitness=state.fitness)
    json_write(ROOT/'logs'/('relay_bridge_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('RELAY BRIDGE RESULT',report,flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='Enterprise');p.add_argument('--seconds',type=float,default=180);p.add_argument('--seed',type=int,default=1004001)
    a=p.parse_args();search(State(a.name),a.seconds,a.seed)
