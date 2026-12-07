"""Beam search over several target supports after a movable or scaffolded source."""
import time,random,uuid,hashlib,itertools
import numpy as np
from runtime import ROOT,State,json_write
from multi_target_scaffold import source_plans
from branch_search import Branch
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen,gjej_rrugen
from diverse_gateway import DiverseGateway
from run_series import bfs_closure


def target_plans(state,board,actor,prefix,source_helpers,rng,deadline,stats,max_depth,beam_width):
    occupied=set(map(tuple,board));goals=[g for g,t in state.target_map.items()
        if t==int(state.types[actor]) and g not in occupied]
    rng.shuffle(goals);goals.sort(key=lambda g:int(np.abs(board[actor]-g).sum()))
    goals=goals[:4]+rng.sample(goals[4:],min(3,len(goals[4:])))
    for goal in goals:
        if time.perf_counter()>=deadline:return
        beam=[(board,prefix,[],0)];seen=set()
        for depth in range(1,max_depth+1):
            children=[]
            for current,commands,used,delta in beam:
                available=[h for h in kubet_e_levizshme(current) if h!=actor and h not in source_helpers and h not in used]
                bad=[h for h in available if state.target_map.get(tuple(current[h]))!=int(state.types[h])]
                good=[h for h in available if h not in bad]
                bad.sort(key=lambda h:int(np.abs(current[h]-goal).sum()));good.sort(key=lambda h:int(np.abs(current[h]-goal).sum()))
                helpers=bad[:3]+good[:3];rest=[h for h in available if h not in helpers]
                helpers+=rng.sample(rest,min(2,len(rest)))
                for helper in helpers:
                    if time.perf_counter()>=deadline:return
                    tree=nderto_pemen(current,helper);stats['graphs']+=1
                    distances=np.abs(tree[0]-np.asarray(goal)).sum(axis=1);options=[]
                    for point in tree[0][(distances>=1)&(distances<=3)]:
                        if tuple(point)==tuple(current[helper]):continue
                        route=gjej_rrugen(tree,point,helper)
                        if route:options.append((len(route),tuple(point),route))
                    options.sort();options=options[:4]+rng.sample(options[4:],min(2,len(options[4:])))
                    for _,point,route in options:
                        if time.perf_counter()>=deadline:return
                        moved=current.copy();moved[helper]=point
                        key=hashlib.blake2b(moved.tobytes(),digest_size=20).digest()
                        if key in seen:continue
                        seen.add(key);stats['target_states']+=1
                        new_delta=delta+int(state.target_map.get(point)==int(state.types[helper]))-int(state.target_map.get(tuple(current[helper]))==int(state.types[helper]))
                        remaining_distance=10000
                        if actor in kubet_e_levizshme(moved):
                            actor_tree=nderto_pemen(moved,actor);stats['graphs']+=1
                            final_route=gjej_rrugen(actor_tree,goal,actor)
                            if final_route:
                                final=moved.copy();final[actor]=goal
                                yield commands+route+final_route,final,dict(actor=actor,source_helpers=source_helpers,
                                    target_helpers=used+[helper],target_depth=depth,goal=list(goal))
                            remaining_distance=int(np.abs(actor_tree[0]-np.asarray(goal)).sum(axis=1).min())
                        children.append((remaining_distance,-new_delta,len(commands)+len(route),moved,commands+route,used+[helper],new_delta))
            rng.shuffle(children);children.sort(key=lambda item:item[:3])
            beam=[(p,commands,helpers,delta) for _,_,_,p,commands,helpers,delta in children[:beam_width]]
            if not beam:break


def search(state,seconds=1200,seed=1575001,max_target=2,beam_width=4):
    started=time.perf_counter();deadline=started+seconds;rng=random.Random(seed)
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    stats=dict(graphs=0,source_plans=0,target_states=0,trials=0,repairs=0,improvements=0)
    log=ROOT/'logs'/('target_corridor_'+state.name+'_'+uuid.uuid4().hex+'.json');history=[]
    report=dict(method='multi_target_support_corridor',name=state.name,seed=seed,status='running',initial=initial,
        max_target_helpers=max_target,beam_width=beam_width,history=history)
    json_write(log,dict(report,**stats))
    try:
        while time.perf_counter()<deadline:
            if (ROOT/'continuation'/'STOP_ALL').exists() or (ROOT/'continuation'/('STOP_'+state.name)).exists():break
            base=state.best.copy();board=state.positions.copy();before=state.fitness;state.set_prefix(base)
            movable=set(kubet_e_levizshme(board));actors=[i for i in range(len(board))
                if state.target_map.get(tuple(board[i]))!=int(state.types[i])]
            rng.shuffle(actors);found=False
            for actor in actors:
                if time.perf_counter()>=deadline:break
                if actor in movable:sources=[(board,[],[],[])]
                else:sources=itertools.islice(source_plans(state,board,actor,rng,deadline,stats,3,1),2)
                for source,commands,helpers,path in sources:
                    for candidate_commands,expected,details in target_plans(state,source,actor,commands,helpers,
                            rng,deadline,stats,max_target,beam_width):
                        if time.perf_counter()>=deadline:break
                        if (len(base)-1)//2+len(candidate_commands)>state.max_commands:continue
                        k=np.concatenate([base[:-1],np.asarray(candidate_commands,dtype=np.int64).ravel(),[-1]])
                        state.set_prefix(base);_,positions=state.evaluate(k)
                        if not np.array_equal(positions,expected):raise RuntimeError('Target corridor plan differs from official ESA simulator')
                        stats['trials']+=1;details=dict(details,seed=seed,trial=stats['trials'])
                        if state.promote(k,'target_corridor_direct',details):found=True;break
                        if state.count(positions)<state.correct-6:continue
                        folder=ROOT/'branches'/state.name/'target_corridor_candidates';folder.mkdir(exist_ok=True,parents=True)
                        candidate=folder/(uuid.uuid4().hex+'.npy');np.save(candidate,k,allow_pickle=False)
                        branch=Branch(state,candidate,seed+stats['trials']);stats['repairs']+=1
                        bfs_closure(branch,min(5,max(.01,deadline-time.perf_counter())),seed+stats['trials'])
                        misses=0
                        for layer in range(len(helpers)+len(details['target_helpers'])+2):
                            if time.perf_counter()>=deadline or state.fitness<before-1e-12:break
                            old=branch.fitness;branch.set_prefix(branch.best)
                            motor=DiverseGateway(vlereso=branch.evaluate,kromozomi=branch.best,tipat=branch.types,
                                objektivat=branch.targets,tipat_objektiv=branch.target_types,max_komanda=branch.max_commands,
                                sekonda=min(12,deadline-time.perf_counter()),max_grafe=2400,seed=seed+stats['trials']*100+layer)
                            motor.parking_width=8+2*(layer%2);result=motor.kerko(max_pune=1800);del motor
                            branch.promote(result['kromozomi'],'target_corridor_gateway_repair',dict(details,layer=layer))
                            misses=misses+1 if branch.fitness>=old-1e-12 else 0
                            if misses>=2:break
                        history.append(dict(details=details,branch_correct=branch.correct,branch_fitness=branch.fitness,
                            global_correct=state.correct,global_fitness=state.fitness))
                        json_write(log,dict(report,**stats))
                        if state.fitness<before-1e-12:found=True;break
                    if found or time.perf_counter()>=deadline:break
                if found:break
            if found:stats['improvements']+=1
            else:break
        report['status']='completed'
    except BaseException as error:
        report.update(status='interrupted' if isinstance(error,KeyboardInterrupt) else 'failed',error=repr(error));raise
    finally:
        report.update(seconds=time.perf_counter()-started,budget_seconds=seconds,
            correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2,**stats)
        json_write(log,report)
    print('TARGET CORRIDOR RESULT',{k:v for k,v in report.items() if k!='history'},flush=True)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='JWST');p.add_argument('--seconds',type=float,default=1200)
    p.add_argument('--seed',type=int,default=1575001);p.add_argument('--target-helpers',type=int,default=2)
    p.add_argument('--beam',type=int,default=4);a=p.parse_args();search(State(a.name),a.seconds,a.seed,a.target_helpers,a.beam)
