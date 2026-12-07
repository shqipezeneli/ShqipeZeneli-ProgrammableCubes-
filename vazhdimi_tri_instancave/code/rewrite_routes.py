"""Try shorter BFS routes across interleaved commands; verify the entire sequence."""
import time, random
from collections import OrderedDict
import numpy as np
from runtime import ROOT, State, official, json_write
from bfs_routes import nderto_pemen, gjej_rrugen

def search(state,seconds=180,seed=777,max_span=250):
    start=time.perf_counter();deadline=start+seconds;rng=random.Random(seed)
    trials=graphs=improvements=0
    while time.perf_counter()<deadline:
        commands=state.best[:-1].reshape(-1,2)
        cubes=official.ProgrammableCubes(state.initial)
        positions=[cubes.cube_position.copy()]
        actors={}
        for i,(a,m) in enumerate(commands):
            a=int(a);actors.setdefault(a,[]).append(i)
            cubes.apply_single_update_step(a,int(m));positions.append(cubes.cube_position.copy())
        proposals=set()
        for actor,indices in actors.items():
            for width in (2,3,4,5,6,8,12,16,24,32,len(indices)):
                if width<2 or width>len(indices):continue
                for begin in range(len(indices)-width+1):
                    selected=tuple(indices[begin:begin+width]);left,right=selected[0],selected[-1]
                    if right-left<=max_span:
                        proposals.add((actor,left,right,selected))
        proposals=list(proposals);rng.shuffle(proposals);proposals.sort(key=lambda x:-len(x[3]))
        cache=OrderedDict();found=False
        for actor,left,right,selected in proposals:
            if time.perf_counter()>=deadline:break
            target=positions[right+1][actor]
            for placement,board in (('before',positions[left]),('after',positions[right+1])):
                # For late insertion, put the actor back at its segment start.
                board=board.copy();board[actor]=positions[left][actor]
                others=np.delete(board,actor,axis=0)
                if len(set(map(tuple,board)))!=len(board):continue
                from gjeometria import kubet_e_levizshme, eshte_e_lidhur
                if not eshte_e_lidhur(board):continue
                if actor not in kubet_e_levizshme(board):continue
                key=(left if placement=='before' else right,actor,placement)
                if key not in cache:
                    cache[key]=nderto_pemen(board,actor);graphs+=1
                    if len(cache)>4:cache.popitem(last=False)
                route=gjej_rrugen(cache[key],target,actor)
                if route is None or len(route)>=len(selected):continue
                middle=commands[left:right+1]
                retained=middle[middle[:,0]!=actor]
                route=np.asarray(route,dtype=np.int64).reshape(-1,2)
                replacement=np.concatenate([route,retained] if placement=='before' else [retained,route])
                k=np.concatenate([commands[:left].ravel(),replacement.ravel(),commands[right+1:].ravel(),[-1]])
                f,p=state.full(k);trials+=1
                if f<state.fitness-1e-12 and state.count(p)>=state.correct:
                    if state.promote(k,'interleaved_bfs_route_rewrite',dict(actor=actor,left=left,right=right,
                          placement=placement,old_actor_commands=len(selected),new_actor_commands=len(route),seed=seed,max_span=max_span)):
                        improvements+=1;found=True;break
            if found:break
        if not found:break
    result=dict(method='interleaved_bfs_route_rewrite',name=state.name,seed=seed,max_span=max_span,graphs=graphs,trials=trials,
                improvements=improvements,seconds=time.perf_counter()-start,fitness=state.fitness,correct=state.correct)
    json_write(ROOT/'logs'/('rewrite_'+state.name+'_'+str(time.time_ns())+'.json'),result)
    print('REWRITE RESULT',result,flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='ISS');p.add_argument('--seconds',type=float,default=180)
    p.add_argument('--seed',type=int,default=777);p.add_argument('--span',type=int,default=250)
    a=p.parse_args();search(State(a.name),a.seconds,a.seed,a.span)
