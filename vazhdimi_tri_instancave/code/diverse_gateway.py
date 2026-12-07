"""Extend the existing gateway operator to explore different jobs, not just parking points."""
import inspect, textwrap, time, random
import numpy as np
from runtime import ROOT, State, json_write
from gateway import Gateway, KufiriKerkimit
from gjeometria import kubet_e_levizshme
from bfs_routes import gjej_rrugen
from continuous_search import wide_gateway_class

def diverse_class():
    # Derive the existing method in memory; do not edit its source file.
    source=textwrap.dedent(inspect.getsource(Gateway.kerko))
    old='punet = sorted(set(punet))'
    if source.count(old)!=1:
        raise RuntimeError('Unexpected gateway implementation')
    source=source.replace(old,'punet = sorted(set(punet))\n    self.rng.shuffle(punet)')
    source=source.replace('aktoret[:6]','aktoret[:12]')
    namespace=dict(np=np,KufiriKerkimit=KufiriKerkimit,kubet_e_levizshme=kubet_e_levizshme,gjej_rrugen=gjej_rrugen)
    exec(compile(source,__file__,'exec'),namespace)
    class DiverseGateway(wide_gateway_class()):
        kerko=namespace['kerko']
    return DiverseGateway

DiverseGateway=diverse_class()

def search(state,seconds=180,seed=331001):
    start=time.perf_counter();deadline=start+seconds;attempts=[]
    while time.perf_counter()<deadline:
        index=len(attempts)
        state.set_prefix(state.best)
        motor=DiverseGateway(vlereso=state.evaluate,kromozomi=state.best,tipat=state.types,objektivat=state.targets,
                             tipat_objektiv=state.target_types,max_komanda=state.max_commands,
                             sekonda=min(30,deadline-time.perf_counter()),max_grafe=4000,seed=seed+index)
        motor.parking_width=6+2*(index%4)
        t=time.perf_counter();r=motor.kerko(max_pune=2000)
        improved=state.promote(r['kromozomi'],'diverse_gateway',dict(seed=seed+index,parking_width=motor.parking_width,
                      max_pune=2000,grafe_bfs=r['grafe_bfs'],pune_provuara=r['pune_provuara']))
        attempts.append(dict(seed=seed+index,improved=improved,graphs=r['grafe_bfs'],jobs=r['pune_provuara'],
                             evaluations=r['vleresime'],seconds=time.perf_counter()-t,reason=r['arsyeja_ndalimit']))
        print('DIVERSE GATEWAY',state.name,attempts[-1],flush=True)
        json_write(ROOT/'logs'/('diverse_gateway_'+state.name+'_'+str(seed)+'.json'),dict(attempts=attempts,elapsed=time.perf_counter()-start))
        del motor

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--name',default='Enterprise');p.add_argument('--seconds',type=float,default=180);p.add_argument('--seed',type=int,default=331001)
    a=p.parse_args();s=State(a.name);search(s,a.seconds,a.seed)
