"""Summarize completed CP7 runs; never infer missing outcomes."""
import argparse,json
from pathlib import Path
import numpy as np
from publication import read,validate,bootstrap,OUT,write
p=argparse.ArgumentParser();p.add_argument('--large');p.add_argument('--timing');a=p.parse_args()
if a.large:
    rows=read(Path(a.large));validate(rows);expected={r['case_id'] for r in read(OUT/'cp7_large_selection.csv')};ids={r['case_id'] for r in rows};assert ids<=expected
    result=bootstrap(rows);result['expected']=len(expected);result['completed']=len(ids);result['missing']=sorted(expected-ids);(OUT/'cp7_large_stats.json').write_text(json.dumps(result,indent=2));print('Large shared:',len(ids),'/',len(expected))
if a.timing:
    rows=read_timing=list(__import__('csv').DictReader(open(a.timing)));by={};
    for r in rows:
        assert (r['case_id'],r['method']) not in by;by[r['case_id'],r['method']]=r
    expected={r['case_id'] for r in __import__('csv').DictReader(open('evidence_v421/runs/cp6_baseline_timing/baseline_timing.csv'))};methods=['energy','per_ap','logdet','proposed'];assert {k[0] for k in by}<=expected
    matched=[k for k in expected if all((k,m) in by for m in methods)];report=[]
    for m in methods:
        r=[by[k,m] for k in matched];report.append(dict(method=m,matched_cases=len(r),expected=len(expected),feasible=sum(bool(x['size']) for x in r),median_seconds=float(np.median([float(x['seconds']) for x in r])) if r else None,total_calls=sum(int(x['calls']) for x in r)))
    write(OUT/'cp7_timing_summary.csv',report);print(report)
