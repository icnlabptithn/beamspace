import numpy as np
from shared_search import search
N=16;data=(np.ones((1,N),complex),np.ones(N,complex),np.repeat([0,1],8),np.ones(2)/2)
C={'lb':1,'support':[0]};S={'lb':1,'support':[1]};J={'support':[0,1,2]}
def q(s,m):return {'state':'F' if {0,1}.issubset(s) else 'I'}
r=search(data,q,C,S,J,50);assert r['full_state']=='F' and r['lb']<=2==r['ub']
def unknown(s,m):return {'state':'F' if {0,1}.issubset(s) else '?'}
r=search(data,unknown,C,S,J,10);assert r['lb']<=2==r['ub'] and r['unknown']>0
print('PASS CP7: bounded search and unknown lower-bound safety')
