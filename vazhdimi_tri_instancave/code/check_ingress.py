"""A known official move must be represented by the optimistic incoming-move score."""
import numpy as np
from runtime import ROOT,SOURCE,official,json_write
from levizjet import levizjet_e_lejuara
from ingress_score import score

board=np.load(SOURCE/'simulation'/'data'/'ISS'/'Initial_Config.npy',allow_pickle=False);cases=[]
for actor,move in levizjet_e_lejuara(board)[:30]:
    sim=official.ProgrammableCubes(board);sim.apply_single_update_step(actor,move)
    goal=sim.cube_position[actor];value=score(board,goal,[actor])
    assert value>0,('Official incoming move missed',actor,move,goal)
    cases.append(dict(actor=actor,move=move,goal=goal.tolist(),incoming_count=value,passed=True))
assert cases
assert score(np.empty((0,3),dtype=np.int64),[0,0,0])==0
report=dict(status='passed',known_official_moves_checked=len(cases),empty_board_checked=True,cases=cases,
    scope='Local kinematic heuristic only; does not assert that a full route exists or that the structure remains connected.')
json_write(ROOT/'ingress_validation.json',report);print('INGRESS HEURISTIC CROSS-CHECK PASSED',len(cases),flush=True)
