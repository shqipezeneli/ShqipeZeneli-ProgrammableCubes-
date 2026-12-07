"""Render one actual, replayed articulation-bridge improvement."""
from pathlib import Path
import json,sys
import numpy as np

def build(project):
    project=Path(project)
    sys.path.insert(0,str(project/'code'))
    sys.path.insert(0,str(project/'simulation'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from programmable_cubes_UDP import ProgrammableCubes
    from gjeometria import kubet_e_levizshme
    # This record is copied by the delivery builder from an actual verified checkpoint.
    case=json.loads((project/'reports'/'bridge_example.json').read_text(encoding='utf-8'))
    k=np.load(project/'reports'/'bridge_example_chromosome.npy',allow_pickle=False)
    initial=np.load(project/'simulation'/'data'/'Enterprise'/'Initial_Config.npy')
    cubes=ProgrammableCubes(initial)
    prefix=case['prefix_commands']
    actor=case['parametrat']['actor'];helper=case['parametrat']['helper']
    bridge=tuple(case['parametrat']['bridge'])
    commands=k[:-1].reshape(-1,2)
    for a,m in commands[:prefix]:cubes.apply_single_update_step(int(a),int(m))
    before=cubes.cube_position.copy();stages=[before]
    tracks={actor:[before[actor].copy()],helper:[before[helper].copy()]}
    saved_bridge=False
    for a,m in commands[prefix:]:
        cubes.apply_single_update_step(int(a),int(m))
        if int(a) in tracks:tracks[int(a)].append(cubes.cube_position[int(a)].copy())
        if not saved_bridge and tuple(cubes.cube_position[helper])==bridge:
            stages.append(cubes.cube_position.copy());saved_bridge=True
    stages.append(cubes.cube_position.copy())
    if len(stages)!=3:raise RuntimeError('Could not reconstruct bridge example')
    flags=[actor in kubet_e_levizshme(p) for p in stages[:2]]
    if flags != [False,True]:raise RuntimeError('Example does not demonstrate articulation release')
    fig=plt.figure(figsize=(15,5.5))
    focus=np.asarray(before[actor]);near=np.abs(before-focus).sum(axis=1)<=7
    for i,(title,p) in enumerate(zip(['1. Aktori bllokon lidhshmërinë','2. Ndihmësi vendoset në urë','3. Aktori arrin objektivin'],stages)):
        ax=fig.add_subplot(1,3,i+1,projection='3d')
        chosen=np.flatnonzero(near)
        ax.scatter(p[chosen,0],p[chosen,1],p[chosen,2],c='#64748b',marker='s',s=40,alpha=.65)
        visible={tuple(p[j]):j for j in chosen}
        for point,j in visible.items():
            for direction in ((1,0,0),(0,1,0),(0,0,1)):
                q=tuple(point[k]+direction[k] for k in range(3))
                if q in visible:
                    ax.plot([point[0],q[0]],[point[1],q[1]],[point[2],q[2]],color='#64748b',alpha=.55,lw=1)
        if i>=1:
            route=np.asarray(tracks[helper]);ax.plot(route[:,0],route[:,1],route[:,2],color='#2563eb',lw=1.8)
        if i==2:
            route=np.asarray(tracks[actor]);ax.plot(route[:,0],route[:,1],route[:,2],color='#dc2626',lw=1.8)
        ax.scatter(*p[actor],c='#dc2626',marker='s',s=140,label=f'Aktori {actor}')
        ax.scatter(*p[helper],c='#2563eb',marker='s',s=140,label=f'Ndihmësi {helper}')
        ax.scatter(*case['parametrat']['goal'],c='#0b897a',marker='*',s=180,label='Objektivi')
        ax.set_title(title,fontsize=11);ax.view_init(elev=25,azim=-55)
        ax.set_xlabel('x');ax.set_ylabel('y');ax.set_zlabel('z');ax.legend(fontsize=8,loc='upper left')
    fig.suptitle('Enterprise — shembull real i çlirimit të një pike artikulimi',fontsize=17,y=.99)
    fig.text(.03,.02,'Para urës: aktori nuk mund të hiqet. Pas urës: aktori bëhet i lëvizshëm. E gjithë sekuenca u verifikua me ESA.',fontsize=10)
    fig.tight_layout(rect=(0,.06,1,.94))
    out=project/'figures'/'final';out.mkdir(parents=True,exist_ok=True)
    fig.savefig(out/'07_shembulli_real_i_ures.png',dpi=180,bbox_inches='tight')
    fig.savefig(out/'07_shembulli_real_i_ures.svg',bbox_inches='tight');plt.close(fig)
    print('Shembulli i urës u rindërtua nga komandat reale.')

if __name__=='__main__':build(Path(__file__).resolve().parent.parent)
