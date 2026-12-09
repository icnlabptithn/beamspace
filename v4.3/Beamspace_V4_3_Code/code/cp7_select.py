"""Fixed, outcome-independent 128-case sample: two rotating held-out seeds per 64 configurations."""
from publication import read,HIST,NEW,ROOT,OUT,write
import argparse
p=argparse.ArgumentParser();p.add_argument('--pilot',action='store_true');p.add_argument('--limit',type=int,default=100);a=p.parse_args()
r=read(HIST/'cp5/extended.csv');groups={}
for x in r:groups.setdefault(x['case_id'].split('-')[0],[]).append(x)
chosen=[]
for i,(k,g) in enumerate(sorted(groups.items())):
    g=sorted(g,key=lambda r:int(r['seed']));chosen.extend([g[i%50],g[(i+25)%50]])
assert len(chosen)==128 and len({r['seed'] for r in chosen})==50
if a.pilot:chosen=[chosen[i] for i in (0,46,82,126)]
write(OUT/('cp7_large_pilot.csv' if a.pilot else 'cp7_large_selection.csv'),chosen)
print('python code/extended.py --stage holdout_shared --backend clarabel --method cuts --seeds 50 --limit '+str(a.limit)+' --out runs/cp7_large '+' '.join('--case '+x['case_id'] for x in chosen))
