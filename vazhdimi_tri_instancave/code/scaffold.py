"""Free an articulation cube by routing a misplaced cube to a bridge cell."""
from collections import deque, OrderedDict
from pathlib import Path
import time, random
import numpy as np
from runtime import ROOT, State, json_write
from gjeometria import kubet_e_levizshme
from bfs_routes import nderto_pemen, gjej_rrugen

DIRECTIONS = ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))

def neighbours(p):
    return [tuple(p[k]+d[k] for k in range(3)) for d in DIRECTIONS]

def components_without(positions, actor):
    occupied = {tuple(p):i for i,p in enumerate(positions) if i != actor}
    labels = {}
    number = 0
    for start in occupied:
        if start in labels:
            continue
        labels[start] = number
        queue = [start]
        for point in queue:
            for adjacent in neighbours(point):
                if adjacent in occupied and adjacent not in labels:
                    labels[adjacent] = number
                    queue.append(adjacent)
        number += 1
    return labels, number

def bridge_cells(positions, actor):
    labels, number = components_without(positions,actor)
    if number <= 1:
        return []
    occupied = set(map(tuple,positions))
    point = tuple(positions[actor])
    nearby = set()
    for first in neighbours(point):
        for second in neighbours(first):
            if second not in occupied:
                nearby.add(second)
    return sorted(p for p in nearby if len({labels[q] for q in neighbours(p) if q in labels}) == number)

def diagnose(state):
    p = state.positions
    movable = set(kubet_e_levizshme(p))
    wrong = [i for i in range(len(p)) if state.target_map.get(tuple(p[i])) != int(state.types[i])]
    bridges = {str(i):[list(x) for x in bridge_cells(p,i)] for i in wrong if i not in movable}
    report = dict(instanca=state.name, correct=state.correct, wrong=len(wrong),
                  movable_wrong=sum(i in movable for i in wrong), articulation_wrong=len(wrong)-sum(i in movable for i in wrong),
                  articulation_with_single_bridge={i:b for i,b in bridges.items() if b})
    json_write(ROOT/'diagnostics'/(state.name+'_bridges.json'),report)
    print('DIAGNOSTIC',state.name,{k:v for k,v in report.items() if k!='articulation_with_single_bridge'},
          'bridge_actors',len(report['articulation_with_single_bridge']),flush=True)
    return report

def search(state, seconds=180, seed=51001):
    rng = random.Random(seed)
    start = time.perf_counter()
    deadline = start+seconds
    graphs = trials = improvements = 0
    while time.perf_counter()<deadline:
        positions = state.positions.copy()
        base = state.best.copy()
        state.set_prefix(base)
        occupied = set(map(tuple,positions))
        movable = set(kubet_e_levizshme(positions))
        wrong = [i for i in range(len(positions)) if state.target_map.get(tuple(positions[i])) != int(state.types[i])]
        helpers = [i for i in wrong if i in movable]
        actors = [i for i in wrong if i not in movable]
        rng.shuffle(actors)
        cache = OrderedDict()
        found = False
        for actor in actors:
            if time.perf_counter()>=deadline:
                break
            cells = bridge_cells(positions,actor)
            rng.shuffle(cells)
            goals = [p for p,t in state.target_map.items() if t==int(state.types[actor]) and p not in occupied]
            if not goals:
                continue
            for bridge in cells:
                selected = sorted(helpers,key=lambda h:int(np.abs(positions[h]-bridge).sum()))[:12]
                others = [h for h in helpers if h not in selected]
                selected += rng.sample(others,min(8,len(others)))
                for helper in selected:
                    if time.perf_counter()>=deadline:
                        break
                    if helper not in cache:
                        cache[helper] = nderto_pemen(positions,helper)
                        graphs += 1
                        if len(cache)>12:
                            cache.popitem(last=False)
                    route = gjej_rrugen(cache[helper],bridge,helper)
                    if not route:
                        continue
                    moved = positions.copy()
                    moved[helper] = bridge
                    if actor not in kubet_e_levizshme(moved):
                        continue
                    moved_occupied = set(map(tuple,moved))
                    available_goals = [p for p,t in state.target_map.items()
                                       if t==int(state.types[actor]) and p not in moved_occupied]
                    tree = nderto_pemen(moved,actor)
                    graphs += 1
                    routes = [(len(r),g,r) for g in available_goals if (r:=gjej_rrugen(tree,g,actor))]
                    for _, goal, actor_route in sorted(routes)[:3]:
                        commands = route+actor_route
                        if (len(base)-1)//2+len(commands)>state.max_commands:
                            continue
                        k = np.concatenate([base[:-1],np.asarray(commands,dtype=np.int64).ravel(),np.array([-1],dtype=np.int64)])
                        trials += 1
                        if state.promote(k,'articulation_single_bridge',dict(seed=seed,actor=actor,helper=helper,
                                bridge=list(bridge),goal=list(goal),graphs=graphs,trials=trials)):
                            improvements += 1
                            found = True
                            break
                    if found:
                        break
                if found:
                    break
            if found:
                break
        if not found:
            break
    result = dict(method='articulation_single_bridge',instanca=state.name,seed=seed,graphs=graphs,trials=trials,
                  improvements=improvements,seconds=time.perf_counter()-start,fitness=state.fitness,correct=state.correct)
    json_write(ROOT/'logs'/('scaffold_'+state.name+'_'+str(seed)+'_'+str(time.time_ns())+'.json'),result)
    print('SCAFFOLD RESULT',result,flush=True)
    return result

if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--name',default='Enterprise')
    parser.add_argument('--seconds',type=float,default=180)
    args=parser.parse_args()
    state=State(args.name)
    diagnose(state)
    search(state,args.seconds)
