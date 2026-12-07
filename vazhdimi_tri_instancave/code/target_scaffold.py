"""Supply temporary support beside a missing target, rather than at the source."""
import time, random
from collections import OrderedDict
import numpy as np
from runtime import ROOT, State, json_write
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen, gjej_rrugen


def search(state,seconds=300,seed=1135001):
    started=time.perf_counter();deadline=started+seconds;rng=random.Random(seed)
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    stats=dict(graphs=0,support_points=0,actor_routes=0,trials=0,improvements=0)
    while time.perf_counter()<deadline:
        base=state.best.copy();p=state.positions.copy();state.set_prefix(base)
        wrong={i for i in range(len(p)) if state.target_map.get(tuple(p[i]))!=int(state.types[i])}
        movable=set(kubet_e_levizshme(p));helpers=list(wrong&movable)
        occupied=set(map(tuple,p));goals=[g for g in state.target_map if g not in occupied]
        rng.shuffle(goals);cache=OrderedDict();found=False
        for goal in goals:
            if time.perf_counter()>=deadline:break
            kind=state.target_map[goal]
            actors=[i for i in wrong if state.types[i]==kind]
            if not actors:continue
            selected=sorted(helpers,key=lambda i:int(np.abs(p[i]-goal).sum()))
            chosen=selected[:10]+rng.sample(selected[10:],min(4,len(selected[10:])))
            for helper in chosen:
                if time.perf_counter()>=deadline:break
                if helper not in cache:
                    cache[helper]=nderto_pemen(p,helper);stats['graphs']+=1
                    if len(cache)>10:cache.popitem(last=False)
                tree=cache[helper];distance=np.abs(tree[0]-np.asarray(goal)).sum(axis=1)
                nearby=tree[0][(distance>=1)&(distance<=2)]
                alternatives=[]
                for point in nearby:
                    if tuple(point)==tuple(p[helper]):continue
                    route=gjej_rrugen(tree,point,helper)
                    if route:alternatives.append((len(route),tuple(point),route))
                alternatives.sort()
                candidate_points=alternatives[:4]+rng.sample(alternatives[4:],min(3,len(alternatives[4:])))
                for _,point,first in candidate_points:
                    if time.perf_counter()>=deadline:break
                    stats['support_points']+=1
                    moved=p.copy();moved[helper]=point
                    available=set(kubet_e_levizshme(moved))
                    selected_actors=sorted([i for i in actors if i!=helper and i in available],
                        key=lambda i:int(np.abs(moved[i]-goal).sum()))
                    actor_choices=selected_actors[:6]+rng.sample(selected_actors[6:],min(3,len(selected_actors[6:])))
                    for actor in actor_choices:
                        if time.perf_counter()>=deadline:break
                        second=gjej_rrugen(nderto_pemen(moved,actor),goal,actor);stats['graphs']+=1
                        if not second:continue
                        stats['actor_routes']+=1;commands=first+second
                        if (len(base)-1)//2+len(commands)>state.max_commands:continue
                        k=np.concatenate([base[:-1],np.asarray(commands,dtype=np.int64).ravel(),[-1]])
                        f,actual=state.evaluate(k);stats['trials']+=1
                        expected=moved.copy();expected[actor]=goal
                        if not np.array_equal(actual,expected):raise RuntimeError('Target scaffold differs from official replay')
                        if state.promote(k,'target_support_scaffold',dict(seed=seed,helper=helper,actor=actor,
                            support=list(point),goal=list(goal))):
                            stats['improvements']+=1;found=True;break
                    if found:break
                if found:break
            if found:break
        if not found:break
    report=dict(method='target_support_scaffold',name=state.name,seed=seed,
        seconds=time.perf_counter()-started,budget_seconds=seconds,initial=initial,
        correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2,**stats)
    json_write(ROOT/'logs'/('target_scaffold_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('TARGET SCAFFOLD RESULT',report,flush=True)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='JWST');p.add_argument('--seconds',type=float,default=300)
    p.add_argument('--seed',type=int,default=1135001);a=p.parse_args();search(State(a.name),a.seconds,a.seed)
