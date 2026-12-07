"""Resume promising incomplete repairs from saved alternate states, not the initial puzzle."""
import time,random,uuid,json
from runtime import ROOT,State,json_write,digest
from branch_search import Branch
import followup_bfs,multi_bridge,compound_bridge


def candidate_paths(state,seed,deadline,limit):
    rng=random.Random(seed);ranked=[]
    for origin in (ROOT/'branches'/state.name).glob('*/origin.json'):
        data=json.loads(origin.read_text(encoding='utf-8'))
        if not any(tag in data.get('chromosome','') for tag in ('peeling_candidates','source_target_candidates','target_corridor_candidates','excavation_candidates')):continue
        versions=[]
        for report in origin.parent.glob('*/verification.json'):
            r=json.loads(report.read_text(encoding='utf-8'))
            if state.correct-3<=r['correct']<=state.correct and r['fitness']>state.fitness+1e-12:
                versions.append((r['fitness'],report.parent/'chromosome.npy',r))
        if versions:ranked.append(min(versions,key=lambda x:x[0]))
    rng.shuffle(ranked);ranked.sort(key=lambda x:x[0]);selected=[];seen=set()
    current=tuple(sorted((int(t),*map(int,p)) for t,p in zip(state.types,state.positions)))
    seen.add(current)
    # Deduplicate actual final typed configurations, not only command arrays.
    for _,path,metadata in ranked[:max(12,limit*4)]:
        if time.perf_counter()>=deadline:break
        import numpy as np
        k=np.load(path,allow_pickle=False);fitness,positions=state.full(k)
        if abs(fitness-metadata['fitness'])>1e-12:raise RuntimeError('Saved branch metadata differs from ESA')
        topology=tuple(sorted((int(t),*map(int,p)) for t,p in zip(state.types,positions)))
        if topology in seen:continue
        seen.add(topology);selected.append(path)
        if len(selected)>=limit:break
    return selected


def search(state,seconds=600,seed=1525001,limit=4):
    started=time.perf_counter();cpu=time.process_time();deadline=started+seconds
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    path=ROOT/'logs'/('elite_repair_'+state.name+'_'+uuid.uuid4().hex+'.json')
    report=dict(method='elite_alternative_state_repair',name=state.name,seed=seed,status='running',
        initial=initial,trials=[],budget_seconds=seconds)
    json_write(path,report)
    try:
        candidates=candidate_paths(state,seed,deadline,limit)
        report['selected_candidates']=[p.relative_to(ROOT).as_posix() for p in candidates]
        for index,candidate in enumerate(candidates):
            if time.perf_counter()>=deadline:break
            before=state.fitness;branch=Branch(state,candidate,seed+index)
            trial=dict(chromosome=candidate.relative_to(ROOT).as_posix(),sha256=digest(candidate),
                starting_correct=branch.correct,starting_fitness=branch.fitness,operators=[])
            operators=[('bfs',lambda b,t,r:followup_bfs.search(b,t,r),20),
                ('multi_bridge',lambda b,t,r:multi_bridge.search(b,t,r,True,3,2,18),95),
                ('compound_bridge',lambda b,t,r:compound_bridge.search(b,t,r,True,18),70)]
            for offset,(name,operator,budget) in enumerate(operators):
                if time.perf_counter()>=deadline:break
                remaining=deadline-time.perf_counter();branch.set_prefix(branch.best)
                operator(branch,min(budget,remaining),seed+index*100+offset)
                trial['operators'].append(dict(method=name,branch_correct=branch.correct,
                    branch_fitness=branch.fitness,global_correct=state.correct,global_fitness=state.fitness))
                json_write(path,dict(report,active_trial=trial))
                branch_shape=tuple(sorted((int(t),*map(int,p)) for t,p in zip(branch.types,branch.positions)))
                incumbent_shape=tuple(sorted((int(t),*map(int,p)) for t,p in zip(state.types,state.positions)))
                if branch_shape==incumbent_shape:
                    trial['termination']='Rejoined the incumbent typed configuration; no distinct topology remains.'
                    break
            trial.update(global_improvement=state.fitness<before-1e-12)
            report['trials'].append(trial);json_write(path,report)
        report['status']='completed'
    except BaseException as error:
        report.update(status='interrupted' if isinstance(error,KeyboardInterrupt) else 'failed',error=repr(error))
        raise
    finally:
        report.update(seconds=time.perf_counter()-started,cpu_seconds=time.process_time()-cpu,
            correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
        json_write(path,report)
    print('ELITE REPAIR RESULT',{k:v for k,v in report.items() if k!='trials'},flush=True)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='JWST');p.add_argument('--seconds',type=float,default=600)
    p.add_argument('--seed',type=int,default=1525001);p.add_argument('--limit',type=int,default=4)
    a=p.parse_args();search(State(a.name),a.seconds,a.seed,a.limit)
