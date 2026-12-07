"""Combine support at an articulation source and beside its unreachable target."""
import time,random
from collections import OrderedDict
import numpy as np
from runtime import ROOT,State,json_write
from scaffold import bridge_cells
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen,gjej_rrugen
from bfs_search import kerko_bfs
from diverse_gateway import DiverseGateway


def search(state,seconds=420,seed=1225001,balanced_helpers=False,repair_layers=1):
    started=time.perf_counter();deadline=started+seconds;rng=random.Random(seed)
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    stats=dict(graphs=0,source_supports=0,target_supports=0,actor_routes=0,trials=0,repairs=0,improvements=0)
    def choose_helpers(candidates,board,goal,wrong):
        if not balanced_helpers:
            ordered=sorted(candidates,key=lambda i:(i not in wrong,int(np.abs(board[i]-goal).sum())))
            return ordered[:8]+rng.sample(ordered[8:],min(3,len(ordered[8:])))
        wrong_helpers=sorted([i for i in candidates if i in wrong],key=lambda i:int(np.abs(board[i]-goal).sum()))
        correct_helpers=sorted([i for i in candidates if i not in wrong],key=lambda i:int(np.abs(board[i]-goal).sum()))
        chosen=wrong_helpers[:4]+correct_helpers[:4]
        rest=[i for i in candidates if i not in chosen]
        return chosen+rng.sample(rest,min(3,len(rest)))
    while time.perf_counter()<deadline:
        base=state.best.copy();p=state.positions.copy();state.set_prefix(base);before=state.fitness
        wrong={i for i in range(len(p)) if state.target_map.get(tuple(p[i]))!=int(state.types[i])}
        movable=set(kubet_e_levizshme(p));actors=list(wrong-movable);rng.shuffle(actors)
        source_cache=OrderedDict();found=False
        for actor in actors:
            if time.perf_counter()>=deadline:break
            bridges=bridge_cells(p,actor);rng.shuffle(bridges)
            for bridge in bridges:
                source_helpers=choose_helpers(movable,p,bridge,wrong)
                for first_helper in source_helpers:
                    if time.perf_counter()>=deadline:break
                    if first_helper not in source_cache:
                        source_cache[first_helper]=nderto_pemen(p,first_helper);stats['graphs']+=1
                        if len(source_cache)>10:source_cache.popitem(last=False)
                    first=gjej_rrugen(source_cache[first_helper],bridge,first_helper)
                    if not first:continue
                    p1=p.copy();p1[first_helper]=bridge
                    available=set(kubet_e_levizshme(p1))
                    if actor not in available:continue
                    stats['source_supports']+=1
                    actor_tree=nderto_pemen(p1,actor);stats['graphs']+=1
                    occupied=set(map(tuple,p1))
                    goals=[g for g,t in state.target_map.items() if t==int(state.types[actor]) and g not in occupied
                        and gjej_rrugen(actor_tree,g,actor) is None]
                    rng.shuffle(goals);goals.sort(key=lambda g:int(np.abs(p1[actor]-g).sum()))
                    selected_goals=goals[:5]+rng.sample(goals[5:],min(4,len(goals[5:])))
                    helper_trees=OrderedDict()
                    for goal in selected_goals:
                        if time.perf_counter()>=deadline:break
                        helpers=[i for i in available if i not in (actor,first_helper)]
                        helpers=choose_helpers(helpers,p1,goal,wrong)
                        for second_helper in helpers:
                            if time.perf_counter()>=deadline:break
                            if second_helper not in helper_trees:
                                helper_trees[second_helper]=nderto_pemen(p1,second_helper);stats['graphs']+=1
                                if len(helper_trees)>8:helper_trees.popitem(last=False)
                            tree=helper_trees[second_helper]
                            distance=np.abs(tree[0]-np.asarray(goal)).sum(axis=1)
                            points=tree[0][(distance>=1)&(distance<=2)]
                            options=[]
                            for point in points:
                                if tuple(point)==tuple(p1[second_helper]):continue
                                route=gjej_rrugen(tree,point,second_helper)
                                if route:options.append((len(route),tuple(point),route))
                            options.sort()
                            options=options[:3]+rng.sample(options[3:],min(2,len(options[3:])))
                            for _,point,second in options:
                                if time.perf_counter()>=deadline:break
                                p2=p1.copy();p2[second_helper]=point;stats['target_supports']+=1
                                if actor not in kubet_e_levizshme(p2):continue
                                third=gjej_rrugen(nderto_pemen(p2,actor),goal,actor);stats['graphs']+=1
                                if not third:continue
                                stats['actor_routes']+=1;commands=first+second+third
                                if (len(base)-1)//2+len(commands)>state.max_commands:continue
                                k=np.concatenate([base[:-1],np.asarray(commands,dtype=np.int64).ravel(),[-1]])
                                f,actual=state.evaluate(k);stats['trials']+=1
                                expected=p2.copy();expected[actor]=goal
                                if not np.array_equal(actual,expected):raise RuntimeError('Dual scaffold differs from official simulator')
                                details=dict(seed=seed,actor=actor,source_helper=first_helper,target_helper=second_helper,
                                    source_bridge=list(bridge),target_support=list(point),goal=list(goal),
                                    balanced_helpers=balanced_helpers,repair_layers=repair_layers)
                                if state.promote(k,'dual_source_target_scaffold',details):found=True;break
                                if state.count(actual)<state.correct-1:continue
                                stats['repairs']+=1
                                def checkpoint(result,elapsed):state.promote(result['kromozomi'],'dual_scaffold_bfs_repair',details)
                                result=kerko_bfs(state.evaluate,k,state.types,state.targets,state.target_types,state.max_commands,
                                    sekonda=min(3,max(.01,deadline-time.perf_counter())),max_grafe=250,kur_permiresohet=checkpoint)
                                stats['graphs']+=result['grafe_bfs']
                                state.promote(result['kromozomi'],'dual_scaffold_bfs_repair',details)
                                if time.perf_counter()<deadline and state.fitness>=before-1e-12:
                                    repaired=result['kromozomi']
                                    for layer in range(repair_layers):
                                        if time.perf_counter()>=deadline:break
                                        old_local,_=state.evaluate(repaired)
                                        motor=DiverseGateway(vlereso=state.evaluate,kromozomi=repaired,tipat=state.types,
                                            objektivat=state.targets,tipat_objektiv=state.target_types,max_komanda=state.max_commands,
                                            sekonda=min(12,deadline-time.perf_counter()),max_grafe=2000,seed=seed+stats['repairs']+layer*10000)
                                        motor.parking_width=8;result=motor.kerko(max_pune=1000)
                                        stats['graphs']+=result['grafe_bfs'];del motor
                                        repaired=result['kromozomi']
                                        state.promote(repaired,'dual_scaffold_gateway_repair',dict(details,layer=layer))
                                        new_local,_=state.evaluate(repaired)
                                        if state.fitness<before-1e-12 or new_local>=old_local-1e-12:break
                                if state.fitness<before-1e-12:found=True;break
                            if found:break
                        if found:break
                    if found:break
                if found:break
            if found:break
        if found:stats['improvements']+=1
        else:break
    report=dict(method='dual_source_target_scaffold',name=state.name,seed=seed,
        seconds=time.perf_counter()-started,budget_seconds=seconds,initial=initial,
        balanced_helpers=balanced_helpers,repair_layers=repair_layers,
        correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2,**stats)
    json_write(ROOT/'logs'/('dual_scaffold_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('DUAL SCAFFOLD RESULT',report,flush=True)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='JWST');p.add_argument('--seconds',type=float,default=420)
    p.add_argument('--seed',type=int,default=1225001);p.add_argument('--balanced-helpers',action='store_true')
    p.add_argument('--repair-layers',type=int,default=1)
    a=p.parse_args();search(State(a.name),a.seconds,a.seed,a.balanced_helpers,a.repair_layers)
