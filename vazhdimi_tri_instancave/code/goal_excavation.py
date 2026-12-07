"""Open access to a vacant target by temporarily moving nearby cubes away."""
import time,random,uuid,hashlib
from itertools import product
import numpy as np
from runtime import ROOT,State,json_write
from branch_search import Branch
from scaffold import bridge_cells
from multi_bridge import paths_around
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen,gjej_rrugen
from run_series import bfs_closure
from diverse_gateway import DiverseGateway


def search(state,seconds=1800,seed=1595001,max_depth=4,beam_width=6,ingress_guided=False):
    started=time.perf_counter();deadline=started+seconds;rng=random.Random(seed)
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    stats=dict(graphs=0,excavated_states=0,actor_routes=0,trials=0,improvements=0)
    history=[];log=ROOT/'logs'/('excavation_'+state.name+'_'+uuid.uuid4().hex+'.json')
    report=dict(method='vacant_goal_excavation',name=state.name,seed=seed,status='running',initial=initial,
        max_depth=max_depth,beam_width=beam_width,ingress_guided=ingress_guided,history=history)
    json_write(log,dict(report,**stats));offsets=[d for d in product(range(-2,3),repeat=3) if d!=(0,0,0)]
    def stopping():return (ROOT/'continuation'/'STOP_ALL').exists() or (ROOT/'continuation'/('STOP_'+state.name)).exists()
    try:
        while time.perf_counter()<deadline and not stopping():
            base=state.best.copy();board=state.positions.copy();before=state.fitness;state.set_prefix(base)
            occupied=set(map(tuple,board));goals=[(g,t) for g,t in state.target_map.items() if g not in occupied]
            rng.shuffle(goals);found=False
            for goal,kind in goals:
                if time.perf_counter()>=deadline or stopping():break
                candidates=[a for a in range(len(board)) if int(state.types[a])==kind
                    and state.target_map.get(tuple(board[a]))!=kind]
                rng.shuffle(candidates);candidates.sort(key=lambda a:int(np.abs(board[a]-goal).sum()))
                candidates=candidates[:5]+rng.sample(candidates[5:],min(3,len(candidates[5:])))
                critical=set()
                for actor in candidates:
                    critical.update(bridge_cells(board,actor))
                    for path in paths_around(board,actor,3)[:8]:critical.update(path)
                beam=[(board,[],[])];seen=set()
                for depth in range(1,max_depth+1):
                    children=[]
                    for current,commands,used in beam:
                        available=[h for h in kubet_e_levizshme(current) if h not in used
                            and int(np.abs(current[h]-goal).sum())<=5]
                        rng.shuffle(available);available.sort(key=lambda h:int(np.abs(current[h]-goal).sum()))
                        for helper in available[:10]:
                            if time.perf_counter()>=deadline or stopping():break
                            tree=nderto_pemen(current,helper);stats['graphs']+=1;options=[]
                            for point in critical:
                                if int(np.abs(np.asarray(point)-goal).sum())<=2:continue
                                route=gjej_rrugen(tree,point,helper)
                                if route:options.append((len(route),tuple(point),route,True))
                            options.sort();options=options[:3]
                            points=tree[0];sample=list(points[:96])+rng.sample(list(points),min(96,len(points)));parking=[]
                            for point in sample:
                                if int(np.abs(point-np.asarray(goal)).sum())<4 or tuple(point)==tuple(current[helper]):continue
                                route=gjej_rrugen(tree,point,helper)
                                if route:parking.append((len(route),tuple(point),route,False))
                            parking.sort();options+=parking[:3]
                            for _,point,route,is_bridge in options:
                                moved=current.copy();moved[helper]=point
                                key=hashlib.blake2b(moved.tobytes(),digest_size=20).digest()
                                if key in seen:continue
                                seen.add(key);stats['excavated_states']+=1
                                filled=set(map(tuple,moved));pattern=tuple(tuple(np.asarray(goal)+d) in filled for d in offsets)
                                clearance=sum((4 if sum(abs(x) for x in d)==1 else 1) for d,full in zip(offsets,pattern) if not full)
                                incoming=0
                                if ingress_guided:
                                    from ingress_score import score
                                    incoming=score(moved,goal,candidates)
                                children.append((clearance,is_bridge,len(commands)+len(route),pattern,moved,commands+route,used+[helper],incoming))
                    rng.shuffle(children);children.sort(key=lambda c:(-c[7],-c[0],-int(c[1]),c[2]))
                    chosen=[];patterns=set()
                    for child in children:
                        signature=(child[3],child[1],tuple(child[4][child[6][-1]]) if child[1] else None)
                        if signature in patterns:continue
                        patterns.add(signature);chosen.append(child)
                        if len(chosen)>=beam_width:break
                    beam=[]
                    for _,_,_,_,moved,commands,used,_ in chosen:
                        if time.perf_counter()>=deadline or stopping():break
                        beam.append((moved,commands,used));movable=set(kubet_e_levizshme(moved))
                        for actor in candidates:
                            if actor not in movable:continue
                            tree=nderto_pemen(moved,actor);stats['graphs']+=1
                            route=gjej_rrugen(tree,goal,actor)
                            if not route:continue
                            stats['actor_routes']+=1;sequence=commands+route
                            if (len(base)-1)//2+len(sequence)>state.max_commands:continue
                            k=np.concatenate([base[:-1],np.asarray(sequence,dtype=np.int64).ravel(),[-1]])
                            expected=moved.copy();expected[actor]=goal;state.set_prefix(base)
                            _,actual=state.evaluate(k)
                            if not np.array_equal(actual,expected):raise RuntimeError('Excavation plan differs from official ESA replay')
                            stats['trials']+=1;details=dict(seed=seed,actor=actor,goal=list(goal),helpers=used,depth=depth,trial=stats['trials'],ingress_guided=ingress_guided)
                            if state.promote(k,'goal_excavation_direct',details):found=True;break
                            if state.count(actual)<state.correct-6:continue
                            folder=ROOT/'branches'/state.name/'excavation_candidates';folder.mkdir(parents=True,exist_ok=True)
                            candidate=folder/(uuid.uuid4().hex+'.npy');np.save(candidate,k,allow_pickle=False)
                            branch=Branch(state,candidate,seed+stats['trials'])
                            bfs_closure(branch,min(5,max(.01,deadline-time.perf_counter())),seed+stats['trials'])
                            misses=0
                            for layer in range(depth+3):
                                if time.perf_counter()>=deadline or stopping() or state.fitness<before-1e-12:break
                                old=branch.fitness;branch.set_prefix(branch.best)
                                motor=DiverseGateway(vlereso=branch.evaluate,kromozomi=branch.best,tipat=branch.types,
                                    objektivat=branch.targets,tipat_objektiv=branch.target_types,max_komanda=branch.max_commands,
                                    sekonda=min(12,deadline-time.perf_counter()),max_grafe=2800,seed=seed+stats['trials']*100+layer)
                                motor.parking_width=8+2*(layer%2);r=motor.kerko(max_pune=1800);del motor
                                branch.promote(r['kromozomi'],'goal_excavation_gateway_repair',dict(details,layer=layer))
                                misses=misses+1 if branch.fitness>=old-1e-12 else 0
                                if misses>=2:break
                            history.append(dict(details=details,temporary_correct=branch.correct,temporary_fitness=branch.fitness,
                                global_correct=state.correct,global_fitness=state.fitness))
                            json_write(log,dict(report,**stats))
                            if state.fitness<before-1e-12:found=True;break
                        if found:break
                    if found or not beam:break
                if found:break
            if found:stats['improvements']+=1
            else:break
        report['status']='stopped_by_request' if stopping() else 'completed'
    except BaseException as error:
        report.update(status='interrupted' if isinstance(error,KeyboardInterrupt) else 'failed',error=repr(error));raise
    finally:
        report.update(seconds=time.perf_counter()-started,budget_seconds=seconds,correct=state.correct,
            fitness=state.fitness,commands=(len(state.best)-1)//2,**stats);json_write(log,report)
    print('GOAL EXCAVATION RESULT',{k:v for k,v in report.items() if k!='history'},flush=True);return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='JWST');p.add_argument('--seconds',type=float,default=1800)
    p.add_argument('--seed',type=int,default=1595001);p.add_argument('--depth',type=int,default=4);p.add_argument('--beam',type=int,default=6)
    p.add_argument('--ingress-guided',action='store_true')
    a=p.parse_args();search(State(a.name),a.seconds,a.seed,a.depth,a.beam,a.ingress_guided)
