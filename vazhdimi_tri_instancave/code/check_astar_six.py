"""Independent official-transition checks before trying six-cube windows."""
import time,random
import numpy as np
from runtime import ROOT,State,official,json_write
from cooperative_astar import route_group

state=State('ISS');commands=state.best[:-1].reshape(-1,2)
sim=official.ProgrammableCubes(state.initial);rng=random.Random(1485001);cases=[]
stride=max(1,len(commands)//16)
for index,(actor,move) in enumerate(commands):
    before=sim.cube_position.copy();sim.apply_single_update_step(int(actor),int(move));after=sim.cube_position.copy()
    if index%stride or np.array_equal(before,after):continue
    rest=[i for i in range(len(state.types)) if i!=actor];rng.shuffle(rest)
    actors=tuple([int(actor)]+rest[:5])
    route,assignment,nodes=route_group(before,actors,after[list(actors)],state.types[list(actors)],
        2,time.perf_counter()+5,10000)
    assert route is not None and len(route)==1,('Missed official step',index)
    replay=official.ProgrammableCubes(before)
    for a,m in route:replay.apply_single_update_step(int(a),int(m))
    expected=after.copy();expected[list(actors)]=after[[actors[j] for j in assignment]]
    assert np.array_equal(replay.cube_position,expected),('Endpoint differs from ESA',index)
    cases.append(dict(prefix_commands=index,actors=actors,group_size=6,route=route,expanded=nodes,passed=True))
report=dict(status='passed',tests=len(cases),cases=cases,seed=1485001,
    scope='Six-cube contracted routing checked against official one-step endpoints; no global optimality or exhaustive coverage claim.')
json_write(ROOT/'astar_six_validation.json',report)
print('SIX-CUBE OFFICIAL CROSS-CHECK PASSED',len(cases),flush=True)
