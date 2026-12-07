"""Large-neighborhood deletion and repair, keeping the global correct count safe."""
import time,random,uuid,hashlib
from collections import defaultdict
import numpy as np
from runtime import ROOT,State,json_write,digest,official
from branch_search import Branch
from bfs_search import kerko_bfs
from diverse_gateway import DiverseGateway
from prune import remove_loops


class CountProtectedIncumbent:
    def __init__(self,state):self.state=state
    def __getattr__(self,key):return getattr(self.state,key)
    def promote(self,k,method,details=None):
        _,positions=self.state.evaluate(k)
        if self.state.count(positions)<self.state.correct:return False
        return self.state.promote(k,method,details)

def clean_sequence(branch,details,deadline):
    commands=branch.best[:-1].reshape(-1,2);sim=official.ProgrammableCubes(branch.initial)
    key=hashlib.blake2b(sim.cube_position.tobytes(),digest_size=20).digest()
    states=[key];seen={key:0};kept=[]
    for actor,move in commands:
        if time.perf_counter()>=deadline:return False
        old=sim.cube_position[int(actor)].copy();sim.apply_single_update_step(int(actor),int(move))
        if np.array_equal(old,sim.cube_position[int(actor)]):continue
        key=hashlib.blake2b(sim.cube_position.tobytes(),digest_size=20).digest()
        if key in seen:
            index=seen[key]
            for discarded in states[index+1:]:seen.pop(discarded,None)
            del states[index+1:];del kept[index:]
        else:
            kept.append([int(actor),int(move)]);states.append(key);seen[key]=len(kept)
    if len(kept)==len(commands):return False
    k=np.concatenate([np.asarray(kept,dtype=np.int64).ravel(),[-1]])
    _,positions=branch.full(k)
    if not np.array_equal(positions,branch.positions):raise RuntimeError('Cleanup changed the verified endpoint')
    return branch.promote(k,'destroy_repair_ineffective_and_cycle_cleanup',dict(details,
        cleanup_removed_commands=len(commands)-len(kept)))


def removal_groups(commands,rng):
    actors=defaultdict(list)
    for index,(actor,_) in enumerate(commands):actors[int(actor)].append(index)
    actor_groups=[tuple(v) for v in actors.values() if 2<=len(v)<=96]
    rng.shuffle(actor_groups);actor_groups.sort(key=lambda p:-len(p))
    blocks=[]
    for width in (8,12,16,24,32,48,64,96):
        if width>=len(commands):continue
        starts={len(commands)-width}
        starts.update(rng.randrange(len(commands)-width+1) for _ in range(8))
        blocks.extend(tuple(range(left,left+width)) for left in starts)
    rng.shuffle(blocks);result=[];seen=set()
    for index in range(max(len(actor_groups),len(blocks))):
        for source in (actor_groups,blocks):
            if index<len(source) and source[index] not in seen:
                seen.add(source[index]);result.append(source[index])
    return result


def search(state,seconds=900,seed=1395001,max_loss=4):
    started=time.perf_counter();deadline=started+seconds;rng=random.Random(seed)
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    directory=ROOT/'branches'/state.name/('destroy_repair_'+uuid.uuid4().hex);directory.mkdir(parents=True)
    log=ROOT/'logs'/('destroy_repair_'+state.name+'_'+uuid.uuid4().hex+'.json')
    protected=CountProtectedIncumbent(state);history=[];trials=repairs=improvements=base_number=0
    while time.perf_counter()<deadline:
        base=state.best.copy();commands=base[:-1].reshape(-1,2);before=state.fitness
        base_path=directory/('base_'+str(base_number)+'.npy');np.save(base_path,base,allow_pickle=False);base_number+=1
        base_hash=digest(base_path);found=False
        for group in removal_groups(commands,rng):
            if time.perf_counter()>=deadline:break
            trials+=1;keep=np.ones(len(commands),dtype=np.bool_);keep[list(group)]=False
            k=np.concatenate([commands[keep].ravel(),[-1]])
            fitness,positions=state.full(k);correct=state.count(positions)
            details=dict(seed=seed,trial=trials,base=base_path.relative_to(ROOT).as_posix(),base_sha256=base_hash,
                removed_indices=list(group),removed_commands=len(group))
            record=dict(trial=trials,removed_commands=len(group),temporary_correct=correct,
                temporary_fitness=fitness,base=details['base'],removed_indices=list(group))
            if correct>=state.correct and state.promote(k,'destroy_repair_direct_pruning',details):found=True
            elif correct>=state.correct-max_loss and time.perf_counter()<deadline:
                repairs+=1;candidate=directory/('candidate_'+str(trials)+'.npy');np.save(candidate,k,allow_pickle=False)
                branch=Branch(protected,candidate,seed+trials)
                clean_sequence(branch,details,deadline)
                branch.set_prefix(branch.best)
                def checkpoint(result,elapsed):branch.promote(result['kromozomi'],'destroy_repair_bfs',details)
                result=kerko_bfs(branch.evaluate,branch.best,branch.types,branch.targets,branch.target_types,
                    branch.max_commands,sekonda=min(4,max(.01,deadline-time.perf_counter())),max_grafe=1500,
                    kur_permiresohet=checkpoint)
                branch.promote(result['kromozomi'],'destroy_repair_bfs',details)
                clean_sequence(branch,details,deadline)
                for layer in range(max_loss+1):
                    if time.perf_counter()>=deadline or state.fitness<before-1e-12:break
                    if branch.correct==len(branch.types):break
                    old_local=branch.fitness;branch.set_prefix(branch.best)
                    motor=DiverseGateway(vlereso=branch.evaluate,kromozomi=branch.best,tipat=branch.types,
                        objektivat=branch.targets,tipat_objektiv=branch.target_types,max_komanda=branch.max_commands,
                        sekonda=min(8,deadline-time.perf_counter()),max_grafe=1800,seed=seed+trials*100+layer)
                    motor.parking_width=8;result=motor.kerko(max_pune=1000);del motor
                    branch.promote(result['kromozomi'],'destroy_repair_gateway',dict(details,layer=layer))
                    if branch.fitness>=old_local-1e-12:break
                record.update(repaired_correct=branch.correct,repaired_fitness=branch.fitness)
                found=state.fitness<before-1e-12
            else:record['repair_skipped']='correct_count_loss_exceeds_limit'
            record.update(global_correct=state.correct,global_fitness=state.fitness,global_improvement=found)
            history.append(record)
            json_write(log,dict(method='large_neighborhood_destroy_repair',name=state.name,seed=seed,status='running',
                initial=initial,history=history,trials=trials,repairs=repairs,improvements=improvements))
            if found:
                improvements+=1;remove_loops(state);break
        if not found:break
    report=dict(method='large_neighborhood_destroy_repair',name=state.name,seed=seed,status='completed',
        seconds=time.perf_counter()-started,budget_seconds=seconds,max_loss=max_loss,initial=initial,
        trials=trials,repairs=repairs,improvements=improvements,history=history,
        correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    json_write(log,report)
    print('DESTROY REPAIR RESULT', {k:v for k,v in report.items() if k!='history'},flush=True)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='ISS');p.add_argument('--seconds',type=float,default=900)
    p.add_argument('--seed',type=int,default=1395001);p.add_argument('--max-loss',type=int,default=4)
    a=p.parse_args();search(State(a.name),a.seconds,a.seed,a.max_loss)
