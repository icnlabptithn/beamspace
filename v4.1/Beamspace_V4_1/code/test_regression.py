"""Fast regression checks including synthetic unknown handling; no CVXPY required."""
import sqlite3
from unittest.mock import patch
import run
from extended import run_case

def database():
    db=sqlite3.connect(':memory:'); db.execute('CREATE TABLE supports(case_id TEXT,mode TEXT,backend TEXT,support TEXT,payload TEXT,PRIMARY KEY(case_id,mode,backend,support))'); return db

def test_unknown():
    data=run.generate(1000,2,2,1,'half',0,.1)
    # Oracle: one singleton is unresolved; all other singletons I; all pairs F.
    def oracle(data,S,mode,backend):
        S=tuple(S); return {'state':('F' if len(S)>=2 else '?' if S==(0,) else 'I'),'cut':None,'metrics':{}}
    with patch.object(run,'eval_support',oracle):
        r=run.solve_case(data,database(),'mock','joint','scipy','cuts',100)
        assert (r['lb'],r['ub'])==(1,2),r
    print('PASS unknown support does not raise lower bound')

def test_failure():
    data=run.generate(1002,2,3,2,'half',6,.1)
    r=run_case(data,database(),'regression','scipy','cuts',100,True)
    assert [r['results'][m]['full_state'] for m in run.MODES]==['I','F','I'],r
    assert r['penalty_interval'] is None and r['union'] is None and not r['baselines']
    assert r['shared']['full_state']=='I' and r['shared']['lb'] is None
    print('PASS failed case and shared separate-task infeasibility')
if __name__=='__main__': test_unknown(); test_failure()
