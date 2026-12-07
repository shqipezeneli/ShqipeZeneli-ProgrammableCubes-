"""Use a correct cube as scaffold, then repair its vacated typed target."""
import time,random
from collections import OrderedDict
import numpy as np
from runtime import ROOT,State,json_write
from scaffold import bridge_cells
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen,gjej_rrugen
from bfs_search import kerko_bfs

def search(state,seconds=300,seed=712001):
    start=time.perf_counter();deadline=start+seconds;rng=random.Random(seed)
    graphs=repairs=improvements=0
    while time.perf_counter()<deadline:
        base=state.best.copy();p=state.positions.copy();state.set_prefix(base)
        movable=set(kubet_e_levizshme(p))
        wrong=[i for i in range(len(p)) if state.target_map.get(tuple(p[i]))!=int(state.types[i])]
        actors=[i for i in wrong if i not in movable];rng.shuffle(actors)
        helpers=[i for i in movable if i not in wrong]
        cache=OrderedDict();found=False
        for actor in actors:
            if time.perf_counter()>=deadline:break
            bridges=bridge_cells(p,actor);rng.shuffle(bridges)
            for bridge in bridges:
                selected=sorted(helpers,key=lambda h:int(np.abs(p[h]-bridge).sum()))[:5]
                extra=[h for h in helpers if h not in selected]
                selected+=rng.sample(extra,min(3,len(extra)))
                for helper in selected:
                    if time.perf_counter()>=deadline:break
                    if helper not in cache:
                        cache[helper]=nderto_pemen(p,helper);graphs+=1
                        if len(cache)>8:cache.popitem(last=False)
                    route=gjej_rrugen(cache[helper],bridge,helper)
                    if not route:continue
                    moved=p.copy();moved[helper]=bridge
                    if actor not in kubet_e_levizshme(moved):continue
                    occupied=set(map(tuple,moved))
                    goals=[g for g,t in state.target_map.items() if t==int(state.types[actor]) and g not in occupied]
                    actor_tree=nderto_pemen(moved,actor);graphs+=1
                    routes=[(len(r),g,r) for g in goals if (r:=gjej_rrugen(actor_tree,g,actor))]
                    for _,goal,actor_route in sorted(routes)[:2]:
                        if time.perf_counter()>=deadline:break
                        commands=route+actor_route
                        if (len(base)-1)//2+len(commands)>state.max_commands:continue
                        k=np.concatenate([base[:-1],np.asarray(commands,dtype=np.int64).ravel(),[-1]])
                        details=dict(seed=seed,actor=actor,helper=helper,bridge=list(bridge),goal=list(goal),graphs=graphs)
                        if state.promote(k,'paid_bridge_direct',details):
                            found=True;improvements+=1;break
                        repairs+=1
                        def checkpoint(r,elapsed):state.promote(r['kromozomi'],'paid_bridge_typed_repair',details)
                        r=kerko_bfs(state.evaluate,k,state.types,state.targets,state.target_types,state.max_commands,
                            max_grafe=400,sekonda=min(8,max(.01,deadline-time.perf_counter())),kur_permiresohet=checkpoint)
                        if state.promote(r['kromozomi'],'paid_bridge_typed_repair',details) or state.fitness<state.objective(p,(len(base)-1)//2)-1e-12:
                            found=True;improvements+=1;break
                    if found:break
                if found:break
            if found:break
        if not found:break
    report=dict(method='paid_bridge_with_typed_repair',name=state.name,seed=seed,graphs=graphs,repairs=repairs,
                improvements=improvements,seconds=time.perf_counter()-start,correct=state.correct,fitness=state.fitness)
    json_write(ROOT/'logs'/('paid_bridge_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('PAID BRIDGE RESULT',report,flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='Enterprise');p.add_argument('--seconds',type=float,default=300);p.add_argument('--seed',type=int,default=712001)
    a=p.parse_args();search(State(a.name),a.seconds,a.seed)
