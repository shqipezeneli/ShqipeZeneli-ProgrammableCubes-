"""Cross-check contracted routing against known legal official transitions."""
import time,random
import numpy as np
from runtime import ROOT,State,official,json_write
from pair_astar import route_pair
from cooperative_astar import route_group


def check():
    state=State('ISS');commands=state.best[:-1].reshape(-1,2)
    sim=official.ProgrammableCubes(state.initial);rng=random.Random(1215001);cases=[]
    stride=max(1,len(commands)//20)
    for index,(actor,move) in enumerate(commands):
        before=sim.cube_position.copy();sim.apply_single_update_step(int(actor),int(move))
        after=sim.cube_position.copy()
        if index%stride or np.array_equal(before,after):continue
        rest=[i for i in range(len(state.types)) if i!=actor];rng.shuffle(rest)
        for count in (2,3,4,5):
            actors=tuple([int(actor)]+rest[:count-1]);targets=after[list(actors)]
            if count==2:
                route,swapped,nodes=route_pair(before,actors,targets,state.types[actors[0]]==state.types[actors[1]],
                    2,time.perf_counter()+5,10000)
                assignment=(1,0) if swapped else (0,1)
            else:
                route,assignment,nodes=route_group(before,actors,targets,state.types[list(actors)],
                    2,time.perf_counter()+5,10000)
            if route is None or len(route)!=1:raise AssertionError(('Known legal one-step route missed',index,count))
            replay=official.ProgrammableCubes(before)
            for a,m in route:replay.apply_single_update_step(int(a),int(m))
            expected=after.copy();expected[list(actors)]=after[[actors[j] for j in assignment]]
            if not np.array_equal(replay.cube_position,expected):raise AssertionError(('Official transition mismatch',index,count))
            cases.append(dict(prefix_commands=index,actors=actors,group_size=count,route=route,expanded=nodes,passed=True))
    result=dict(status='passed',seed=1215001,reference='Official ESA simulator transitions from the saved ISS sequence',
        tests=len(cases),cases=cases,
        scope='Checks exact one-step routing with independently simulated endpoints; does not prove search completeness or global optimality.')
    json_write(ROOT/'astar_validation.json',result)
    print('ASTAR CROSS-CHECK PASSED',len(cases),flush=True)


if __name__=='__main__':check()
