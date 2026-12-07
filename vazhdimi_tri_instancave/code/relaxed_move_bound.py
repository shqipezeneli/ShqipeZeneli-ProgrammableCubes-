"""Admissible additive distance bound when one command moves one active cube."""


def coordinate_bound(key,target,max_l1,max_coordinate):
    total=0
    for start in range(0,len(key),3):
        dx=abs(key[start]-target[start]);dy=abs(key[start+1]-target[start+1]);dz=abs(key[start+2]-target[start+2])
        total+=max((dx+dy+dz+max_l1-1)//max_l1,
                   (max(dx,dy,dz)+max_coordinate-1)//max_coordinate)
    return total
