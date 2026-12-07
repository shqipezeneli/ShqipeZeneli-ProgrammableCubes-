"""Resume successive isolated experiments until interrupted or explicitly stopped.

One worker per instance. Full operator output goes to a file so an unread
console pipe cannot block checkpointing. No figures or Git operations run here.
"""
import os,time,uuid,json,contextlib
from datetime import datetime,timezone
from runtime import ROOT,State,json_write
import dual_scaffold,multi_bridge,compound_bridge,followup_bfs
import cooperative_astar,pair_astar,typed_cycles,suffix_pruning,rewrite_routes
import multi_target_scaffold,targeted_peeling,elite_branch_repair


def plan(name,round_index):
    if name=='ISS':
        group=4+(round_index%3)
        return [
            ('three_cube_astar',lambda s,t,r:cooperative_astar.search(s,t,r,True,3,8+4*(round_index%3),3,12000,1000),360),
            ({4:'four_cube_astar',5:'five_cube_astar',6:'six_cube_astar'}[group],
             lambda s,t,r:cooperative_astar.search(s,t,r,True,group,(12 if group==4 else 8)+4*(round_index%3),4,24000 if group==6 else 16000,1000),420),
            ('pair_astar',lambda s,t,r:pair_astar.search(s,t,r,5,20000,1000),240),
            ('typed_cycles',typed_cycles.search,120),
            ('route_rewrite',lambda s,t,r:rewrite_routes.search(s,t,r,s.max_commands),180)]
    macro_width=4 if round_index%4==3 else 3
    min_source=3 if macro_width==4 else 2
    bridge_width=3+(round_index%3)
    min_bridge=4 if bridge_width==5 else (3 if round_index%4>=2 else 2)
    if round_index%5==4:
        alternate_name='elite_alternative_state_repair'
        alternate=lambda s,t,r:elite_branch_repair.search(s,t,r,4)
        alternate_budget=480
    elif round_index%2:
        alternate_name='multi_target_scaffold'
        alternate=lambda s,t,r:multi_target_scaffold.search(s,t,r,macro_width,min_source)
        alternate_budget=360
    else:
        alternate_name='compound_bridge'
        alternate=lambda s,t,r:compound_bridge.search(s,t,r,True,24)
        alternate_budget=240
    return [
        ('targeted_blocker_peeling' if round_index%3==0 else 'dual_scaffold',
         (lambda s,t,r:targeted_peeling.search(s,t,r,3+(round_index%2),4)) if round_index%3==0 else
         lambda s,t,r:dual_scaffold.search(s,t,r,True,3),600 if name=='JWST' else 720),
        ('direct_bfs',followup_bfs.search,45),
        ('multi_bridge_gateway',lambda s,t,r:multi_bridge.search(s,t,r,True,bridge_width,min_bridge,30),360),
        ('direct_bfs',followup_bfs.search,45),
        (alternate_name,alternate,alternate_budget),
        ('direct_bfs',followup_bfs.search,30),
        ('cooperative_astar',lambda s,t,r:cooperative_astar.search(s,t,r,True,3+(round_index%2),8,3,12000,600),300)]


def run(name,rounds=0):
    folder=ROOT/'continuation';folder.mkdir(exist_ok=True)
    lock=folder/(name+'.lock')
    token=uuid.uuid4().hex
    with lock.open('x',encoding='utf-8') as stream:json.dump(dict(pid=os.getpid(),token=token,name=name),stream)
    progress=folder/('state_'+name+'.json');status=None;state=None;active=None
    log_path=folder/('stdout_'+name+'_'+token+'.log')
    try:
        if progress.exists():
            status=json.loads(progress.read_text(encoding='utf-8'))
            if status.get('plan_version')!=1:raise RuntimeError('Unexpected continuation plan version')
            if status.get('active'):
                interrupted=dict(status['active'],status='interrupted_before_resume',
                    recovery='Verified best retained; unfinished frontier discarded; resume at reserved next_step.')
                if not any(h.get('step')==interrupted['step'] for h in status['history']):
                    status['history'].append(interrupted)
                status['active']=None
        else:status=dict(plan_version=1,name=name,next_step=0,history=[])
        with log_path.open('x',encoding='utf-8',buffering=1) as logfile:
            with contextlib.redirect_stdout(logfile),contextlib.redirect_stderr(logfile):state=State(name)
            print('WORKER START',name,state.correct,state.fitness,'log',log_path.name,flush=True)
            initial_step=status['next_step'];length=len(plan(name,0))
            while rounds==0 or status['next_step']-initial_step<rounds*length:
                if (folder/('STOP_'+name)).exists() or (folder/'STOP_ALL').exists():
                    status['status']='stopped_by_request';break
                step=status['next_step'];round_index,index=divmod(step,length)
                method,function,budget=plan(name,round_index)[index]
                seed=2000000+{'ISS':0,'JWST':100000,'Enterprise':200000}[name]+step*100
                active=dict(step=step,round=round_index,method=method,seed=seed,budget_seconds=budget,
                    started_utc=datetime.now(timezone.utc).isoformat(),budget_clock='wall',
                    before=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2))
                status.update(status='running',next_step=step+1,active=active,
                    source_snapshot=state.source_snapshot.relative_to(ROOT).as_posix(),stdout=log_path.relative_to(ROOT).as_posix())
                json_write(progress,status);started=time.perf_counter();cpu_started=time.process_time()
                print('PHASE START',name,step,method,seed,flush=True)
                try:
                    with contextlib.redirect_stdout(logfile),contextlib.redirect_stderr(logfile):
                        result=function(state,budget,seed)
                    active.update(status='completed',seconds=time.perf_counter()-started,cpu_seconds=time.process_time()-cpu_started,
                        after=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2))
                except KeyboardInterrupt:
                    active.update(status='interrupted',seconds=time.perf_counter()-started,cpu_seconds=time.process_time()-cpu_started,
                        after=dict(correct=state.correct,fitness=state.fitness,commands=(len(state.best)-1)//2))
                    status['history'].append(active);status['status']='interrupted';json_write(progress,status)
                    print('WORKER INTERRUPTED',name,state.correct,state.fitness,flush=True);return
                status['history'].append(active);status['active']=None;status['status']='between_phases'
                json_write(progress,status)
                print('PHASE END',name,step,state.correct,state.fitness,(len(state.best)-1)//2,flush=True)
                if name=='ISS' and (ROOT/'save_working_notebook.py').is_file():
                    with contextlib.redirect_stdout(logfile),contextlib.redirect_stderr(logfile):
                        from save_working_notebook import save
                        save()
            if status.get('status')=='between_phases':status['status']='completed_requested_rounds'
            json_write(progress,status)
    except BaseException as error:
        if status is not None:
            status.update(status='failed' if not isinstance(error,KeyboardInterrupt) else 'interrupted',error=repr(error))
            json_write(progress,status)
        raise
    finally:
        # Preserve the lock record while allowing a later deliberate resume.
        lock.rename(folder/('lock_record_'+name+'_'+token+'.json'))


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',choices=('ISS','JWST','Enterprise'),required=True)
    p.add_argument('--rounds',type=int,default=0,help='0 continues until interrupted or a STOP file is present')
    a=p.parse_args();run(a.name,a.rounds)
