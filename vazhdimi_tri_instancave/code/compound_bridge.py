"""Bridge an articulation, then repair with BFS and a two-helper gateway.

The temporary scaffold may reduce fitness. Only an independently replayed
candidate better than the saved incumbent can become a global checkpoint.
"""
import time, random
from collections import OrderedDict
import numpy as np
from runtime import ROOT, State, json_write
from scaffold import bridge_cells
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen, gjej_rrugen
from bfs_search import kerko_bfs
from diverse_gateway import DiverseGateway


def search(state, seconds=300, seed=1065001, diverse_goals=False, repair_seconds=16):
    started=time.perf_counter();deadline=started+seconds;rng=random.Random(seed)
    stats=dict(graphs=0,temporary_candidates=0,repair_calls=0,improvements=0)
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    trace=[]
    while time.perf_counter()<deadline:
        base=state.best.copy();positions=state.positions.copy();state.set_prefix(base)
        before=state.fitness
        movable=set(kubet_e_levizshme(positions))
        wrong={i for i in range(len(positions)) if state.target_map.get(tuple(positions[i]))!=int(state.types[i])}
        actors=list(wrong-movable);rng.shuffle(actors)
        helpers=list(movable);cache=OrderedDict();found=False
        for actor in actors:
            if time.perf_counter()>=deadline:break
            bridges=bridge_cells(positions,actor);rng.shuffle(bridges)
            for bridge in bridges:
                ordered=sorted(helpers,key=lambda h:int(np.abs(positions[h]-bridge).sum())+(0 if h in wrong else 3))
                selected=ordered[:6]+rng.sample(ordered[6:],min(3,len(ordered[6:])))
                for helper in selected:
                    if time.perf_counter()>=deadline:break
                    if helper not in cache:
                        cache[helper]=nderto_pemen(positions,helper);stats['graphs']+=1
                        if len(cache)>10:cache.popitem(last=False)
                    first=gjej_rrugen(cache[helper],bridge,helper)
                    if not first:continue
                    moved=positions.copy();moved[helper]=bridge
                    if actor not in kubet_e_levizshme(moved):continue
                    occupied=set(map(tuple,moved))
                    goals=[g for g,t in state.target_map.items() if t==int(state.types[actor]) and g not in occupied]
                    tree=nderto_pemen(moved,actor);stats['graphs']+=1
                    routes=[(len(r),g,r) for g in goals if (r:=gjej_rrugen(tree,g,actor))]
                    rng.shuffle(routes);routes.sort(key=lambda x:x[0])
                    selected_routes=routes[:3]
                    if diverse_goals and routes:
                        selected_routes=routes[:1]+rng.sample(routes[1:],min(3,len(routes[1:])))
                    for _,goal,second in selected_routes:
                        if time.perf_counter()>=deadline:break
                        commands=first+second
                        if (len(base)-1)//2+len(commands)>state.max_commands:continue
                        k=np.concatenate([base[:-1],np.asarray(commands,dtype=np.int64).ravel(),[-1]])
                        stats['temporary_candidates']+=1
                        details=dict(seed=seed,actor=actor,helper=helper,bridge=list(bridge),goal=list(goal),
                            diverse_goals=diverse_goals,repair_seconds=repair_seconds)
                        if state.promote(k,'compound_bridge_direct',details):found=True;break
                        f,p=state.evaluate(k)
                        if state.count(p)<state.correct-1:continue
                        stats['repair_calls']+=1
                        def checkpoint(result,elapsed):
                            state.promote(result['kromozomi'],'compound_bridge_bfs_repair',details)
                        result=kerko_bfs(state.evaluate,k,state.types,state.targets,state.target_types,state.max_commands,
                            sekonda=min(3,max(.01,deadline-time.perf_counter())),max_grafe=200,kur_permiresohet=checkpoint)
                        k=result['kromozomi']
                        state.promote(k,'compound_bridge_bfs_repair',details)
                        if time.perf_counter()<deadline and state.fitness>=before-1e-12:
                            motor=DiverseGateway(vlereso=state.evaluate,kromozomi=k,tipat=state.types,
                                objektivat=state.targets,tipat_objektiv=state.target_types,max_komanda=state.max_commands,
                                sekonda=min(repair_seconds,deadline-time.perf_counter()),max_grafe=4000 if repair_seconds>16 else 2400,
                                seed=seed+stats['repair_calls'])
                            motor.parking_width=6+2*(stats['repair_calls']%3)
                            result=motor.kerko(max_pune=1200)
                            state.promote(result['kromozomi'],'compound_bridge_gateway_repair',details)
                            stats['graphs']+=result['grafe_bfs']
                            trace.append(dict(actor=actor,helper=helper,reason=result['arsyeja_ndalimit'],
                                correct=state.correct,fitness=state.fitness))
                            del motor
                        if state.fitness<before-1e-12:found=True;break
                    if found:break
                if found:break
            if found:break
        if found:stats['improvements']+=1
        else:break
    report=dict(method='compound_bridge_bfs_gateway',name=state.name,seed=seed,
        seconds=time.perf_counter()-started,budget_seconds=seconds,initial=initial,diverse_goals=diverse_goals,repair_seconds=repair_seconds,
        correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2,
        trace=trace,**stats)
    json_write(ROOT/'logs'/('compound_bridge_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('COMPOUND BRIDGE RESULT',report,flush=True)
    return report


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--name',default='Enterprise')
    parser.add_argument('--seconds',type=float,default=300);parser.add_argument('--seed',type=int,default=1065001)
    parser.add_argument('--diverse-goals',action='store_true');parser.add_argument('--repair-seconds',type=float,default=16)
    args=parser.parse_args();search(State(args.name),args.seconds,args.seed,args.diverse_goals,args.repair_seconds)
