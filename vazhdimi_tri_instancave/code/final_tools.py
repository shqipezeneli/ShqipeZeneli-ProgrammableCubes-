"""Official verification and reproducible figures for the delivery copy."""
from pathlib import Path
import os, sys, json, hashlib, csv
import numpy as np

NAMES=('ISS','JWST','Enterprise')
COLORS={'ISS':'#2563eb','JWST':'#d49b16','Enterprise':'#0b897a'}

FAMILIES=('Fillimi','Greedy','Simulated Annealing','Beam Search','BFS',
    'Një ndihmës','Dy ndihmës / hibrid','Urë me një ndihmës','Ura me disa ndihmës',
    'Urë dhe riparim sipas tipit','Zëvendësim para aktorit','Riparim i përbërë',
    'Mbështetje e dyfishtë','Disa mbështetje dhe degë','Degë alternative',
    'Bllokuesi / lirimi i fqinjëve','Gjendje të ndërmjetme','Heqje dhe riparim',
    'A* — dy kube','A* — tri kube','A* — katër kube','A* — pesë kube',
    'Heqje ciklesh / shkurtim','Rishkrim me BFS','A* — gjashtë kube','Kërkim evolucionar memetik',
    'Disa mbështetje te destinacioni','Hapja e objektivit të lirë','Tjetër')

def method_family(method):
    m=method.lower()
    if 'evolution' in m:return FAMILIES[25]
    if 'goal_excavation' in m or 'vacant_goal_excavation' in m:return FAMILIES[27]
    if 'target_corridor' in m or 'multi_target_support_corridor' in m:return FAMILIES[26]
    if m.startswith('baseline'):return FAMILIES[0]
    if m.startswith('greedy'):return FAMILIES[1]
    if m=='annealing':return FAMILIES[2]
    if m=='beam':return FAMILIES[3]
    if 'targeted_peeling' in m or 'blocker_bridge' in m:return FAMILIES[15]
    if 'destroy' in m:return FAMILIES[17]
    if 'multi_source_target' in m or 'multi_target_scaffold' in m:return FAMILIES[13]
    if m.startswith('branch_'):return FAMILIES[14]
    if m.startswith('dual_'):return FAMILIES[12]
    if m.startswith('compound_'):return FAMILIES[11]
    if 'cooperative_six' in m:return FAMILIES[24]
    if 'cooperative_five' in m:return FAMILIES[21]
    if 'cooperative_four' in m:return FAMILIES[20]
    if 'cooperative_three' in m:return FAMILIES[19]
    if 'joint_pair_astar' in m:return FAMILIES[18]
    if 'interleaved_bfs' in m:return FAMILIES[23]
    if 'prun' in m or 'cycle' in m or 'compression' in m:return FAMILIES[22]
    if 'rewrite' in m:return FAMILIES[23]
    if m.startswith('relay_bridge'):return FAMILIES[10]
    if m.startswith('paid_bridge'):return FAMILIES[9]
    if m.startswith('articulation_multi_bridge'):return FAMILIES[8]
    if m=='articulation_single_bridge':return FAMILIES[7]
    if m.startswith('escape'):return FAMILIES[16]
    if m.startswith('displacement'):return FAMILIES[5]
    if 'gateway' in m or m.startswith('hibrid'):return FAMILIES[6]
    if 'bfs' in m:return FAMILIES[4]
    return FAMILIES[-1]

def verify_all(root):
    root=Path(root).resolve()
    for p in (root/'simulation',root/'code'):
        if str(p) not in sys.path:sys.path.insert(0,str(p))
    sys.setrecursionlimit(20000)
    import programmable_cubes_UDP as esa
    rows=[];states={}
    for name in NAMES:
        m=json.loads((root/'champions'/name/'final'/'verification.json').read_text(encoding='utf-8'))
        f=root/'champions'/name/'final'/'best.npy'
        if hashlib.sha256(f.read_bytes()).hexdigest()!=m['chromosome_sha256']:
            raise RuntimeError('Hash mismatch: '+name)
        k=np.load(f,allow_pickle=False)
        old=Path.cwd()
        try:
            os.chdir(root/'simulation')
            problem=esa.programmable_cubes_UDP(name)
            n=int(problem.setup['num_cubes'])
            if (k.ndim!=1 or k.dtype.kind not in 'iu' or len(k)%2!=1 or k[-1]!=-1
                or np.any(k[:-1]<0) or np.any(k[:-1:2]>=n) or np.any(k[1:-1:2]>5)
                or (len(k)-1)//2>problem.setup['max_cmds']):
                raise RuntimeError('Invalid chromosome: '+name)
            fitness=float(problem.fitness(k)[0])
            positions=problem.final_cube_positions.copy()
        finally:os.chdir(old)
        targets={tuple(p):int(t) for p,t in zip(problem.target_cube_positions,np.asarray(problem.target_cube_types).reshape(-1))}
        types=np.asarray(problem.initial_cube_types).reshape(-1)
        count=sum(targets.get(tuple(p))==int(t) for p,t in zip(positions,types))
        commands=(len(k)-1)//2
        if count!=m['kube_sakte'] or commands!=m['komanda'] or abs(fitness-m['fitness_zyrtar'])>1e-12:
            raise RuntimeError('Official result differs: '+name)
        saved=np.load(root/'champions'/name/'final'/'final_positions.npy',allow_pickle=False)
        if not np.array_equal(saved,positions):raise RuntimeError('Final positions mismatch: '+name)
        row=dict(instanca=name,kube_sakte=int(count),kube_gjithsej=n,komanda=commands,
                 fitness_zyrtar=fitness,perqindja=100*count/n,chromosome_sha256=m['chromosome_sha256'])
        print(f"{name}: VERIFIKUAR | {count}/{n} | fitness {fitness} | {commands} komanda",flush=True)
        rows.append(row)
        states[name]=dict(positions=positions,initial=np.load(root/'simulation'/'data'/name/'Initial_Config.npy'),
                          targets=problem.target_cube_positions.copy(),types=types,target_types=np.asarray(problem.target_cube_types).reshape(-1),target_map=targets)
    return rows,states

def figures(root,rows,states):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
    root=Path(root);out=root/'figures'/'final';out.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,
                         'axes.titleweight':'bold','figure.facecolor':'white','savefig.facecolor':'white'})
    def save(fig,name,vector=True):
        fig.savefig(out/(name+'.png'),dpi=180,bbox_inches='tight')
        if vector:fig.savefig(out/(name+'.svg'),bbox_inches='tight')
        plt.close(fig)
    catalog=json.loads((root/'reports'/'experiment_catalog.json').read_text(encoding='utf-8'))
    # Full recorded progression; checkpoint durations are not summed.
    fig,axes=plt.subplots(3,2,figsize=(13,11))
    for i,name in enumerate(NAMES):
        records=[r for r in catalog if r.get('instanca')==name and r.get('koha_utc')]
        records.sort(key=lambda r:(r['koha_utc'],r.get('fitness_zyrtar',0)))
        best=1e9;curves=[]
        for r in records:
            if r['fitness_zyrtar']<best-1e-12:
                best=r['fitness_zyrtar'];curves.append(r)
        if curves:
            x=np.arange(len(curves))
            axes[i,0].step(x,[r['kube_sakte'] for r in curves],where='post',color=COLORS[name],lw=2)
            axes[i,1].step(x,[r['fitness_zyrtar'] for r in curves],where='post',color=COLORS[name],lw=2)
        axes[i,0].set_title(name+' — kube të sakta');axes[i,1].set_title(name+' — fitness')
        axes[i,0].axhline(rows[i]['kube_gjithsej'],color='#94a3b8',ls='--',lw=1)
        for ax in axes[i]:ax.set_xlabel('Përmirësime të regjistruara (jo sekonda)');ax.grid(alpha=.18)
    fig.suptitle('Ecuria e best-it në provat e dokumentuara',fontsize=18,y=1.01)
    fig.tight_layout();save(fig,'01_progresi_i_bestit')
    # Final metrics: independent scales, no invented percentage of ESA record.
    fig,axes=plt.subplots(1,3,figsize=(14,4.4))
    values=([r['perqindja'] for r in rows],[r['fitness_zyrtar'] for r in rows],[r['komanda'] for r in rows])
    for ax,vals,title in zip(axes,values,['Saktësia (%)','Fitness — më i ulët është më i mirë','Komandat']):
        bars=ax.bar(NAMES,vals,color=[COLORS[n] for n in NAMES],width=.6)
        labels=[f'{v:.2f}%' for v in vals] if title.startswith('Sakt') else [f'{v:.6f}' for v in vals] if title.startswith('Fitness') else [str(v) for v in vals]
        ax.bar_label(bars,labels=labels,padding=4);ax.set_title(title);ax.margins(y=.2);ax.grid(axis='y',alpha=.15)
    axes[0].set_ylim(0,115);fig.suptitle('Përmbledhja e tri instancave',fontsize=18,y=1.04)
    fig.tight_layout();save(fig,'02_rezultatet_perfundimtare')
    # Method outputs represent a sequential pipeline, not independent fair trials.
    phases=[(label,lambda m,label=label:method_family(m)==label) for label in FAMILIES]
    for row in rows:
        name=row['instanca'];selected=[]
        for label,predicate in phases:
            rs=[r for r in catalog if r.get('instanca')==name and predicate(r.get('analysis_method',r.get('metoda',''))) and 'checkpoint' not in r.get('metoda','')]
            if rs:selected.append((label,min(rs,key=lambda r:r['fitness_zyrtar'])))
        selected.sort(key=lambda item:(item[0]!='Fillimi',item[1].get('koha_utc','')))
        fig,axes=plt.subplots(1,3,figsize=(14,max(4.5,len(selected)*.43+1.8)),sharey=True)
        y=np.arange(len(selected));labels=[a for a,b in selected]
        for ax,key,title in zip(axes,['kube_sakte','fitness_zyrtar','komanda'],['Kube të sakta','Fitness','Komanda']):
            vals=[b[key] for a,b in selected];bars=ax.barh(y,vals,color=COLORS[name],alpha=.85,height=.65)
            ax.bar_label(bars,labels=[f'{v:.5f}' if key=='fitness_zyrtar' else str(v) for v in vals],padding=4,fontsize=9)
            ax.set_title(title);ax.set_yticks(y,labels);ax.set_ylim(len(y)-.4,-.8);ax.margins(x=.2);ax.grid(axis='x',alpha=.15)
        fig.suptitle(name+' — rezultatet e regjistruara sipas metodës',fontsize=17,y=.99)
        fig.text(.02,.015,'Metodat vazhdojnë nga gjendje të ndryshme. Kjo nuk është garë e kontrolluar me nisje dhe buxhete të barabarta.',fontsize=9,color='#475569')
        fig.tight_layout(rect=(0,.06,1,.94));save(fig,'03_'+name+'_algoritmet')
    # Scatter in command/fitness space shows the tradeoff without arbitrary combined score.
    fig,axes=plt.subplots(1,3,figsize=(14,4.5))
    for ax,row in zip(axes,rows):
        name=row['instanca'];rs=[r for r in catalog if r.get('instanca')==name]
        ax.scatter([r['komanda'] for r in rs],[r['fitness_zyrtar'] for r in rs],s=12,color=COLORS[name],alpha=.23)
        ax.scatter([row['komanda']],[row['fitness_zyrtar']],marker='*',s=220,color='#dc2626',edgecolors='white',zorder=5,label='Best i verifikuar')
        ax.set_title(name);ax.set_xlabel('Komanda');ax.set_ylabel('Fitness');ax.grid(alpha=.15);ax.legend(fontsize=8)
    fig.suptitle('Çmimi i lëvizjeve dhe cilësia e konfigurimit',fontsize=17,y=1.03);fig.tight_layout();save(fig,'04_fitness_dhe_komanda')
    # 3D lattice positions, with correct and incorrect cubes distinguished.
    for row in rows:
        name=row['instanca'];s=states[name]
        fig=plt.figure(figsize=(15,5.1))
        allpoints=np.concatenate([s['initial'],s['positions'],s['targets']]);low=allpoints.min(axis=0);high=allpoints.max(axis=0)
        for j,(title,p,t) in enumerate([('Fillimi',s['initial'],s['types']),('Zgjidhja e verifikuar',s['positions'],s['types']),('Konfigurimi i synuar',s['targets'],s['target_types'])]):
            ax=fig.add_subplot(1,3,j+1,projection='3d')
            correct=np.array([s['target_map'].get(tuple(q))==int(kind) for q,kind in zip(p,t)])
            colors=np.where(correct,COLORS[name],'#ef6c53')
            ax.scatter(p[:,0],p[:,1],p[:,2],c=colors,marker='s',s=18,edgecolors='white',linewidths=.15,alpha=.95)
            ax.set_title(title+'\n'+str(int(correct.sum()))+'/'+str(len(p))+' kube të sakta')
            ax.set_xlim(low[0]-1,high[0]+1);ax.set_ylim(low[1]-1,high[1]+1);ax.set_zlim(low[2]-1,high[2]+1)
            ax.set_box_aspect(np.maximum(high-low,1));ax.view_init(elev=24,azim=-55)
            ax.set_xlabel('x');ax.set_ylabel('y');ax.set_zlabel('z')
            for axis in (ax.xaxis,ax.yaxis,ax.zaxis):axis.set_major_locator(MaxNLocator(nbins=4,integer=True))
        fig.suptitle(name+' — fillimi, rezultati dhe objektivi',fontsize=18)
        fig.text(.03,.02,'Ngjyra e instancës: përputhje pozicion–tip. Portokalli: kube të vendosura gabim. Shenjat paraqesin qendrat e kubeve.',fontsize=9)
        fig.tight_layout(rect=(0,.05,1,.92));save(fig,'05_'+name+'_pamje_3D',False)
    # Algorithm map, rendered with standard plotting tools.
    fig,ax=plt.subplots(figsize=(14,8));ax.set_xlim(0,14);ax.set_ylim(0,8);ax.axis('off')
    boxes=[(.4,5.8,'1. Gjendja fillestare','Të dhënat zyrtare ESA'),(4.8,5.8,'2. Kërkimi fillestar','Greedy → SA → Beam'),(9.2,5.8,'3. Rrugët BFS','Lëvizje të vlefshme drejt objektivave'),
           (9.2,3.2,'4. Dalja nga bllokimi','Ndihmës, ura dhe degë të përkohshme'),(4.8,3.2,'5. Riparimi / shkurtimi','BFS, A* për 2–6 kube, cikle'),(.4,3.2,'6. Verifikimi i plotë','Simulatori nga konfigurimi fillestar'),
           (4.8,.6,'7. Përditësimi i best-it','Vetëm kur fitness-i përmirësohet'),(9.2,.6,'8. Checkpoint dhe analizë','Chromosome + hash + raport + figura')]
    for x,y,title,sub in boxes:
        ax.add_patch(FancyBboxPatch((x,y),3.9,1.3,boxstyle='round,pad=.08',facecolor='#eef4fb',edgecolor='#1f4f85',lw=1.4))
        ax.text(x+1.95,y+.86,title,ha='center',va='center',weight='bold',fontsize=11)
        ax.text(x+1.95,y+.38,sub,ha='center',va='center',fontsize=9)
    for a,b in [((4.3,6.45),(4.8,6.45)),((8.7,6.45),(9.2,6.45)),((11.15,5.8),(11.15,4.5)),((9.2,3.85),(8.7,3.85)),((4.8,3.85),(4.3,3.85)),((2.35,3.2),(6.75,1.9)),((8.7,1.25),(9.2,1.25))]:
        ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=18,color='#334155',lw=1.5))
    ax.text(.4,.8,'Pa përmirësim: mbaj best-in.\nRuaj provën në log.\nGjendja e përkohshme është e ndarë.',fontsize=9,color='#475569')
    ax.set_title('Si bashkëpunojnë algoritmet',fontsize=20,pad=20);save(fig,'06_rrjedha_e_algoritmit')
    # Contributions of accepted improvements in this local continuation only.
    baselines={r['instanca']:r for r in json.loads((root/'reports'/'baseline_verification.json').read_text(encoding='utf-8'))['results']}
    categories=[(label,lambda m,label=label:method_family(m)==label) for label in FAMILIES[4:]]
    gains=np.zeros((len(categories),3),dtype=int)
    fitness_gains=np.zeros_like(gains,dtype=float)
    for j,name in enumerate(NAMES):
        previous=baselines[name]['kube_sakte']
        previous_fitness=baselines[name]['fitness_zyrtar']
        local=[r for r in catalog if r.get('origin')=='local_20261205' and r.get('instanca')==name]
        local.sort(key=lambda r:r['koha_utc'])
        for r in local:
            if r['fitness_zyrtar']>=previous_fitness-1e-12:continue
            gain=r['kube_sakte']-previous
            fitness_gain=previous_fitness-r['fitness_zyrtar']
            previous=r['kube_sakte']
            previous_fitness=r['fitness_zyrtar']
            for i,(_,predicate) in enumerate(categories):
                if predicate(r.get('analysis_method',r['metoda'])):
                    gains[i,j]+=gain;fitness_gains[i,j]+=fitness_gain;break
        assert int(gains[:,j].sum())==rows[j]['kube_sakte']-baselines[name]['kube_sakte']
        assert abs(float(fitness_gains[:,j].sum())-(baselines[name]['fitness_zyrtar']-rows[j]['fitness_zyrtar']))<1e-10
    # Keep unsuccessful families visible with zero contribution; no fabricated gains.
    (root/'reports'/'operator_contributions.json').write_text(json.dumps(dict(
        scope='Global incumbent improvements in the local continuation; sequential, unequal starts and budgets.',
        categories=[c[0] for c in categories],instances=NAMES,correct_cube_gains=gains.tolist(),
        official_fitness_gains=fitness_gains.tolist()),ensure_ascii=False,indent=2),encoding='utf-8')
    fig,ax=plt.subplots(figsize=(10,max(6,len(categories)*.55+1.8)))
    ax.imshow(gains,cmap='Blues',aspect='auto',vmin=0,vmax=max(1,int(gains.max())))
    ax.set_xticks(range(3),NAMES);ax.set_yticks(range(len(categories)),[x[0] for x in categories])
    for i in range(len(categories)):
        for j in range(3):
            ax.text(j,i,f'{gains[i,j]:+d}',ha='center',va='center',fontsize=13,weight='bold',
                    color='white' if gains[i,j]>gains.max()*.55 else '#1e293b')
    ax.set_title('Kube shtesë nga përmirësimet e pranuara në vazhdimin lokal',fontsize=14,pad=18)
    fig.text(.02,.01,'0 kube nuk do të thotë 0 përfitim në fitness: shkurtimi mund të ulë komandat. Vlerat nuk janë provë me nisje të barabartë.',fontsize=9)
    fig.tight_layout(rect=(0,.05,1,.95));save(fig,'08_kontributi_i_operatoreve')
    fig,ax=plt.subplots(figsize=(10,max(6,len(categories)*.43+1.5)))
    ax.imshow(fitness_gains,cmap='YlGn',aspect='auto',vmin=0,vmax=max(.001,float(fitness_gains.max())))
    ax.set_xticks(range(3),NAMES);ax.set_yticks(range(len(categories)),[x[0] for x in categories])
    for i in range(len(categories)):
        for j in range(3):
            ax.text(j,i,f'{fitness_gains[i,j]:.6f}',ha='center',va='center',fontsize=9,
                color='white' if fitness_gains[i,j]>fitness_gains.max()*.6 else '#1e293b')
    ax.set_title('Ulja e fitness-it zyrtar nga përmirësimet e pranuara',pad=16)
    fig.text(.02,.01,'Përfitimi është fitness para − fitness pas. Përfshin edhe shkurtimin pa shtuar kube; nuk është benchmark me nisje të barabartë.',fontsize=8)
    fig.tight_layout(rect=(0,.05,1,.95));save(fig,'10_perfitimi_ne_fitness')
    # Recorded wall times by operator; checkpoint times are deliberately excluded.
    durations={}
    for r in catalog:
        if r.get('origin')!='local_20261205' or 'checkpoint' in r.get('metoda',''):continue
        t=r.get('elapsed_seconds')
        if isinstance(t,(int,float)):durations.setdefault(r.get('metoda',''),[]).append(t)
    # elapsed_seconds on a best is cumulative: do not present it as operator runtime.
    (out/'README.txt').write_text('Figurat gjenerohen nga experiment_catalog.json dhe zgjidhjet e rivlerësuara.\n'
        'Koha kumulative e checkpoint-eve nuk përdoret si kohë e pavarur algoritmi.\n'
        'Nuk pretendohet krahasim me buxhet të barabartë ose optimalitet global.\n',encoding='utf-8')
    print('Figurat u ruajtën te:',out)
    if (root/'reports'/'bridge_example.json').exists():
        from bridge_case import build
        build(root)
    from animate_solution import build as animate
    animate(root,rows[0],states['ISS'])
    return out

if __name__=='__main__':
    root=Path(__file__).resolve().parent.parent
    rows,states=verify_all(root)
    figures(root,rows,states)
