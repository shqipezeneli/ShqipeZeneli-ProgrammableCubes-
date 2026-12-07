"""Planner contract check on a synthetic goal derived from an official legal move.

This is a kinematic fixture, not an optimization result or a modified ESA dataset.
"""
import time,random,itertools
from types import SimpleNamespace
import numpy as np
from runtime import ROOT,SOURCE,official,json_write
from levizjet import levizjet_e_lejuara
from target_corridor import target_plans

board=np.load(SOURCE/'simulation'/'data'/'ISS'/'Initial_Config.npy',allow_pickle=False)
types=np.load(SOURCE/'simulation'/'data'/'ISS'/'Initial_Cube_Types.npy',allow_pickle=False).reshape(-1)
tested=[]
for actor,move in levizjet_e_lejuara(board)[:8]:
    simulator=official.ProgrammableCubes(board);simulator.apply_single_update_step(actor,move)
    goal=tuple(simulator.cube_position[actor])
    fixture=SimpleNamespace(types=types,target_map={goal:int(types[actor])})
    stats=dict(graphs=0,target_states=0)
    for commands,expected,details in itertools.islice(target_plans(fixture,board,actor,[],[],
            random.Random(1585001+actor),time.perf_counter()+12,stats,2,4),2):
        replay=official.ProgrammableCubes(board)
        for cube,command in commands:replay.apply_single_update_step(int(cube),int(command))
        assert np.array_equal(replay.cube_position,expected),'Planner endpoint differs from ESA'
        assert tuple(expected[actor])==goal
        tested.append(dict(actor=actor,goal=list(goal),commands=len(commands),target_helpers=details['target_helpers'],passed=True))
    if len(tested)>=2:break
assert tested,'No target-support plan reached the fixture; do not claim validation'
report=dict(status='passed',tests=len(tested),cases=tested,
    scope='Synthetic goal derived from an official legal move, followed by independent replay of generated support plans. No optimization score or global improvement is claimed.')
json_write(ROOT/'target_corridor_validation.json',report);print('TARGET CORRIDOR OFFICIAL CROSS-CHECK PASSED',len(tested),flush=True)
