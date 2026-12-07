"""Route configurable scaffold chains around an articulation cube."""
import time, random, hashlib
from collections import deque, OrderedDict
import numpy as np
from runtime import ROOT, State, json_write
from scaffold import components_without, neighbours
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen, gjej_rrugen
from bfs_search import kerko_bfs

def paths_around(positions,actor,max_cells=3):
    labels,number=components_without(positions,actor)
    if number<2:
        return []
    origin=tuple(positions[actor]);occupied=set(map(tuple,positions))
    cells=set()
    for dx in range(-2,3):
        for dy in range(-2,3):
            for dz in range(-2,3):
                p=(origin[0]+dx,origin[1]+dy,origin[2]+dz)
                if abs(dx)+abs(dy)+abs(dz)<=3 and p not in occupied:
                    cells.add(p)
    contact={p:{labels[q] for q in neighbours(p) if q in labels} for p in cells}
    starts=[p for p in cells if contact[p]]
    result=set()
    for p in starts:
        queue=deque([(p,)])
        while queue:
            path=queue.popleft()
            covered=set().union(*(contact[q] for q in path))
            if len(covered)==number:
                canonical=min(path,path[::-1]);result.add(canonical)
                continue
            if len(path)>=max_cells:
                continue
            for adjacent in neighbours(path[-1]):
                if adjacent in cells and adjacent not in path:
                    queue.append(path+(adjacent,))
    return sorted(result,key=lambda x:(len(x),x))

def search(state,seconds=240,seed=612051,allow_correct=False,max_bridge=3,min_bridge=2,repair_gateway_seconds=0):
    rng=random.Random(seed);start=time.perf_counter();deadline=start+seconds
    stats=dict(graphs=0,placements=0,actor_routes=0,improvements=0,gateway_repairs=0)
    while time.perf_counter()<deadline:
        base=state.best.copy();positions=state.positions.copy();state.set_prefix(base)
        movable=set(kubet_e_levizshme(positions))
        wrong=[i for i in range(len(positions)) if state.target_map.get(tuple(positions[i]))!=int(state.types[i])]
        actors=[i for i in wrong if i not in movable];rng.shuffle(actors)
        helpers=list(movable) if allow_correct else [i for i in wrong if i in movable]
        cache=OrderedDict();found=False

        def tree(p,actor):
            key=(hashlib.blake2b(p.tobytes(),digest_size=16).digest(),actor)
            if key not in cache:
                cache[key]=nderto_pemen(p,actor);stats['graphs']+=1
                if len(cache)>8:
                    cache.popitem(last=False)
            return cache[key]

        def finish(p,commands,actor,used,path):
            if time.perf_counter()>=deadline:
                return False
            if actor not in kubet_e_levizshme(p):
                return False
            occupied=set(map(tuple,p))
            goals=[g for g,t in state.target_map.items() if t==int(state.types[actor]) and g not in occupied]
            t=tree(p,actor)
            routes=[(len(r),g,r) for g in goals if (r:=gjej_rrugen(t,g,actor))]
            for _,goal,route in sorted(routes)[:2]:
                stats['actor_routes']+=1
                all_commands=commands+route
                if (len(base)-1)//2+len(all_commands)>state.max_commands:
                    continue
                k=np.concatenate([base[:-1],np.asarray(all_commands,dtype=np.int64).ravel(),[-1]])
                if state.promote(k,'articulation_multi_bridge',dict(seed=seed,actor=actor,helpers=used,
                          bridge=[list(x) for x in path],goal=list(goal),**stats)):
                    stats['improvements']+=1
                    return True
                if allow_correct and time.perf_counter()<deadline:
                    _,temporary=state.evaluate(k)
                    if state.count(temporary)>=state.correct-max(2,len(used)-1):
                        before=state.fitness
                        details=dict(seed=seed,actor=actor,helpers=used,bridge=[list(x) for x in path],goal=list(goal))
                        def checkpoint(r,elapsed):state.promote(r['kromozomi'],'articulation_multi_bridge_typed_repair',details)
                        r=kerko_bfs(state.evaluate,k,state.types,state.targets,state.target_types,state.max_commands,
                            max_grafe=500,sekonda=min(8,max(.01,deadline-time.perf_counter())),kur_permiresohet=checkpoint)
                        state.promote(r['kromozomi'],'articulation_multi_bridge_typed_repair',details)
                        if repair_gateway_seconds>0 and state.fitness>=before-1e-12 and time.perf_counter()<deadline:
                            from diverse_gateway import DiverseGateway
                            repair_deadline=min(deadline,time.perf_counter()+repair_gateway_seconds)
                            repaired=r['kromozomi']
                            # Several displaced correct helpers may need several local gains.
                            for layer in range(max(2,len(used))):
                                if time.perf_counter()>=repair_deadline:break
                                old_local,_=state.evaluate(repaired)
                                motor=DiverseGateway(vlereso=state.evaluate,kromozomi=repaired,tipat=state.types,
                                    objektivat=state.targets,tipat_objektiv=state.target_types,max_komanda=state.max_commands,
                                    sekonda=min(10,repair_deadline-time.perf_counter()),max_grafe=2200,
                                    seed=seed+stats['actor_routes']*10+layer)
                                motor.parking_width=8
                                repair=motor.kerko(max_pune=1200);stats['gateway_repairs']+=1
                                stats['graphs']+=repair['grafe_bfs'];del motor
                                repaired=repair['kromozomi']
                                detail=dict(details,repair_gateway_seconds=repair_gateway_seconds,layer=layer)
                                state.promote(repaired,'articulation_multi_bridge_gateway_repair',detail)
                                new_local,_=state.evaluate(repaired)
                                if state.fitness<before-1e-12 or new_local>=old_local-1e-12:break
                        if state.fitness<before-1e-12:
                            stats['improvements']+=1
                            return True
            return False

        def place(p,commands,actor,used,path,index=0):
            if time.perf_counter()>=deadline:
                return False
            if index==len(path):
                return finish(p,commands,actor,used,path)
            target=path[index]
            available=set(kubet_e_levizshme(p))
            ordered=sorted([h for h in helpers if h not in used and h!=actor and h in available],
                           key=lambda h:int(np.abs(p[h]-target).sum())+(0 if h in wrong else 5))
            chosen=ordered[:3]+rng.sample(ordered[3:],min(2,len(ordered[3:])))
            for helper in chosen:
                if time.perf_counter()>=deadline:
                    break
                route=gjej_rrugen(tree(p,helper),target,helper)
                if not route:
                    continue
                moved=p.copy();moved[helper]=target;stats['placements']+=1
                if place(moved,commands+route,actor,used+[helper],path,index+1):
                    return True
            return False

        for actor in actors:
            if time.perf_counter()>=deadline:
                break
            paths=paths_around(positions,actor,max_cells=max_bridge)
            # One-cell bridges are handled separately; focus on new possibilities.
            paths=[p for p in paths if len(p)>=min_bridge]
            rng.shuffle(paths)
            paths.sort(key=len)
            for path in paths[:10]:
                if time.perf_counter()>=deadline:
                    break
                for order in (path,path[::-1]):
                    if place(positions,[],actor,[],order):
                        found=True;break
                if found:
                    break
            if found:
                break
        if not found:
            break
    report=dict(method='articulation_multi_bridge',name=state.name,seed=seed,allow_correct=allow_correct,max_bridge=max_bridge,min_bridge=min_bridge,repair_gateway_seconds=repair_gateway_seconds,seconds=time.perf_counter()-start,
                correct=state.correct,fitness=state.fitness,**stats)
    json_write(ROOT/'logs'/('multi_bridge_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('MULTI BRIDGE RESULT',report,flush=True)
    return report

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='Enterprise');p.add_argument('--seconds',type=float,default=240);p.add_argument('--seed',type=int,default=612051);p.add_argument('--paid',action='store_true');p.add_argument('--max-bridge',type=int,default=3);p.add_argument('--min-bridge',type=int,default=2)
    p.add_argument('--gateway-repair',type=float,default=0)
    a=p.parse_args();s=State(a.name);search(s,a.seconds,a.seed,a.paid,a.max_bridge,a.min_bridge,a.gateway_repair)
