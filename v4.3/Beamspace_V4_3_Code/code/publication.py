"""CP7.1/2/4/7: regenerate publication statistics, provenance and figures without a solver."""
import csv,json,hashlib,math
from pathlib import Path
import numpy as np
from run import generate
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'publication'; OUT.mkdir(exist_ok=True)
HIST=ROOT/'historical_csv/runs'; NEW=ROOT/'evidence_v421/runs'
def read(p):
    with p.open(newline='') as f: r=list(csv.DictReader(f))
    if 'case_id' in r[0]: assert len({x['case_id'] for x in r})==len(r),p
    return r
def num(r,k):
    v=r.get(k); return float(v) if v not in ('',None) else None
def write(p,rs):
    keys=list(dict.fromkeys(k for r in rs for k in r)); tmp=p.with_suffix('.tmp')
    with tmp.open('w',newline='') as f: w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rs)
    tmp.replace(p)
def dump(p,obj):p.write_text(json.dumps(obj,indent=2,allow_nan=False))
def closed(r,m):return r.get(m+'_full_state')=='F' and num(r,m+'_lb') is not None and num(r,m+'_lb')==num(r,m+'_ub')
def validate(rs):
    for r in rs:
        for m in ('comm','sense','joint','shared'):
            l,u=num(r,m+'_lb'),num(r,m+'_ub');state=r.get(m+'_full_state')
            assert state!='F' or (l is not None and u is not None and 0<l<=u<=int(r['M'])*int(r['Nt'])),(r['case_id'],m)
            assert l is None or u is None or l<=u
        if r.get('joint_full_state')=='F' and r.get('shared_full_state'):
            assert r['shared_full_state']!='I'
            if closed(r,'joint') and closed(r,'shared'):assert num(r,'shared_ub')<=num(r,'joint_ub')
def merge():
    old=read(HIST/'cp5/extended.csv'); new=read(NEW/'cp6_gap/extended.csv'); lookup={r['case_id']:r for r in new}; assert len(old)==3200 and len(new)==86
    assert set(lookup)=={r['case_id'] for r in old if r['joint_full_state']=='F' and not closed(r,'joint')}
    out=[]
    for r in old:
        r=dict(r); r['dimension_source']='V4.1';r['historical_joint_lb']=r['joint_lb'];r['historical_joint_ub']=r['joint_ub']
        if r['case_id'] in lookup:
            s=lookup[r['case_id']]
            for k in ('seed','M','Nt','U','channel','sinr_db','sensing_fraction','threshold_profile'):assert r[k]==s[k],(k,r['case_id'])
            assert math.isclose(float(r['eta']),float(s['eta']),rel_tol=1e-12)
            for m in ('comm','sense','joint'):
                assert r[m+'_full_state']==s[m+'_full_state']=='F'
                lo=max(num(r,m+'_lb'),num(s,m+'_lb'));hi=min(num(r,m+'_ub'),num(s,m+'_ub'));assert lo<=hi
                r[m+'_lb']=str(int(lo));r[m+'_ub']=str(int(hi));r['refinement_'+m+'_seconds']=s[m+'_seconds'];r['refinement_'+m+'_calls']=s[m+'_new_calls']
            r['dimension_source']='intersection_V4.1_V4.2.1';r['delta_lb']=str(int(max(0,num(r,'joint_lb')-max(num(r,'comm_ub'),num(r,'sense_ub')))));r['delta_ub']=str(int(num(r,'joint_ub')-max(num(r,'comm_lb'),num(r,'sense_lb'))))
        out.append(r)
    validate(out);write(OUT/'holdout_master.csv',out);return out

def stats(rs):
    f=[r for r in rs if r['joint_full_state']=='F']; sh=[r for r in rs if r.get('shared_full_state')=='F']; pairs=[r for r in f if r.get('shared_full_state')=='F' and closed(r,'joint') and closed(r,'shared')]
    def mean(rows,k):return float(np.mean([num(r,k) for r in rows])) if rows and all(num(r,k) is not None for r in rows) else None
    def rate(n,d):return n/d if d else None
    d=mean(pairs,'joint_ub');s=mean(pairs,'shared_ub'); dp=sum(num(r,'delta_lb') is not None and num(r,'delta_lb')>0 for r in f);sp=sum(num(r,'shared_delta_lb') is not None and num(r,'shared_delta_lb')>0 for r in sh);jc=sum(closed(r,'joint') for r in f)
    return dict(n=len(rs),joint_F=len(f),joint_I=sum(r['joint_full_state']=='I' for r in rs),joint_unknown=sum(r['joint_full_state']=='?' for r in rs),shared_F=len(sh),shared_I=sum(r.get('shared_full_state')=='I' for r in rs),shared_unknown=sum(r.get('shared_full_state')=='?' for r in rs),dedicated_feasible_rate=rate(len(f),len(rs)),shared_feasible_rate=rate(len(sh),len(rs)) if any(r.get('shared_full_state') for r in rs) else None,joint_closed=jc,joint_closed_rate=rate(jc,len(f)),penalty_closed=sum(num(r,'delta_lb')==num(r,'delta_ub') and num(r,'delta_lb') is not None for r in f),dedicated_positive=dp,dedicated_positive_rate=rate(dp,len(f)),shared_positive=sp,shared_positive_rate=rate(sp,len(sh)),shared_zero_certified=sum(num(r,'shared_delta_ub')==0 for r in sh),shared_closed=sum(closed(r,'shared') for r in sh),paired_exact_n=len(pairs),paired_dedicated_mean=d,paired_shared_mean=s,paired_mean_absolute_dimension_reduction=d-s if pairs else None,paired_relative_mean_dimension_reduction=1-s/d if pairs else None,paired_fraction_strict_improvement=rate(sum(num(r,'joint_ub')>num(r,'shared_ub') for r in pairs),len(pairs)),mean_joint_ub=mean(f,'joint_ub'),mean_joint_gap=float(np.mean([num(r,'joint_ub')-num(r,'joint_lb') for r in f])) if f else None,mean_energy=mean(f,'joint_energy_top'),mean_per_ap=mean(f,'per_ap_topk'),mean_logdet=mean(f,'logdet'))
def bootstrap(rs):
    groups={s:[r for r in rs if r['seed']==s] for s in sorted({r['seed'] for r in rs})}; keys=list(groups); rng=np.random.default_rng(430); point=stats(rs); vals={k:[] for k,v in point.items() if v is not None and ('rate' in k or 'mean' in k or 'fraction' in k)}
    for _ in range(1000):
        q=stats([r for s in rng.choice(keys,len(keys),replace=True) for r in groups[s]])
        for k in vals:
            if q[k] is not None:vals[k].append(q[k])
    return dict(n_seed=len(keys),point=point,ci95={k:np.quantile(v,[.025,.975]).tolist() if v and len(keys)>1 else None for k,v in vals.items()})
def alignment(rs):
    out=[]
    for r in rs:
        H,a,ap,P,gamma,noise,eta,_=generate(int(r['seed']),int(r['M']),int(r['Nt']),int(r['U']),r['channel'],float(r['sinr_db']),float(r['sensing_fraction']),r['threshold_profile'])
        corr=abs(H.conj()@a)**2/(np.sum(abs(H)**2,axis=1)*np.sum(abs(a)**2)); U,sv,Vh=np.linalg.svd(H.T,full_matrices=False); rank=sum(sv>1e-10*sv[0]); proj=float(np.linalg.norm(U[:,:rank].conj().T@a)**2/np.linalg.norm(a)**2)
        out.append(dict(case_id=r['case_id'],seed=r['seed'],channel=r['channel'],M=r['M'],Nt=r['Nt'],U=r['U'],sinr_db=r['sinr_db'],sensing_fraction=r['sensing_fraction'],max_alignment=float(max(corr)),mean_alignment=float(np.mean(corr)),channel_subspace_projection=proj,shared_state=r['shared_full_state'],shared_delta_lb=r.get('shared_delta_lb'),shared_delta_ub=r.get('shared_delta_ub')))
    write(OUT/'alignment.csv',out)
    rows=[r for r in out if r['shared_state']=='F']; bins=[]
    for lo,hi in zip([0,.25,.5,.75],[.25,.5,.75,1.000001]):
        v=[r for r in rows if lo<=r['channel_subspace_projection']<hi];bins.append(dict(lo=lo,hi=min(hi,1),n=len(v),positive=sum(num(r,'shared_delta_lb')>0 for r in v)))
    dump(OUT/'alignment_bins.json',bins)
def figures(paired,hold,shadow):
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size':9,'pdf.fonttype':42});fdir=ROOT/'paper/figures';fdir.mkdir(exist_ok=True)
    def save(fig,name):fig.tight_layout();fig.savefig(fdir/(name+'.pdf'),bbox_inches='tight');plt.close(fig)
    fig,ax=plt.subplots(figsize=(3.4,2.2));x=np.arange(2);w=.32
    ax.bar(x-w/2,[paired['dedicated_feasible_rate']*100,shadow['dedicated_feasible_rate']*100],w,label='Dedicated');ax.bar(x+w/2,[paired['shared_feasible_rate']*100,shadow['shared_feasible_rate']*100],w,label='Shared');ax.set_xticks(x,['Geometric','Shadowing']);ax.set_ylabel('Feasible cases (%)');ax.set_ylim(0,110);ax.legend(frameon=False);save(fig,'feasibility')
    fig,ax=plt.subplots(figsize=(3.4,2.2));v=[hold['mean_per_ap'],hold['mean_energy'],hold['mean_logdet'],hold['mean_joint_ub']];ax.bar(range(4),v);ax.set_xticks(range(4),['Per-AP','Energy','Log-det','Search']);ax.set_ylabel('Mean feasible support size');save(fig,'holdout')
    fig,ax=plt.subplots(figsize=(3.4,2.2));rows=read(NEW/'cp6_shared_v421/extended.csv');d=[int(float(r['joint_ub'])-float(r['shared_ub'])) for r in rows if closed(r,'joint') and closed(r,'shared')];ax.bar(range(max(d)+1),[d.count(i) for i in range(max(d)+1)]);ax.set_xlabel('Dedicated minus shared dimension');ax.set_ylabel('Paired cases');save(fig,'paired')
def main():
    hold=merge(); pair=read(NEW/'cp6_shared_v421/extended.csv');shadow=read(NEW/'cp6_shadowed/extended.csv');validate(pair);validate(shadow);assert len(pair)==480 and len(shadow)==240
    en=read(NEW/'cp6_enum/extended.csv'); cuts=read(HIST/'cp3_cuts/extended.csv'); by={r['case_id']:r for r in cuts};assert len(en)==len(cuts)==240
    for r in en:
        for m in ('comm','sense','joint'):
            for k in ('_full_state','_lb','_ub'):assert r[m+k]==by[r['case_id']][m+k],(r['case_id'],m+k)
    result={k:bootstrap(r) for k,r in [('holdout',hold),('paired',pair),('shadowing',shadow)]};dump(OUT/'statistics.json',result);alignment(pair);figures(*(result[k]['point'] for k in ('paired','holdout','shadowing')))
    dump(OUT/'source_hashes.json',{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(list(HIST.rglob('*.csv'))+list(NEW.rglob('*.csv')))})
    print(json.dumps({k:v['point'] for k,v in result.items()},indent=2))
if __name__=='__main__':main()
