"""Audit real saved evolutionary lineage and an independent ESA phenotype replay."""
import json,hashlib
from pathlib import Path
import numpy as np
from runtime import ROOT,State,json_write


def audit(run):
    run=Path(run).resolve();rows={}
    if not run.is_relative_to(ROOT/'evolution'):raise ValueError('Expected an isolated evolution run directory')
    for p in run.glob('*/verification.json'):
        r=json.loads(p.read_text(encoding='utf-8'));rows[r['id']]=r
        chromosome=ROOT/r['chromosome']
        assert hashlib.sha256(chromosome.read_bytes()).hexdigest()==r['chromosome_sha256']
        k=np.load(chromosome,allow_pickle=False)
        assert (len(k)-1)//2==r['commands']
    bred=0
    for r in rows.values():
        lineage=r['lineage']
        if lineage['origin']!='crossover_and_mutation':continue
        mother,father=[rows[i] for i in lineage['parents']]
        cut=lineage['crossover_point'];assert 0<cut<len(mother['genome'])
        reconstructed=mother['genome'][:cut]+father['genome'][cut:]
        for mutation in lineage['mutations']:
            i=mutation['index'];assert reconstructed[i]==mutation['before']
            reconstructed[i]=mutation['after']
        assert reconstructed==r['genome'],'Saved offspring does not match its recorded parents and mutations'
        assert lineage['parents'][0]!=lineage['parents'][1]
        bred+=1
    assert bred>0,'No completed real crossover offspring available yet'
    state=State(run.parent.name)
    selected=min(rows.values(),key=lambda r:r['fitness'])
    k=np.load(ROOT/selected['chromosome'],allow_pickle=False);fitness,positions=state.full(k)
    assert abs(fitness-selected['fitness'])<1e-12 and state.count(positions)==selected['correct']
    saved=np.load((ROOT/selected['chromosome']).parent/'final_positions.npy',allow_pickle=False)
    assert np.array_equal(saved,positions)
    log=ROOT/'logs'/('evolution_'+state.name+'_'+run.name+'.json')
    phase=json.loads(log.read_text(encoding='utf-8'));previous=None
    for generation in phase['generations']:
        fitness=generation['best_population_fitness']
        if previous is not None:assert fitness<=previous+1e-12,'Elitism lost a fitter individual'
        previous=fitness
    assert phase['generations'],'Wait for at least one recorded generation before auditing elitism'
    report=dict(status='passed',run=run.relative_to(ROOT).as_posix(),individuals_checked=len(rows),
        generations_checked=len(phase['generations']),
        real_offspring_lineages_checked=bred,independent_official_replays=1,
        scope='All saved individual hashes/command lengths and real crossover/mutation lineage; one independently replayed best phenotype; generation best never worsens.')
    json_write(run/'lineage_audit.json',report);print('EVOLUTION AUDIT PASSED',report,flush=True)
    return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('run');a=p.parse_args();audit(a.run)
