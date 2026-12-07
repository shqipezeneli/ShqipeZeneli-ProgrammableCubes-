"""Local target-entry heuristic using unchanged ESA collision/movement patterns.

This counts plausible incoming moves, not complete paths or connectivity proofs.
"""
import numpy as np
from numba import njit
from runtime import official
from pair_astar import MODELS,DIFFERENCES,DISPLACEMENTS

UNIQUE=np.unique(DISPLACEMENTS,axis=0)
RADIUS=int(np.abs(DIFFERENCES).max()+np.abs(DISPLACEMENTS).max())


@njit(cache=True)
def incoming_count(occupied,unique,differences,displacements,mapping,required,empty,num_models,radius):
    count=0
    for d in unique:
        x=-d[0];y=-d[1];z=-d[2]
        if occupied[x+radius,y+radius,z+radius]:continue
        found=False
        for axis in range(3):
            around=np.empty(24,dtype=np.bool_)
            for j in range(24):
                around[j]=occupied[x+differences[axis,j,0]+radius,
                    y+differences[axis,j,1]+radius,z+differences[axis,j,2]+radius]
            for direction in range(2):
                valid,pattern=official.check_if_move_is_valid(direction,around,mapping,required,empty)
                if valid and pattern is not None:
                    delta=displacements[axis*num_models+pattern]
                    if x+delta[0]==0 and y+delta[1]==0 and z+delta[2]==0:
                        found=True;break
            if found:break
        if found:count+=1
    return count


def score(board,goal,ignored=()):
    mask=np.ones(len(board),dtype=np.bool_)
    if len(ignored):mask[list(ignored)]=False
    local=np.asarray(board[mask],dtype=np.int64)-np.asarray(goal,dtype=np.int64)+RADIUS
    inside=np.all((local>=0)&(local<=2*RADIUS),axis=1);local=local[inside]
    occupied=np.zeros((2*RADIUS+1,)*3,dtype=np.bool_)
    if len(local):occupied[local[:,0],local[:,1],local[:,2]]=True
    return int(incoming_count(occupied,UNIQUE,DIFFERENCES,DISPLACEMENTS,MODELS.move_pattern_mapping,
        MODELS.move_patterns_occupied,MODELS.move_patterns_empty,int(MODELS.number_moves),RADIUS))
