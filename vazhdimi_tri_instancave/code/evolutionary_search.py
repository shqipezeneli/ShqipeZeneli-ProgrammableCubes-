"""Memetic evolution of state-conditioned routing recipes from a saved ESA solution.

The genome is a sequence of heuristic recipes, not a raw splice of incompatible
command histories. A fixed verified checkpoint is the anchor for all individuals.
Selection, one-point crossover, mutation and elitism operate on those recipes.
Each resulting command chromosome is replayed by the unchanged official simulator.
"""
import time,random,uuid,json,hashlib
from pathlib import Path
import numpy as np
from runtime import ROOT,State,official,json_write,digest
from branch_search import Branch
from levizjet import levizjet_e_lejuara
from diverse_gateway import DiverseGateway
import followup_bfs,dual_scaffold,multi_bridge,targeted_peeling

OPS=('perturb','bfs','gateway','dual','multi_bridge','peel')


def crossover(first,second,rng):
    if len(first)!=len(second) or len(first)<2:raise ValueError('Equal genome lengths >= 2 required')
    cut=rng.randrange(1,len(first))
    return tuple(first[:cut]+second[cut:]),cut


def mutate(genome,rng,rate=.35):
    child=list(genome);changes=[]
    indices=[i for i in range(len(child)) if rng.random()<rate]
    if not indices:indices=[rng.randrange(len(child))]
    for i in indices:
        old=child[i];op=rng.choice(OPS)
        child[i]=(op,rng.randrange(1,2_000_000_000))
        changes.append(dict(index=i,before=old,after=child[i]))
    return tuple(child),changes


class EvolutionIncumbent:
    def __init__(self,state,lineage):self.state=state;self.lineage=lineage;self.gene=None
    def __getattr__(self,key):return getattr(self.state,key)
    def promote(self,k,method,details=None):
        return self.state.promote(k,'evolutionary_memetic_'+method,
            dict(lineage=self.lineage,gene=self.gene,operator=details))


def perturb(incumbent,branch,seed,folder,deadline):
    rng=random.Random(seed);k=branch.best.copy();board=branch.positions.copy();moves_applied=[]
    visited={hashlib.blake2b(board.tobytes(),digest_size=20).digest()}
    for _ in range(1+seed%4):
        if time.perf_counter()>=deadline or (len(k)-1)//2>=incumbent.max_commands:break
        candidates=levizjet_e_lejuara(board)
        if not candidates:break
        occupied={tuple(p):int(t) for p,t in zip(board,incumbent.types)}
        goals=np.asarray([p for p,t in incumbent.target_map.items() if occupied.get(p)!=t],dtype=np.int64)
        nearby=[(a,m) for a,m in candidates if len(goals) and np.abs(goals-board[a]).sum(axis=1).min()<=4]
        choices=nearby if nearby and rng.random()<.85 else candidates;rng.shuffle(choices)
        moved=False
        for actor,command in choices[:24]:
            simulator=official.ProgrammableCubes(board)
            simulator.apply_single_update_step(int(actor),int(command));new=simulator.cube_position.copy()
            key=hashlib.blake2b(new.tobytes(),digest_size=20).digest()
            if key in visited:continue
            visited.add(key);board=new
            k=np.concatenate([k[:-1],[actor,command,-1]]).astype(np.int64)
            moves_applied.append([int(actor),int(command)]);moved=True;break
        if not moved:break
    fitness,positions=incumbent.full(k)
    if not np.array_equal(board,positions):raise RuntimeError('Evolution perturbation differs from official ESA replay')
    file=folder/('perturb_'+uuid.uuid4().hex+'.npy');np.save(file,k,allow_pickle=False)
    json_write(file.with_suffix('.json'),dict(seed=seed,moves=moves_applied,fitness=fitness,
        correct=incumbent.count(positions),chromosome_sha256=digest(file)))
    incumbent.promote(k,'legal_perturbation',dict(seed=seed,moves=moves_applied))
    return Branch(incumbent,file,seed)


def stopped(name):
    return (ROOT/'continuation'/'STOP_ALL').exists() or (ROOT/'continuation'/('STOP_'+name)).exists()


def evaluate_genome(state,anchor,genome,lineage,folder,deadline,gene_seconds):
    identifier=uuid.uuid4().hex;directory=folder/identifier;directory.mkdir()
    lineage=dict(lineage,individual=identifier,genome=genome)
    proxy=EvolutionIncumbent(state,lineage);branch=Branch(proxy,anchor,int(genome[0][1]))
    trace=[];started=time.perf_counter();complete=True
    for index,(op,seed) in enumerate(genome):
        if time.perf_counter()>=deadline or stopped(state.name):complete=False;break
        proxy.gene=dict(index=index,operator=op,seed=seed)
        budget=min(gene_seconds,max(.01,deadline-time.perf_counter()));branch.set_prefix(branch.best)
        if op=='perturb':branch=perturb(proxy,branch,seed,directory,min(deadline,time.perf_counter()+budget))
        elif op=='bfs':followup_bfs.search(branch,min(6,budget),seed)
        elif op=='gateway':
            motor=DiverseGateway(vlereso=branch.evaluate,kromozomi=branch.best,tipat=branch.types,
                objektivat=branch.targets,tipat_objektiv=branch.target_types,max_komanda=branch.max_commands,
                sekonda=budget,max_grafe=3000,seed=seed)
            motor.parking_width=6+2*(seed%4);result=motor.kerko(max_pune=1600)
            branch.promote(result['kromozomi'],'evolution_gateway',dict(seed=seed));del motor
        elif op=='dual':dual_scaffold.search(branch,budget,seed,True,3)
        elif op=='multi_bridge':multi_bridge.search(branch,budget,seed,True,3+seed%3,2,10)
        elif op=='peel':targeted_peeling.search(branch,budget,seed,3+seed%3,4)
        else:raise RuntimeError('Unknown evolution gene: '+op)
        trace.append(dict(index=index,operator=op,seed=seed,correct=branch.correct,fitness=branch.fitness,
            commands=(len(branch.best)-1)//2,global_correct=state.correct,global_fitness=state.fitness))
        json_write(directory/'progress.json',dict(lineage=lineage,trace=trace,status='running'))
    fitness,positions=state.full(branch.best)
    if abs(fitness-branch.fitness)>1e-12 or not np.array_equal(positions,branch.positions):
        raise RuntimeError('Evolution individual failed independent official verification')
    chromosome=directory/'chromosome.npy';np.save(chromosome,branch.best,allow_pickle=False)
    np.save(directory/'final_positions.npy',positions,allow_pickle=False)
    row=dict(id=identifier,lineage=lineage,genome=genome,fitness=fitness,correct=state.count(positions),
        commands=(len(branch.best)-1)//2,chromosome=chromosome.relative_to(ROOT).as_posix(),
        chromosome_sha256=digest(chromosome),trace=trace,fully_evaluated=complete,
        seconds=time.perf_counter()-started,verified_with_official_simulator=True)
    json_write(directory/'verification.json',row)
    proxy.promote(branch.best,'individual_final',dict(fully_evaluated=complete))
    return row


def tournament(population,rng,exclude=None):
    choices=[p for p in population if p['id']!=exclude]
    if not choices:raise RuntimeError('Two distinct parents are required')
    return min(rng.sample(choices,min(3,len(choices))),key=lambda p:p['fitness'])


def search(state,seconds=1800,seed=1565001,population_size=6,generations=12,gene_seconds=20):
    if population_size<4:raise ValueError('Use a population of at least four')
    started=time.perf_counter();cpu=time.process_time();deadline=started+seconds;rng=random.Random(seed)
    run_id=uuid.uuid4().hex;directory=ROOT/'evolution'/state.name/run_id;directory.mkdir(parents=True)
    anchor=directory/'anchor.npy';np.save(anchor,state.best,allow_pickle=False)
    initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
    report=dict(method='memetic_evolutionary_recipe_search',name=state.name,seed=seed,status='running',
        initial=initial,anchor=anchor.relative_to(ROOT).as_posix(),anchor_sha256=digest(anchor),
        population_size=population_size,max_generations=generations,gene_seconds=gene_seconds,
        generations=[],evaluations=0,crossovers=0,mutated_genes=0,
        encoding='Four state-conditioned heuristic recipes; the phenotype is an official ESA command chromosome.',
        selection='Tournament of up to three; distinct parents',crossover='One point',elitism=2)
    log=ROOT/'logs'/('evolution_'+state.name+'_'+run_id+'.json');json_write(log,report)
    population=[];templates=[('bfs','gateway','dual','bfs'),('perturb','bfs','gateway','dual'),
        ('perturb','multi_bridge','gateway','bfs'),('perturb','peel','gateway','bfs')]
    def evaluate(genome,lineage):
        row=evaluate_genome(state,anchor,genome,lineage,directory,deadline,gene_seconds)
        report['evaluations']+=1;json_write(log,report);return row
    try:
        for i in range(population_size):
            if time.perf_counter()>=deadline or stopped(state.name):break
            genome=tuple((op,rng.randrange(1,2_000_000_000)) for op in templates[i%len(templates)])
            row=evaluate(genome,dict(generation=0,parents=[],origin='initial_population'))
            if row['fully_evaluated']:population.append(row)
        for generation in range(1,generations+1):
            if len(population)<2 or time.perf_counter()>=deadline or stopped(state.name):break
            population.sort(key=lambda p:p['fitness']);children=population[:2];lineages=[]
            for _ in range(population_size-2):
                if time.perf_counter()>=deadline or stopped(state.name):break
                mother=tournament(population,rng);father=tournament(population,rng,mother['id'])
                crossed,cut=crossover(tuple(mother['genome']),tuple(father['genome']),rng)
                genome,changes=mutate(crossed,rng);report['crossovers']+=1;report['mutated_genes']+=len(changes)
                lineage=dict(generation=generation,parents=[mother['id'],father['id']],
                    crossover_point=cut,mutations=changes,origin='crossover_and_mutation')
                child=evaluate(genome,lineage);lineages.append(child['id'])
                if child['fully_evaluated']:children.append(child)
            # Completed generations retain two immutable elite individuals.
            population=children
            report['generations'].append(dict(generation=generation,offspring=lineages,
                population=[p['id'] for p in population],best_population_fitness=min(p['fitness'] for p in population),
                global_correct=state.correct,global_fitness=state.fitness))
            json_write(log,report)
            print('EVOLUTION GENERATION',state.name,generation,'individuals',report['evaluations'],
                'crossovers',report['crossovers'],'GLOBAL',state.correct,state.fitness,flush=True)
        report['status']='stopped_by_request' if stopped(state.name) else 'completed'
        report['termination_reason']='stop_request' if stopped(state.name) else 'time_budget' if time.perf_counter()>=deadline else 'generation_limit' if len(report['generations'])>=generations else 'insufficient_completed_population'
    except BaseException as error:
        report.update(status='interrupted' if isinstance(error,KeyboardInterrupt) else 'failed',error=repr(error));raise
    finally:
        report.update(seconds=time.perf_counter()-started,cpu_seconds=time.process_time()-cpu,
            correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2,
            final_population=[p['id'] for p in population])
        json_write(log,report)
    print('EVOLUTION RESULT',{k:v for k,v in report.items() if k not in ('generations','final_population')},flush=True)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='JWST');p.add_argument('--seconds',type=float,default=1800)
    p.add_argument('--seed',type=int,default=1565001);p.add_argument('--population',type=int,default=6)
    p.add_argument('--generations',type=int,default=12);p.add_argument('--gene-seconds',type=float,default=20)
    a=p.parse_args();search(State(a.name),a.seconds,a.seed,a.population,a.generations,a.gene_seconds)
