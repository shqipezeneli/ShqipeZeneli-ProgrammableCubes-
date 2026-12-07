"""Joint A* routing of two cubes within a contiguous command window.

The other cubes stay fixed. Their connected components are contracted to
labels, so a cube is movable precisely when its partner touches all fixed
components. Collision patterns and displacements come from ESA unchanged.
"""
import time, random, heapq, itertools, hashlib
import numpy as np
from runtime import ROOT, State, official, json_write
from CubeMoveset import MoveSetRev
from scaffold import neighbours
from relaxed_move_bound import coordinate_bound

MODELS=MoveSetRev()
DIFFERENCES=np.asarray(MODELS.diffs_to_surrounding,dtype=np.int64)
DISPLACEMENTS=np.asarray(MODELS.displacements,dtype=np.int64)
MAX_L1=int(np.abs(DISPLACEMENTS).sum(axis=1).max())
MAX_COORDINATE=int(np.abs(DISPLACEMENTS).max())


def route_pair(board,actors,targets,interchangeable,limit,deadline,max_nodes=5000):
    active=set(actors);fixed={tuple(p) for i,p in enumerate(board) if i not in active}
    labels={};components=0
    for point in fixed:
        if point in labels:continue
        labels[point]=components;queue=[point]
        for p in queue:
            for q in neighbours(p):
                if q in fixed and q not in labels:labels[q]=components;queue.append(q)
        components+=1
    full_mask=(1<<components)-1
    start=tuple(map(int,board[list(actors)].ravel()))
    target=tuple(map(int,np.asarray(targets).ravel()))
    swapped=target[3:]+target[:3]
    def heuristic(key):
        direct=coordinate_bound(key,target,MAX_L1,MAX_COORDINATE)
        if interchangeable:direct=min(direct,coordinate_bound(key,swapped,MAX_L1,MAX_COORDINATE))
        return direct
    initial_bound=heuristic(start)
    if initial_bound>=limit:return None,False,0
    serial=itertools.count();heap=[(initial_bound,0,next(serial),start)]
    cost={start:0};parent={};expanded=0
    while heap and expanded<max_nodes and time.perf_counter()<deadline:
        _,minus_g,_,key=heapq.heappop(heap);g=-minus_g
        if cost.get(key)!=g:continue
        if key==target or (interchangeable and key==swapped):
            commands=[];current=key
            while current!=start:
                previous,local_actor,move=parent[current]
                commands.append([actors[local_actor],move]);current=previous
            return commands[::-1],key==swapped and key!=target,expanded
        expanded+=1
        points=(key[:3],key[3:])
        for actor in (0,1):
            other=points[1-actor];mask=0
            for q in neighbours(other):
                if q in labels:mask|=1<<labels[q]
            if mask!=full_mask:continue
            position=np.asarray(points[actor],dtype=np.int64)
            for axis in range(3):
                occupancy=np.asarray([tuple(position+d) in fixed or tuple(position+d)==other for d in DIFFERENCES[axis]],dtype=np.bool_)
                for direction in (0,1):
                    legal,pattern=official.check_if_move_is_valid(direction,occupancy,MODELS.move_pattern_mapping,
                        MODELS.move_patterns_occupied,MODELS.move_patterns_empty)
                    if not legal or pattern is None:continue
                    destination=tuple(map(int,position+DISPLACEMENTS[axis*int(MODELS.number_moves)+pattern]))
                    if destination in fixed or destination==other:raise RuntimeError('ESA pattern collision')
                    successor=destination+other if actor==0 else other+destination
                    new_cost=g+1
                    if new_cost+heuristic(successor)>=limit or new_cost>=cost.get(successor,limit):continue
                    cost[successor]=new_cost;parent[successor]=(key,actor,axis*2+direction)
                    heapq.heappush(heap,(new_cost+heuristic(successor),-new_cost,next(serial),successor))
    return None,False,expanded


def search(state,seconds=240,seed=1155001,window_seconds=2,max_nodes=5000,window_count=400):
    started=time.perf_counter();deadline=started+seconds;rng=random.Random(seed)
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    windows=expanded=trials=improvements=0;attempted=set();cached_skips=0
    while time.perf_counter()<deadline:
        commands=state.best[:-1].reshape(-1,2);candidates=[]
        for left in range(len(commands)-3):
            actors=set();right=left
            while right<len(commands) and right-left<80:
                actor=int(commands[right,0])
                if actor not in actors and len(actors)==2:break
                actors.add(actor);right+=1
            if len(actors)==2 and right-left>=4:candidates.append((left,right,tuple(sorted(actors))))
        rng.shuffle(candidates);candidates.sort(key=lambda p:-(p[1]-p[0]));candidates=candidates[:window_count]
        endpoints={p for left,right,_ in candidates for p in (left,right)}
        cubes=official.ProgrammableCubes(state.initial);snapshots={}
        if 0 in endpoints:snapshots[0]=cubes.cube_position.copy()
        for index,(a,m) in enumerate(commands,1):
            cubes.apply_single_update_step(int(a),int(m))
            if index in endpoints:snapshots[index]=cubes.cube_position.copy()
        found=False
        for left,right,actors in candidates:
            if time.perf_counter()>=deadline:break
            problem_key=hashlib.blake2b(snapshots[left].tobytes()+snapshots[right][list(actors)].tobytes()+
                np.asarray([*actors,right-left],dtype=np.int64).tobytes(),digest_size=20).digest()
            if problem_key in attempted:cached_skips+=1;continue
            attempted.add(problem_key)
            same_kind=state.types[actors[0]]==state.types[actors[1]]
            route,swapped,nodes=route_pair(snapshots[left],actors,snapshots[right][list(actors)],same_kind,
                right-left,min(deadline,time.perf_counter()+window_seconds),max_nodes)
            windows+=1;expanded+=nodes
            if route is None:continue
            local=official.ProgrammableCubes(snapshots[left])
            for a,m in route:local.apply_single_update_step(int(a),int(m))
            expected=snapshots[right].copy()
            if swapped:expected[list(actors)]=expected[list(actors)[::-1]]
            if not np.array_equal(local.cube_position,expected):
                raise RuntimeError('Joint A* route differs from official simulator')
            tail=commands[right:].copy()
            if swapped:
                a,b=actors;tail[:,0]=np.where(tail[:,0]==a,b,np.where(tail[:,0]==b,a,tail[:,0]))
            k=np.concatenate([commands[:left].ravel(),np.asarray(route,dtype=np.int64).ravel(),tail.ravel(),[-1]])
            f,p=state.full(k);trials+=1
            if f<state.fitness-1e-12 and state.count(p)>=state.correct:
                if state.promote(k,'joint_pair_astar_route_rewrite',dict(seed=seed,left=left,right=right,
                    actors=actors,old_commands=right-left,new_commands=len(route),swapped=bool(swapped),expanded=nodes,
                    heuristic='additive_coordinate_and_manhattan_bound',window_seconds=window_seconds,max_nodes=max_nodes)):
                    improvements+=1;found=True;break
        if not found:break
    report=dict(method='joint_pair_astar_route_rewrite',name=state.name,seed=seed,
        seconds=time.perf_counter()-started,budget_seconds=seconds,initial=initial,
        windows=windows,expanded=expanded,trials=trials,improvements=improvements,cached_skips=cached_skips,
        window_seconds=window_seconds,max_nodes=max_nodes,window_count=window_count,
        correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    json_write(ROOT/'logs'/('pair_astar_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('PAIR ASTAR RESULT',report,flush=True)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='ISS');p.add_argument('--seconds',type=float,default=240)
    p.add_argument('--seed',type=int,default=1155001);p.add_argument('--window-seconds',type=float,default=2)
    p.add_argument('--nodes',type=int,default=5000);p.add_argument('--windows',type=int,default=400)
    a=p.parse_args();search(State(a.name),a.seconds,a.seed,a.window_seconds,a.nodes,a.windows)
