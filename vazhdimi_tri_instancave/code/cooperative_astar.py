"""Bounded joint A* for small actor groups, with typed goal permutations."""
import time, random, heapq, itertools, hashlib
import numpy as np
from runtime import ROOT, State, official, json_write
from pair_astar import MODELS, DIFFERENCES, DISPLACEMENTS, MAX_L1, MAX_COORDINATE
from relaxed_move_bound import coordinate_bound
from scaffold import neighbours

METHODS={3:'cooperative_three_cube_astar',4:'cooperative_four_cube_astar',5:'cooperative_five_cube_astar',6:'cooperative_six_cube_astar'}


def route_group(board,actors,targets,types,limit,deadline,max_nodes=5000):
    count=len(actors);active=set(actors)
    fixed={tuple(p) for i,p in enumerate(board) if i not in active};labels={};number=0
    for point in fixed:
        if point in labels:continue
        labels[point]=number;queue=[point]
        for p in queue:
            for q in neighbours(p):
                if q in fixed and q not in labels:labels[q]=number;queue.append(q)
        number+=1
    full_mask=(1<<number)-1
    permutations=[p for p in itertools.permutations(range(count)) if all(types[j]==types[p[j]] for j in range(count))]
    goals={tuple(map(int,np.asarray(targets)[list(p)].ravel())):p for p in permutations}
    start=tuple(map(int,board[list(actors)].ravel()))
    def heuristic(key):
        return min(coordinate_bound(key,target,MAX_L1,MAX_COORDINATE) for target in goals)
    initial_bound=heuristic(start)
    if initial_bound>=limit:return None,None,0
    serial=itertools.count();heap=[(initial_bound,0,next(serial),start)]
    cost={start:0};parent={};expanded=0
    while heap and expanded<max_nodes and time.perf_counter()<deadline:
        _,minus_g,_,key=heapq.heappop(heap);g=-minus_g
        if cost.get(key)!=g:continue
        if key in goals:
            route=[];current=key
            while current!=start:
                previous,actor,move=parent[current];route.append([actors[actor],move]);current=previous
            return route[::-1],goals[key],expanded
        expanded+=1;points=[key[j*3:j*3+3] for j in range(count)]
        contacts=[]
        for point in points:
            mask=0
            for q in neighbours(point):
                if q in labels:mask|=1<<labels[q]
            contacts.append(mask)
        for actor in range(count):
            remaining=[j for j in range(count) if j!=actor]
            # Fixed-component 0 is the seed of an exact connectivity traversal.
            reached_mask=1;reached=set();changed=True
            while changed:
                changed=False
                for j in remaining:
                    adjacent=any(sum(abs(x-y) for x,y in zip(points[j],points[k]))==1 for k in reached)
                    if j not in reached and (contacts[j]&reached_mask or adjacent):
                        reached.add(j);reached_mask|=contacts[j];changed=True
            if reached_mask!=full_mask or len(reached)!=len(remaining):continue
            other_points={points[j] for j in remaining};position=np.asarray(points[actor],dtype=np.int64)
            for axis in range(3):
                occupancy=np.asarray([tuple(position+d) in fixed or tuple(position+d) in other_points for d in DIFFERENCES[axis]],dtype=np.bool_)
                for direction in (0,1):
                    legal,pattern=official.check_if_move_is_valid(direction,occupancy,MODELS.move_pattern_mapping,
                        MODELS.move_patterns_occupied,MODELS.move_patterns_empty)
                    if not legal or pattern is None:continue
                    destination=tuple(map(int,position+DISPLACEMENTS[axis*int(MODELS.number_moves)+pattern]))
                    if destination in fixed or destination in other_points:raise RuntimeError('ESA pattern collision')
                    successor=key[:actor*3]+destination+key[actor*3+3:];new_cost=g+1
                    if new_cost+heuristic(successor)>=limit or new_cost>=cost.get(successor,limit):continue
                    cost[successor]=new_cost;parent[successor]=(key,actor,axis*2+direction)
                    heapq.heappush(heap,(new_cost+heuristic(successor),-new_cost,next(serial),successor))
    return None,None,expanded


def search(state,seconds=300,seed=1185001,short_first=False,max_actors=3,min_window=6,window_seconds=2.5,max_nodes=6000,window_count=400):
    started=time.perf_counter();deadline=started+seconds;rng=random.Random(seed)
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    windows=expanded=trials=improvements=0;attempted=set();cached_skips=0
    while time.perf_counter()<deadline:
        commands=state.best[:-1].reshape(-1,2);candidates=[]
        for left in range(len(commands)-5):
            actors=set();right=left
            while right<len(commands) and right-left<80:
                a=int(commands[right,0])
                if a not in actors and len(actors)==max_actors:break
                actors.add(a);right+=1
                if short_first and len(actors)==max_actors and right-left>=min_window and right-left in (6,8,10,12,16,20,32,48,64,80):
                    candidates.append((left,right,tuple(sorted(actors))))
            if len(actors)==max_actors and right-left>=min_window:candidates.append((left,right,tuple(sorted(actors))))
        candidates=list(set(candidates));rng.shuffle(candidates)
        candidates.sort(key=lambda p:(p[1]-p[0]) if short_first else -(p[1]-p[0]));candidates=candidates[:window_count]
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
            route,assignment,nodes=route_group(snapshots[left],actors,snapshots[right][list(actors)],
                state.types[list(actors)],right-left,min(deadline,time.perf_counter()+window_seconds),max_nodes)
            windows+=1;expanded+=nodes
            if route is None:continue
            local=official.ProgrammableCubes(snapshots[left])
            for a,m in route:local.apply_single_update_step(int(a),int(m))
            expected=snapshots[right].copy();expected[list(actors)]=snapshots[right][[actors[j] for j in assignment]]
            if not np.array_equal(local.cube_position,expected):raise RuntimeError('Cooperative A* differs from official simulator')
            permutation=np.arange(len(state.types));inverse=np.argsort(assignment)
            for i,a in enumerate(actors):permutation[a]=actors[inverse[i]]
            tail=commands[right:].copy();tail[:,0]=permutation[tail[:,0]]
            k=np.concatenate([commands[:left].ravel(),np.asarray(route,dtype=np.int64).ravel(),tail.ravel(),[-1]])
            f,p=state.full(k);trials+=1
            if f<state.fitness-1e-12 and state.count(p)>=state.correct:
                method=METHODS[max_actors]
                if state.promote(k,method,dict(seed=seed,left=left,right=right,
                    actors=actors,assignment=assignment,old_commands=right-left,new_commands=len(route),expanded=nodes,
                    heuristic='additive_coordinate_and_manhattan_bound',short_first=short_first,
                    min_window=min_window,window_seconds=window_seconds,max_nodes=max_nodes)):
                    improvements+=1;found=True;break
        if not found:break
    report=dict(method=METHODS[max_actors],name=state.name,seed=seed,max_actors=max_actors,
        seconds=time.perf_counter()-started,budget_seconds=seconds,initial=initial,
        windows=windows,expanded=expanded,trials=trials,improvements=improvements,cached_skips=cached_skips,short_first=short_first,
        min_window=min_window,window_seconds=window_seconds,max_nodes=max_nodes,window_count=window_count,
        correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    json_write(ROOT/'logs'/('cooperative_astar_'+state.name+'_'+str(time.time_ns())+'.json'),report)
    print('COOPERATIVE ASTAR RESULT',report,flush=True)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='ISS');p.add_argument('--seconds',type=float,default=300)
    p.add_argument('--seed',type=int,default=1185001);p.add_argument('--short-first',action='store_true');p.add_argument('--actors',type=int,choices=(3,4,5,6),default=3)
    p.add_argument('--min-window',type=int,default=6);p.add_argument('--window-seconds',type=float,default=2.5)
    p.add_argument('--nodes',type=int,default=6000);p.add_argument('--windows',type=int,default=400)
    a=p.parse_args();search(State(a.name),a.seconds,a.seed,a.short_first,a.actors,a.min_window,a.window_seconds,a.nodes,a.windows)
