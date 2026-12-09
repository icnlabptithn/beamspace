"""Print reusable targeted-run commands; historical CSV is not a checkpoint."""
import csv,argparse,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('kind',choices=['shared','gap','extreme']);p.add_argument('--root',default='historical_csv/runs');a=p.parse_args()
f=Path(a.root)/('cp4_shared_pilot' if a.kind=='shared' else 'cp5')/'extended.csv'
rows=list(csv.DictReader(f.open())); stage='shared' if a.kind=='shared' else 'holdout'; seeds=10 if stage=='shared' else 50
if a.kind=='shared': rows=[r for r in rows if r['shared_full_state']=='?' or (r['shared_ub'] and r['shared_lb']!=r['shared_ub'])]
elif a.kind=='gap': rows=[r for r in rows if r['joint_full_state']=='F' and r['joint_lb']!=r['joint_ub']]
else: rows=[r for r in rows if r['case_id']=='0063-100026']
print('# selected',len(rows)); print(f'python code/extended.py --stage {stage} --backend clarabel --method cuts --seeds {seeds} --limit {100 if stage=="shared" else 1000} --out runs/cp6_{a.kind} '+' '.join('--case '+r['case_id'] for r in rows))
