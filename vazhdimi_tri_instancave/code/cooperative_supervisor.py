"""Two search islands, one global writer, verified migration at safe boundaries."""
import os,sys,time,json,uuid,subprocess,contextlib
from pathlib import Path
from datetime import datetime,timezone
from runtime import ROOT,State,json_write
import goal_excavation
from search_policy import settings
from merge_parallel_candidates import merge


def worker(seed,seconds,depth,beam):
    folder=ROOT/'continuation';token=uuid.uuid4().hex;lock=folder/'JWST.lock'
    with lock.open('x',encoding='utf-8') as f:json.dump(dict(pid=os.getpid(),token=token,name='JWST',kind='guided_worker'),f)
    report=dict(seed=seed,status='starting',started_utc=datetime.now(timezone.utc).isoformat())
    path=folder/('guided_worker_'+token+'.json')
    try:
        state=State('JWST');report.update(status='running',initial=dict(correct=state.correct,fitness=state.fitness))
        effective=settings('main',seed,seconds,depth,beam)
        report['effective_search_settings']=effective
        json_write(path,report);result=goal_excavation.search(state,effective['seconds'],seed,effective['depth'],effective['beam'],effective['ingress_guided'])
        report.update(status=result['status'],result=result);json_write(path,report)
    except BaseException as error:
        report.update(status='interrupted' if isinstance(error,KeyboardInterrupt) else 'failed',error=repr(error));json_write(path,report);raise
    finally:lock.rename(folder/('lock_record_JWST_guided_'+token+'.json'))


def supervise():
    folder=ROOT/'continuation';token=uuid.uuid4().hex;flag=folder/'STOP_JWST';global_lock=folder/'JWST.lock'
    owner=folder/'supervisor_JWST.lock'
    if (folder/'STOP_ALL').exists():raise RuntimeError('Global stop request present')
    if flag.exists():
        request=json.loads(flag.read_text(encoding='utf-8-sig'))
        if request.get('reason')!='scheduler_merge_parallel_candidates':raise RuntimeError('Stop request must be respected')
        if global_lock.exists():raise RuntimeError('Existing global writer has not yielded')
        flag.rename(folder/('scheduled_trial_record_JWST_'+token+'.json'))
    if global_lock.exists():raise RuntimeError('Existing global writer still active')
    with owner.open('x',encoding='utf-8') as f:json.dump(dict(pid=os.getpid(),token=token),f)
    out=folder/('supervisor_'+token);out.mkdir();progress=out/'progress.json'
    report=dict(status='starting',token=token,cycles=[],active=None)
    def owned():
        try:return json.loads(flag.read_text(encoding='utf-8')).get('supervisor_token')==token
        except (FileNotFoundError,json.JSONDecodeError):return False
    def external_stop():return (folder/'STOP_ALL').exists() or (flag.exists() and not owned())
    def request_yield():
        if flag.exists():return
        with flag.open('x',encoding='utf-8') as f:
            json.dump(dict(reason='cooperative_verified_migration',supervisor_token=token),f);f.flush();os.fsync(f.fileno())
    def launch(arguments,log):
        with log.open('x',encoding='utf-8',buffering=1) as stream:
            return subprocess.Popen([sys.executable,'-u',*arguments],cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,
                env=dict(os.environ,PYTHONUTF8='1',PYTHONIOENCODING='utf-8'),
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    children=[]
    try:
        print('JWST COOPERATIVE SUPERVISOR',out,flush=True)
        previous_cycles=[]
        for prior in folder.glob('supervisor_*/progress.json'):
            data=json.loads(prior.read_text(encoding='utf-8'))
            previous_cycles.extend(item['cycle'] for item in data.get('cycles',[]))
            if data.get('active'):previous_cycles.append(data['active']['cycle'])
        cycle=max(previous_cycles,default=-1)+1
        report['resume_cycle']=cycle
        while not external_stop():
            private=ROOT/'parallel_trials'/'JWST'/uuid.uuid4().hex
            main=launch([str(Path(__file__).resolve()),'--worker','--seed',str(1625000+cycle*17),
                '--seconds','900','--depth',str(5+cycle%3),'--beam',str(8+2*(cycle%2))],out/f'main_{cycle:04d}.log')
            side=launch([str(Path(__file__).resolve().parent/'parallel_ingress.py'),'--seed',str(1626000+cycle*19),'--seconds','900',
                '--depth',str(4+cycle%4),'--beam',str(6+2*(cycle%3)),'--directory',str(private)],out/f'private_{cycle:04d}.log')
            children=[main,side];active=dict(cycle=cycle,main_pid=main.pid,private_pid=side.pid,
                private_directory=private.relative_to(ROOT).as_posix(),started_utc=datetime.now(timezone.utc).isoformat())
            report.update(status='running',active=active);json_write(progress,report)
            while any(p.poll() is None for p in children):
                if external_stop():request_yield()
                candidate=private/'best.json'
                if candidate.exists() and not flag.exists():
                    proposal=json.loads(candidate.read_text(encoding='utf-8'))
                    best=json.loads((ROOT/'results'/'JWST'/'best.json').read_text(encoding='utf-8'))
                    if proposal['fitness_zyrtar']<best['fitness_zyrtar']-1e-12:
                        active['migration_requested']=True;request_yield();json_write(progress,report)
                time.sleep(1)
            active['exit_codes']=[p.returncode for p in children]
            if global_lock.exists():
                lock_data=json.loads(global_lock.read_text(encoding='utf-8'))
                if lock_data.get('pid')!=main.pid:raise RuntimeError('Unexpected global lock owner; no merge attempted')
                global_lock.rename(folder/('lock_record_JWST_worker_exit_'+uuid.uuid4().hex+'.json'))
            if external_stop():break
            if any(p.returncode for p in children):raise RuntimeError('Search child failed; logs and verified best preserved')
            with (out/'migration.log').open('a',encoding='utf-8') as stream:
                with contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):migration=merge('JWST')
            active['migration']=migration;report['cycles'].append(active)
            report['milestone_reached']=migration['after']['fitness']<=-.91
            json_write(progress,report)
            if owned():flag.rename(folder/('migration_request_record_'+uuid.uuid4().hex+'.json'))
            print('JWST COOPERATIVE BEST',migration['after'],flush=True);cycle+=1
        report['status']='stopped_by_request';json_write(progress,report)
    except BaseException as error:
        report.update(status='interrupted' if isinstance(error,KeyboardInterrupt) else 'failed',error=repr(error));json_write(progress,report);raise
    finally:
        if any(p.poll() is None for p in children):
            request_yield()
            for p in children:
                try:p.wait(timeout=120)
                except subprocess.TimeoutExpired:pass
        owner.rename(folder/('supervisor_record_'+token+'.json'))


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--worker',action='store_true');p.add_argument('--seed',type=int)
    p.add_argument('--seconds',type=float,default=900);p.add_argument('--depth',type=int,default=5);p.add_argument('--beam',type=int,default=8)
    a=p.parse_args();worker(a.seed,a.seconds,a.depth,a.beam) if a.worker else supervise()
