"""Open a trapped wrong-type target occupant with a bounded helper beam."""
import time,random,uuid,hashlib
from itertools import product
import numpy as np
from runtime import ROOT,State,json_write
from scaffold import bridge_cells
from branch_search import Branch
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen,gjej_rrugen
from bfs_search import kerko_bfs
from diverse_gateway import DiverseGateway
import blocker_bridge


def search(state,seconds=900,seed=1445001,max_depth=3,beam_width=4):
    started=time.perf_counter();deadline=started+seconds;rng=random.Random(seed)
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    stats=dict(graphs=0,peel_states=0,opened_states=0,branch_trials=0,improvements=0);opened_ids=set()
    history=[];log=ROOT/'logs'/('targeted_peeling_'+state.name+'_'+uuid.uuid4().hex+'.json')
    offsets=[d for d in product(range(-2,3),repeat=3) if d!=(0,0,0)]
    while time.perf_counter()<deadline:
        base=state.best.copy();p=state.positions.copy();before=state.fitness;state.set_prefix(base)
        occupied={tuple(v):i for i,v in enumerate(p)}
        blockers=[(occupied[g],g,t) for g,t in state.target_map.items() if g in occupied and state.types[occupied[g]]!=t]
        rng.shuffle(blockers);found=False
        for blocker,goal,kind in blockers:
            if time.perf_counter()>=deadline:break
            critical=set()
            for actor in range(len(p)):
                if state.types[actor]==kind and state.target_map.get(tuple(p[actor]))!=kind:
                    critical.update(bridge_cells(p,actor))
            beam=[(p,[],[])];tested=set()
            for depth in range(1,max_depth+1):
                if time.perf_counter()>=deadline:break
                children=[]
                for board,commands,used in beam:
                    available=[i for i in kubet_e_levizshme(board) if i!=blocker and i not in used
                        and int(np.abs(board[i]-goal).sum())<=4]
                    rng.shuffle(available);available.sort(key=lambda i:int(np.abs(board[i]-goal).sum()))
                    for helper in available[:8]:
                        if time.perf_counter()>=deadline:break
                        tree=nderto_pemen(board,helper);stats['graphs']+=1
                        options=[]
                        for point in critical:
                            route=gjej_rrugen(tree,point,helper)
                            if route:options.append((len(route),tuple(point),route,True))
                        options.sort();options=options[:3]
                        points=tree[0];pool=list(points[:80])+rng.sample(list(points),min(80,len(points)))
                        parking=[]
                        for point in pool:
                            if int(np.abs(point-np.asarray(goal)).sum())<3:continue
                            if tuple(point)==tuple(board[helper]):continue
                            route=gjej_rrugen(tree,point,helper)
                            if route:parking.append((len(route),tuple(point),route,False))
                        parking.sort();options+=parking[:2]
                        for _,point,route,is_critical in options:
                            moved=board.copy();moved[helper]=point
                            key=hashlib.blake2b(moved.tobytes(),digest_size=20).digest()
                            if key in tested:continue
                            tested.add(key);stats['peel_states']+=1
                            filled=set(map(tuple,moved));pattern=tuple(tuple(np.asarray(goal)+d) in filled for d in offsets)
                            score=sum((4 if sum(abs(x) for x in d)==1 else 1) for d,full in zip(offsets,pattern) if not full)
                            children.append((score,len(commands)+len(route),is_critical,pattern,moved,commands+route,used+[helper]))
                rng.shuffle(children);children.sort(key=lambda c:(-c[0],-int(c[2]),c[1]))
                chosen=[];patterns=set()
                for child in children:
                    signature=(child[3],child[2],tuple(child[4][child[6][-1]]) if child[2] else None)
                    if signature in patterns:continue
                    patterns.add(signature);chosen.append(child)
                    if len(chosen)>=beam_width:break
                beam=[]
                for _,_,_,_,board,commands,used in chosen:
                    if time.perf_counter()>=deadline:break
                    beam.append((board,commands,used))
                    if blocker not in kubet_e_levizshme(board):continue
                    reach=nderto_pemen(board,blocker);stats['graphs']+=1
                    if len(reach[0])<=1:continue
                    stats['opened_states']+=1;opened_ids.add(blocker)
                    k=np.concatenate([base[:-1],np.asarray(commands,dtype=np.int64).ravel(),[-1]])
                    if (len(k)-1)//2>state.max_commands:continue
                    state.set_prefix(base);_,actual=state.evaluate(k)
                    if not np.array_equal(actual,board):raise RuntimeError('Peeling plan differs from official simulator')
                    details=dict(seed=seed,blocker=blocker,goal=list(goal),helpers=used,depth=depth)
                    if state.promote(k,'targeted_peeling_direct',details):found=True;break
                    directory=ROOT/'branches'/state.name/'peeling_candidates';directory.mkdir(parents=True,exist_ok=True)
                    candidate=directory/(uuid.uuid4().hex+'.npy');np.save(candidate,k,allow_pickle=False)
                    branch=Branch(state,candidate,seed+stats['branch_trials']);stats['branch_trials']+=1
                    blocker_bridge.search(branch,min(15,max(.01,deadline-time.perf_counter())),seed+stats['branch_trials'],[blocker])
                    if (tuple(branch.positions[blocker])!=tuple(goal) or branch.correct>state.count(board)) and state.fitness>=before-1e-12:
                        branch.set_prefix(branch.best)
                        def checkpoint(result,elapsed):branch.promote(result['kromozomi'],'targeted_peeling_bfs_repair',details)
                        r=kerko_bfs(branch.evaluate,branch.best,branch.types,branch.targets,branch.target_types,branch.max_commands,
                            sekonda=min(4,max(.01,deadline-time.perf_counter())),max_grafe=1500,kur_permiresohet=checkpoint)
                        branch.promote(r['kromozomi'],'targeted_peeling_bfs_repair',details)
                        for layer in range(depth+1):
                            if time.perf_counter()>=deadline or state.fitness<before-1e-12:break
                            local_before=branch.fitness;branch.set_prefix(branch.best)
                            motor=DiverseGateway(vlereso=branch.evaluate,kromozomi=branch.best,tipat=branch.types,
                                objektivat=branch.targets,tipat_objektiv=branch.target_types,max_komanda=branch.max_commands,
                                sekonda=min(8,deadline-time.perf_counter()),max_grafe=2000,seed=seed+stats['branch_trials']*100+layer)
                            motor.parking_width=8;r=motor.kerko(max_pune=1200);del motor
                            branch.promote(r['kromozomi'],'targeted_peeling_gateway_repair',dict(details,layer=layer))
                            if branch.fitness>=local_before-1e-12:break
                    history.append(dict(details,temporary_correct=branch.correct,temporary_fitness=branch.fitness,
                        global_correct=state.correct,global_fitness=state.fitness))
                    json_write(log,dict(method='targeted_blocker_peeling',name=state.name,seed=seed,status='running',
                        initial=initial,history=history,**stats))
                    if state.fitness<before-1e-12:found=True;break
                if found:break
            if found:break
        if found:stats['improvements']+=1
        else:break
    report=dict(method='targeted_blocker_peeling',name=state.name,seed=seed,status='completed',
        seconds=time.perf_counter()-started,budget_seconds=seconds,max_depth=max_depth,beam_width=beam_width,
        initial=initial,history=history,opened_blockers=len(opened_ids),opened_blocker_ids=sorted(opened_ids),
        correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2,**stats)
    json_write(log,report);print('TARGETED PEELING RESULT',{k:v for k,v in report.items() if k!='history'},flush=True)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='JWST');p.add_argument('--seconds',type=float,default=900)
    p.add_argument('--seed',type=int,default=1445001);p.add_argument('--depth',type=int,default=3);p.add_argument('--beam',type=int,default=4)
    a=p.parse_args();search(State(a.name),a.seconds,a.seed,a.depth,a.beam)
