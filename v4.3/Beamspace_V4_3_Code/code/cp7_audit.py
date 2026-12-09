"""Audit source DB(s), not CSV substitutes; does not certify MILP solver arithmetic."""
import argparse,json,sqlite3,hashlib
from pathlib import Path
from audit import audit
p=argparse.ArgumentParser();p.add_argument('folders',nargs='+');p.add_argument('--out',default='publication/certificate_audit.json');a=p.parse_args();results=[]
for folder in a.folders:
    f=Path(folder);mf=f/'manifest.json';dbfile=f/'checkpoint.sqlite'
    if not mf.is_file() or not dbfile.is_file():results.append(dict(folder=folder,state='missing_source'));continue
    cfg=json.loads(mf.read_text());sig=cfg.pop('signature',None);assert sig==hashlib.sha256(json.dumps(cfg,sort_keys=True).encode()).hexdigest(),'manifest signature mismatch'
    with sqlite3.connect(f'file:{dbfile.resolve().as_posix()}?mode=ro',uri=True) as db:
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok';cases=list(db.execute('SELECT case_id,payload FROM cases'));support_count=db.execute('SELECT count(*) FROM supports').fetchone()[0]
        for key,payload in cases:
            r=json.loads(payload);tasks=dict(r['results']);
            if r.get('shared'):tasks['shared']=r['shared']
            for mode,v in tasks.items():
                if v.get('full_state')!='F':continue
                assert v['support'] is not None and len(v['support'])==v['ub'],(key,mode)
                ss=','.join(map(str,sorted(v['support'])));row=db.execute('SELECT payload FROM supports WHERE case_id=? AND mode=? AND support=? AND backend=?',(key,mode,ss,cfg['backend'])).fetchone();assert row and json.loads(row[0])['state']=='F',(key,mode,'missing witness')
    result=audit(f);results.append(dict(folder=folder,state='witness_audit_pass',cases=len(cases),supports=support_count,**result))
Path(a.out).parent.mkdir(parents=True,exist_ok=True);Path(a.out).write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
if any(r['state']!='witness_audit_pass' for r in results):raise SystemExit(2)
