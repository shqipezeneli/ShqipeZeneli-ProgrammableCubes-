"""Check cached-prefix evaluation against full official replay, including late deletions."""
import numpy as np
from runtime import ROOT,State,json_write
from levizjet import levizjet_e_lejuara

records=[]
for name in ('ISS','JWST','Enterprise'):
    state=State(name)
    base=state.best.copy()
    state.set_prefix(base)
    legal=levizjet_e_lejuara(state.positions)
    candidates=[base.copy(),np.concatenate([base[:-1],np.asarray(legal[0],dtype=np.int64),[-1]]),
                np.concatenate([base[:-1],[0,0,0,5,-1]])]
    for i,k in enumerate(candidates):
        fast,p=state.evaluate(k);full,q=state.full(k)
        assert abs(fast-full)<1e-12 and np.array_equal(p,q)
        records.append(dict(name=name,case='append_'+str(i),fitness_matches=True,positions_match=True))
    commands=(len(base)-1)//2
    cut=max(0,commands-20)
    state.set_prefix(np.concatenate([base[:2*cut],[-1]]))
    for offset,length in ((0,1),(5,3)):
        begin=cut+offset
        k=np.concatenate([base[:2*begin],base[2*(begin+length):]])
        fast,p=state.evaluate(k);full,q=state.full(k)
        assert abs(fast-full)<1e-12 and np.array_equal(p,q)
        records.append(dict(name=name,case='delete_'+str(offset)+'_'+str(length),fitness_matches=True,positions_match=True))
    print('PREFIX EQUIVALENCE PASSED',name,flush=True)
json_write(ROOT/'incremental_validation.json',dict(status='passed',cases=records,count=len(records)))
