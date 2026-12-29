"""Infer traces and vias, then batch the exact rank-three circuit updates."""
import json
import itertools
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix, diags, bmat
from scipy.sparse.linalg import splu
from PIL import Image

n = 576
r,c = np.divmod(np.arange(n),24)
supply = 4*((r%3==0)&(c%3==0))
load = np.column_stack([1+(7*r+11*c+r*c)%9/8,1+(13*r+5*c+3*r*c)%11/8+2*((r>=14)&(c<11))])


def mesh(layer):
    frame = np.array(Image.open(layer+'.png'))>125
    mat = np.zeros((n,n))
    for i in range(n):
        x,y = 20+40*c[i],20+40*r[i]
        for step, width in [(1,frame[y-9:y+10,x+20:x+21].sum()),
                            (24,frame[y+20:y+21,x-9:x+10].sum())]:
            if (step==1 and c[i]==23) or (step==24 and r[i]==23):
                continue
            g = [.5,1,2][np.argmin(abs(np.array([5,9,13])-width))]
            j = i+step
            mat[i,j] = mat[j,i] = -g
    return csr_matrix(mat-np.diag(mat.sum(axis=1)))


def drop(tag):
    im = np.array(Image.open(tag+'.png'),float)
    for _ in range(4):
        if im[5,5] == 60000:
            break
        im = np.rot90(im)
    pos = np.arange(20,960,40)
    d = pos[:,None]-pos
    K = np.exp(-.5*(d/17)**2)*(abs(d)<=95)
    inv = np.linalg.inv(K)
    return (inv @ ((im[np.ix_(pos,pos)]-300)/800) @ inv.T).ravel()


U = mesh('upper')+diags(supply.astype(float))
L = mesh('lower')
top,bot = [np.column_stack([drop(k+'0'),drop(k+'1')]) for k in 'ul']
g = np.array([0,.25,1])
errors = np.linalg.norm((load-L@bot)[:,:,None]-(bot-top)[:,:,None]*g,axis=1)
v = g[errors.argmin(axis=1)]
print('minimum residual margin',np.min(np.sort(errors,axis=1)[:,1]-errors.min(axis=1)))
bad = np.where(v!=1)[0]
V = diags(v)
lu = splu(bmat([[U+V,-V],[-V,L+V]],format='csc'))
rhs = np.vstack([np.zeros_like(load),load])
D = lu.solve(rhs)
B = np.eye(n)[:,bad]
B = np.vstack([-B,B])
X = lu.solve(B)
Z = B.T@X + np.diag(1/(1-v[bad]))
A = B.T@D
comb = np.array(list(itertools.combinations(range(len(bad)),3)))
small = Z[comb[:,:,None],comb[:,None,:]]
coef = np.linalg.solve(small,A[comb])
gain = np.sum(coef*A[comb],axis=(1,2))
k = int(gain.argmax())
choice = comb[k]
post = D-X[:,choice]@coef[k]
res = {"open":np.where(v==0)[0].tolist(),"weak":np.where(v==.25)[0].tolist(),
       "repair":bad[choice].tolist(),"worst":post[n:].argmax(axis=0).tolist()}
Path('answer.json').write_text(json.dumps(res))
