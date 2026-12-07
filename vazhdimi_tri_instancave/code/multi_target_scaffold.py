"""Try several source supports, target support, and repairs in a separate branch."""
import time,random,uuid,hashlib
from collections import OrderedDict
import numpy as np
from runtime import ROOT,State,json_write
from multi_bridge import paths_around
from branch_search import Branch
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen,gjej_rrugen
from diverse_gateway import DiverseGateway
from run_series import bfs_closure


def source_plans(state,board,actor,rng,deadline,stats,max_width,min_width=2):
    wrong={i for i in range(len(board)) if state.target_map.get(tuple(board[i]))!=int(state.types[i])}
    paths=[p for p in paths_around(board,actor,max_width) if len(p)>=min_width]
    rng.shuffle(paths);paths.sort(key=len);cache=OrderedDict()
    def place(p,commands,used,path,index):
        if time.perf_counter()>=deadline:return
        if index==len(path):
            if actor in kubet_e_levizshme(p):
                stats['source_plans']+=1;yield p,commands,used,path
            return
        point=path[index]
        available=[i for i in kubet_e_levizshme(p) if i!=actor and i not in used]
        bad=sorted([i for i in available if i in wrong],key=lambda i:int(np.abs(p[i]-point).sum()))
        good=sorted([i for i in available if i not in wrong],key=lambda i:int(np.abs(p[i]-point).sum()))
        chosen=bad[:2]+good[:2];rest=[i for i in available if i not in chosen]
        chosen+=rng.sample(rest,min(1,len(rest)))
        for helper in chosen:
            if time.perf_counter()>=deadline:return
            key=(hashlib.blake2b(p.tobytes(),digest_size=16).digest(),helper)
            if key not in cache:
                cache[key]=nderto_pemen(p,helper);stats['graphs']+=1
                if len(cache)>12:cache.popitem(last=False)
            route=gjej_rrugen(cache[key],point,helper)
            if not route:continue
            moved=p.copy();moved[helper]=point
            yield from place(moved,commands+route,used+[helper],path,index+1)
    for path in paths[:8]:
        for order in (path,path[::-1]):yield from place(board,[],[],order,0)


def target_trials(state,p,actor,source_commands,source_helpers,path,rng,deadline,stats,priority_goals=()):
    occupied=set(map(tuple,p))
    goals=[g for g,t in state.target_map.items() if t==int(state.types[actor]) and g not in occupied]
    rng.shuffle(goals);goals.sort(key=lambda g:int(np.abs(p[actor]-g).sum()))
    goals=goals[:4]+rng.sample(goals[4:],min(4,len(goals[4:])))
    preferred=[tuple(g) for g in priority_goals if tuple(g) not in occupied and state.target_map.get(tuple(g))==int(state.types[actor])]
    goals=list(dict.fromkeys(preferred+goals))
    actor_tree=nderto_pemen(p,actor);stats['graphs']+=1
    for goal in goals:
        if time.perf_counter()>=deadline:return
        direct=gjej_rrugen(actor_tree,goal,actor)
        if direct:
            final=p.copy();final[actor]=goal
            yield source_commands+direct,final,dict(actor=actor,source_helpers=source_helpers,
                source_path=[list(x) for x in path],target_helper=None,goal=list(goal))
    available=[i for i in kubet_e_levizshme(p) if i!=actor and i not in source_helpers]
    wrong={i for i in available if state.target_map.get(tuple(p[i]))!=int(state.types[i])}
    cache=OrderedDict()
    for goal in goals:
        if time.perf_counter()>=deadline:return
        bad=sorted(wrong,key=lambda i:int(np.abs(p[i]-goal).sum()))
        good=sorted([i for i in available if i not in wrong],key=lambda i:int(np.abs(p[i]-goal).sum()))
        helpers=bad[:4]+good[:3];rest=[i for i in available if i not in helpers]
        helpers+=rng.sample(rest,min(1,len(rest)))
        for helper in helpers:
            if time.perf_counter()>=deadline:return
            if helper not in cache:
                cache[helper]=nderto_pemen(p,helper);stats['graphs']+=1
                if len(cache)>8:cache.popitem(last=False)
            tree=cache[helper];distance=np.abs(tree[0]-np.asarray(goal)).sum(axis=1)
            options=[]
            for point in tree[0][(distance>=1)&(distance<=2)]:
                if tuple(point)==tuple(p[helper]):continue
                route=gjej_rrugen(tree,point,helper)
                if route:options.append((len(route),tuple(point),route))
            options.sort();options=options[:3]+rng.sample(options[3:],min(1,len(options[3:])))
            for _,point,route in options:
                if time.perf_counter()>=deadline:return
                moved=p.copy();moved[helper]=point;stats['target_supports']+=1
                if actor not in kubet_e_levizshme(moved):continue
                final_route=gjej_rrugen(nderto_pemen(moved,actor),goal,actor);stats['graphs']+=1
                if not final_route:continue
                final=moved.copy();final[actor]=goal
                yield source_commands+route+final_route,final,dict(actor=actor,source_helpers=source_helpers,
                    source_path=[list(x) for x in path],target_helper=helper,target_support=list(point),goal=list(goal))


def search(state,seconds=600,seed=1375001,max_width=3,min_width=2):
    started=time.perf_counter();deadline=started+seconds;rng=random.Random(seed)
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    stats=dict(graphs=0,source_plans=0,target_supports=0,trials=0,global_improvements=0)
    history=[];log=ROOT/'logs'/('multi_target_'+state.name+'_'+uuid.uuid4().hex+'.json')
    while time.perf_counter()<deadline:
        before=state.fitness;base=state.best.copy();board=state.positions.copy();state.set_prefix(base)
        movable=set(kubet_e_levizshme(board))
        actors=[i for i in range(len(board)) if i not in movable and state.target_map.get(tuple(board[i]))!=int(state.types[i])]
        rng.shuffle(actors);found=False
        for actor in actors:
            if time.perf_counter()>=deadline:break
            for source,commands,helpers,path in source_plans(state,board,actor,rng,deadline,stats,max_width,min_width):
                for candidate_commands,expected,details in target_trials(state,source,actor,commands,helpers,path,rng,deadline,stats):
                    if time.perf_counter()>=deadline:break
                    if (len(base)-1)//2+len(candidate_commands)>state.max_commands:continue
                    k=np.concatenate([base[:-1],np.asarray(candidate_commands,dtype=np.int64).ravel(),[-1]])
                    if state.fast_prefix is None or not np.array_equal(state.fast_prefix,base):state.set_prefix(base)
                    _,actual=state.evaluate(k)
                    if not np.array_equal(actual,expected):raise RuntimeError('Multi-source target plan differs from official simulator')
                    stats['trials']+=1;details=dict(details,seed=seed,trial=stats['trials'])
                    if state.promote(k,'multi_source_target_direct',details):found=True;break
                    if state.count(actual)<state.correct-4:continue
                    directory=ROOT/'branches'/state.name/'source_target_candidates';directory.mkdir(parents=True,exist_ok=True)
                    candidate=directory/(uuid.uuid4().hex+'.npy');np.save(candidate,k,allow_pickle=False)
                    branch=Branch(state,candidate,seed+stats['trials'])
                    json_write(candidate.with_suffix('.json'),dict(details,correct=branch.correct,fitness=branch.fitness,
                        global_fitness=state.fitness,scope='verified_temporary_branch_not_global_best'))
                    bfs_closure(branch,min(4,max(.01,deadline-time.perf_counter())),seed+stats['trials'])
                    for layer in range(len(helpers)+1):
                        if time.perf_counter()>=deadline or state.fitness<before-1e-12:break
                        local_before=branch.fitness;branch.set_prefix(branch.best)
                        motor=DiverseGateway(vlereso=branch.evaluate,kromozomi=branch.best,tipat=branch.types,
                            objektivat=branch.targets,tipat_objektiv=branch.target_types,max_komanda=branch.max_commands,
                            sekonda=min(12,deadline-time.perf_counter()),max_grafe=2400,
                            seed=seed+stats['trials']*100+layer)
                        motor.parking_width=8;result=motor.kerko(max_pune=1400)
                        stats['graphs']+=result['grafe_bfs'];del motor
                        branch.promote(result['kromozomi'],'multi_source_target_gateway_repair',dict(details,layer=layer))
                        if branch.fitness>=local_before-1e-12:break
                    history.append(dict(trial=stats['trials'],details=details,temporary_correct=branch.correct,
                        temporary_fitness=branch.fitness,global_correct=state.correct,global_fitness=state.fitness))
                    json_write(log,dict(method='multi_source_target_scaffold',name=state.name,seed=seed,
                        status='running',initial=initial,history=history,**stats))
                    if state.fitness<before-1e-12:found=True;break
                if found or time.perf_counter()>=deadline:break
            if found:break
        if found:stats['global_improvements']+=1
        else:break
    report=dict(method='multi_source_target_scaffold',name=state.name,seed=seed,max_width=max_width,min_width=min_width,
        status='completed',seconds=time.perf_counter()-started,budget_seconds=seconds,initial=initial,
        correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2,history=history,**stats)
    json_write(log,report);print('MULTI TARGET RESULT',report,flush=True)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='JWST');p.add_argument('--seconds',type=float,default=600)
    p.add_argument('--seed',type=int,default=1375001);p.add_argument('--width',type=int,default=3)
    p.add_argument('--min-width',type=int,default=2)
    a=p.parse_args();search(State(a.name),a.seconds,a.seed,a.width,a.min_width)
