"""Merge a private candidate only while no other global writer owns the instance."""
import os,json,uuid
import numpy as np
from runtime import ROOT,State,json_write,digest


def merge(name='JWST'):
    folder=ROOT/'continuation';token=uuid.uuid4().hex;lock=folder/(name+'.lock')
    # Exclusive creation fails if the main worker has not yielded.
    with lock.open('x',encoding='utf-8') as f:json.dump(dict(pid=os.getpid(),token=token,name=name,kind='merge_private'),f)
    try:
        state=State(name);initial=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2)
        candidates=[]
        for p in (ROOT/'parallel_trials'/name).glob('*/best.json'):
            r=json.loads(p.read_text(encoding='utf-8'))
            if r.get('scope')!='parallel_candidate_not_global_best':raise RuntimeError('Unexpected proposal scope')
            candidates.append((r['fitness_zyrtar'],p,r))
        candidates.sort(key=lambda item:item[0]);accepted=[]
        for _,manifest,row in candidates:
            if row['fitness_zyrtar']>=state.fitness-1e-12:continue
            path=ROOT/row['chromosome']
            if not path.resolve().is_relative_to(ROOT/'parallel_trials'/name):raise RuntimeError('Candidate outside private output')
            if digest(path)!=row['chromosome_sha256']:raise RuntimeError('Private candidate hash differs')
            k=np.load(path,allow_pickle=False);fitness,positions=state.full(k)
            if abs(fitness-row['fitness_zyrtar'])>1e-12 or state.count(positions)!=row['kube_sakte']:
                raise RuntimeError('Fresh official replay differs from private candidate')
            if state.promote(k,'goal_excavation_parallel_merge',dict(private_manifest=manifest.relative_to(ROOT).as_posix(),
                    private_method=row['metoda'],private_parameters=row['parametrat'])):
                accepted.append(manifest.relative_to(ROOT).as_posix())
        result=dict(status='completed',initial=initial,accepted_private_manifests=accepted,
            after=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2))
        json_write(folder/('parallel_merge_'+name+'_'+token+'.json'),result)
        print('PRIVATE MERGE RESULT',result,flush=True);return result
    finally:lock.rename(folder/('lock_record_'+name+'_merge_'+token+'.json'))


if __name__=='__main__':merge()
