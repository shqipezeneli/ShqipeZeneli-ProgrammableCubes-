"""Route a wrong-type target occupant into a useful support position."""
import time,random,uuid
from collections import OrderedDict
import numpy as np
from runtime import ROOT,State,json_write
from scaffold import bridge_cells
from branch_search import Branch
from multi_target_scaffold import target_trials
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen,gjej_rrugen
from bfs_search import kerko_bfs
from diverse_gateway import DiverseGateway


def search(state,seconds=600,seed=1425001,priority_blockers=()):
    started=time.perf_counter();deadline=started+seconds;rng=random.Random(seed)
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    stats=dict(graphs=0,source_plans=0,target_supports=0,jobs=0,trials=0,improvements=0)
    history=[];log=ROOT/'logs'/('blocker_bridge_'+state.name+'_'+uuid.uuid4().hex+'.json')
    while time.perf_counter()<deadline:
        base=state.best.copy();p=state.positions.copy();state.set_prefix(base);before=state.fitness
        occupied={tuple(v):i for i,v in enumerate(p)};movable=set(kubet_e_levizshme(p))
        wrong=[i for i in range(len(p)) if state.target_map.get(tuple(p[i]))!=int(state.types[i])]
        jobs=[]
        for goal,kind in state.target_map.items():
            blocker=occupied.get(goal)
            if blocker is None or blocker not in movable or state.types[blocker]==kind:continue
            jobs.extend((actor,blocker,goal) for actor in wrong if actor!=blocker and state.types[actor]==kind)
        rng.shuffle(jobs)
        if priority_blockers:jobs.sort(key=lambda job:job[1] not in priority_blockers)
        cache=OrderedDict();source_cache={};found=False
        for actor,blocker,goal in jobs:
            if time.perf_counter()>=deadline:break
            stats['jobs']+=1
            if blocker not in cache:
                cache[blocker]=nderto_pemen(p,blocker);stats['graphs']+=1
                if len(cache)>12:cache.popitem(last=False)
            tree=cache[blocker]
            if actor not in movable:
                if actor not in source_cache:source_cache[actor]=bridge_cells(p,actor)
                points=list(source_cache[actor]);rng.shuffle(points)
            else:
                distance_goal=np.abs(tree[0]-np.asarray(goal)).sum(axis=1)
                distance_actor=np.abs(tree[0]-p[actor]).sum(axis=1)
                near=tree[0][(distance_goal<=3)|(distance_actor<=3)]
                points=list(map(tuple,near))
                all_points=list(map(tuple,tree[0]))
                points+=rng.sample(all_points,min(12,len(all_points)))
                points=list(dict.fromkeys(points));rng.shuffle(points)
            for point in points:
                if time.perf_counter()>=deadline:break
                if tuple(point)==goal:continue
                first=gjej_rrugen(tree,point,blocker)
                if not first:continue
                moved=p.copy();moved[blocker]=point
                if actor not in kubet_e_levizshme(moved):continue
                stats['source_plans']+=1
                for commands,expected,details in target_trials(state,moved,actor,first,[blocker],(point,),rng,deadline,stats,[goal]):
                    if time.perf_counter()>=deadline:break
                    if (len(base)-1)//2+len(commands)>state.max_commands:continue
                    k=np.concatenate([base[:-1],np.asarray(commands,dtype=np.int64).ravel(),[-1]])
                    if state.fast_prefix is None or not np.array_equal(state.fast_prefix,base):state.set_prefix(base)
                    _,actual=state.evaluate(k)
                    if not np.array_equal(actual,expected):raise RuntimeError('Blocker support plan differs from official simulator')
                    stats['trials']+=1;details=dict(details,seed=seed,blocker=blocker,blocked_goal=list(goal),trial=stats['trials'])
                    if state.promote(k,'wrong_type_blocker_support_transfer',details):found=True;break
                    if state.count(actual)<state.correct-1:continue
                    directory=ROOT/'branches'/state.name/'blocker_candidates';directory.mkdir(parents=True,exist_ok=True)
                    candidate=directory/(uuid.uuid4().hex+'.npy');np.save(candidate,k,allow_pickle=False)
                    branch=Branch(state,candidate,seed+stats['trials']);branch.set_prefix(branch.best)
                    def checkpoint(result,elapsed):branch.promote(result['kromozomi'],'blocker_support_bfs_repair',details)
                    r=kerko_bfs(branch.evaluate,branch.best,branch.types,branch.targets,branch.target_types,
                        branch.max_commands,sekonda=min(3,max(.01,deadline-time.perf_counter())),max_grafe=600,
                        kur_permiresohet=checkpoint)
                    branch.promote(r['kromozomi'],'blocker_support_bfs_repair',details)
                    if time.perf_counter()<deadline and state.fitness>=before-1e-12:
                        motor=DiverseGateway(vlereso=branch.evaluate,kromozomi=branch.best,tipat=branch.types,
                            objektivat=branch.targets,tipat_objektiv=branch.target_types,max_komanda=branch.max_commands,
                            sekonda=min(12,deadline-time.perf_counter()),max_grafe=2400,seed=seed+stats['trials']*10)
                        motor.parking_width=8;r=motor.kerko(max_pune=1200);del motor
                        stats['graphs']+=r['grafe_bfs'];branch.promote(r['kromozomi'],'blocker_support_gateway_repair',details)
                    history.append(dict(trial=stats['trials'],details=details,temporary_correct=branch.correct,
                        temporary_fitness=branch.fitness,global_correct=state.correct,global_fitness=state.fitness))
                    json_write(log,dict(method='wrong_type_blocker_support',name=state.name,seed=seed,status='running',
                        initial=initial,history=history,**stats))
                    if state.fitness<before-1e-12:found=True;break
                if found:break
            if found:break
        if found:stats['improvements']+=1
        else:break
    report=dict(method='wrong_type_blocker_support',name=state.name,seed=seed,status='completed',
        seconds=time.perf_counter()-started,budget_seconds=seconds,initial=initial,history=history,
        correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2,**stats)
    json_write(log,report);print('BLOCKER SUPPORT RESULT',{k:v for k,v in report.items() if k!='history'},flush=True)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='JWST');p.add_argument('--seconds',type=float,default=600)
    p.add_argument('--seed',type=int,default=1425001);a=p.parse_args();search(State(a.name),a.seconds,a.seed)
