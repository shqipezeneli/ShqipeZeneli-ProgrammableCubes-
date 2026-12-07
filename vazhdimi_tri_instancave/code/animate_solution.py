"""Animate sampled official states of the final ISS chromosome, not the search history."""
from pathlib import Path
import io,json,hashlib
import numpy as np

def build(root,row,state):
    import matplotlib.pyplot as plt
    from PIL import Image
    from programmable_cubes_UDP import ProgrammableCubes
    root=Path(root)
    path=root/'champions'/'ISS'/'final'/'best.npy'
    k=np.load(path,allow_pickle=False);commands=k[:-1].reshape(-1,2)
    sim=ProgrammableCubes(state['initial'])
    snapshots=[(0,sim.cube_position.copy())]
    low=np.minimum(state['initial'].min(axis=0),state['targets'].min(axis=0))
    high=np.maximum(state['initial'].max(axis=0),state['targets'].max(axis=0))
    every=max(1,len(commands)//30)
    for i,(actor,move) in enumerate(commands,1):
        sim.apply_single_update_step(int(actor),int(move))
        low=np.minimum(low,sim.cube_position.min(axis=0));high=np.maximum(high,sim.cube_position.max(axis=0))
        if i%every==0 or i==len(commands):snapshots.append((i,sim.cube_position.copy()))
    if not np.array_equal(sim.cube_position,state['positions']):
        raise RuntimeError('Animation endpoint differs from saved final positions')
    setup=json.loads((root/'simulation'/'problems'/'ISS.json').read_text())
    frames=[]
    for step,p in snapshots:
        good=np.array([state['target_map'].get(tuple(q))==int(t) for q,t in zip(p,state['types'])])
        count=int(good.sum())
        fitness=-((.9*count/len(p)+.1*(1-step/setup['max_cmds']))-setup['fitness_offset'])/(1-setup['fitness_offset'])
        fig=plt.figure(figsize=(8,5.5),dpi=105)
        ax=fig.add_subplot(111,projection='3d')
        ax.scatter(state['targets'][:,0],state['targets'][:,1],state['targets'][:,2],marker='s',s=22,color='#94a3b8',alpha=.12)
        ax.scatter(p[:,0],p[:,1],p[:,2],c=np.where(good,'#2563eb','#ef6c53'),marker='s',s=44,edgecolors='white',linewidths=.25)
        ax.set_xlim(low[0]-1,high[0]+1);ax.set_ylim(low[1]-1,high[1]+1);ax.set_zlim(low[2]-1,high[2]+1)
        ax.set_box_aspect(np.maximum(high-low,1));ax.view_init(elev=25,azim=-55)
        ax.set_xlabel('x');ax.set_ylabel('y');ax.set_zlabel('z')
        ax.set_title(f'ISS — riekzekutim i zgjidhjes finale\nKomanda {step}/{len(commands)} · Kube të sakta {count}/148 · Fitness {fitness:.6f}',fontsize=12,pad=14)
        fig.text(.03,.025,'Blu: përputhje pozicion–tip. Portokalli: kube të tjera.\nGjendje të mostruara nga simulatori; jo video e procesit të kërkimit.',fontsize=9)
        fig.subplots_adjust(top=.8,bottom=.1)
        buffer=io.BytesIO();fig.savefig(buffer,format='png',dpi=105);plt.close(fig);buffer.seek(0)
        frames.append(Image.open(buffer).convert('P',palette=Image.Palette.ADAPTIVE))
    out=root/'figures'/'final'/'09_ISS_riorganizimi.gif'
    frames[0].save(out,save_all=True,append_images=frames[1:],duration=[140]*(len(frames)-1)+[1600],loop=0,disposal=2)
    report=dict(chromosome_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),commands=len(commands),
                frames=len(frames),sampled_command_indices=[i for i,p in snapshots],endpoint_matches=True,
                scope='Official replay of the final ISS chromosome; not optimization search history.')
    (root/'reports'/'animation_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('Animacioni i ISS u krijua nga gjendjet zyrtare:',out)

if __name__=='__main__':
    from final_tools import verify_all
    root=Path(__file__).resolve().parent.parent
    rows,states=verify_all(root)
    build(root,rows[0],states['ISS'])
