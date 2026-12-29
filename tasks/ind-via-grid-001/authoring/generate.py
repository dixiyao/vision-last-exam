"""Synthesize metal topography and solve the manufactured network independently."""
import json
import itertools
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import spsolve

root = Path(__file__).resolve().parents[1]
assets = root/'environment/assets'
rng = np.random.default_rng(581929)
N = 576
G = np.zeros((2*N,2*N))
loads = np.zeros((2*N,2))
Y,X = np.indices((960,960))


def connect(i,j,g):
    G[i,i] += g
    G[j,j] += g
    G[i,j] -= g
    G[j,i] -= g


for plane,name in enumerate(['upper','lower']):
    metal = np.zeros((960,960),bool)
    cross = []
    for i in range(N):
        r,c = divmod(i,24)
        x,y = 20+40*c,20+40*r
        if plane==0 and r%3==0 and c%3==0:
            G[i,i] += 4
        if plane==1:
            loads[N+i] = [1+((7*r+11*c+r*c)%9)/8,
                          1+((13*r+5*c+3*r*c)%11)/8+2*(r>=14 and c<11)]
        for step in [1,24]:
            if (step==1 and c==23) or (step==24 and r==23):
                continue
            idx = int(rng.integers(3))
            w = [5,9,13][idx]
            connect(i+N*plane,i+N*plane+step,[.5,1,2][idx])
            buf = metal if step==1 else metal.T
            u,v = (x,y) if step==1 else (y,x)
            for a in range(40):
                rough = int(rng.choice([-1,0,1],p=[.12,.76,.12])) if a!=20 else 0
                buf[v-w//2:v+w//2+1+rough,u+a] = True
            cross.append((step,u+20,v,w))
        metal[y-8:y+9,x-8:x+9] = True
    # Directional edge relief, slowly drifting gain and detector granularity.
    h = gaussian_filter(metal.astype(float),.85)
    shade = 35+165*h+44*(h-np.roll(h,2,axis=1))
    shade += 10*np.sin(.015*X+.009*Y+plane)+rng.normal(0,6,h.shape)
    frame = np.clip(np.rint(shade),0,255).astype('uint8')
    for step,u,v,w in cross:
        mask = (frame if step==1 else frame.T)[v-9:v+10,u]>125
        assert abs(int(mask.sum())-w)<=1 and mask[9]
    Image.fromarray(frame).save(assets/(name+'.png'))

bad = np.sort(rng.choice(N,54,replace=False))
weights = np.ones(N)
weights[bad] = rng.permutation([0.]*24+[.25]*30)
for i,g in enumerate(weights):
    connect(i,i+N,g)
A = csc_matrix(G)
drops = spsolve(A,loads)
assert np.allclose(G@drops,loads)
pos = 20+40*np.arange(24)
d = np.arange(960)[:,None]-pos
spread = np.exp(-d*d/(2*17**2))*(abs(d)<=95)
for t in range(2):
    for k,tag in enumerate('ul'):
        values = drops[k*N:(k+1)*N,t].reshape(24,24)
        view = 300+800*spread@values@spread.T+rng.uniform(-.2,.2,(960,960))
        assert view.max()<60000
        for j,(x,y) in enumerate([(5,5),(954,5),(954,954),(5,954)]):
            view[y-2:y+3,x-2:x+3] = 60000+j*1000
        pic = np.rot90(np.rint(view).astype(np.uint16),rng.integers(4))
        Image.fromarray(pic).save(assets/f'{tag}{t}.png')
print('minimum interplane signal',np.linalg.norm(drops[N:]-drops[:N],axis=1).min())

# Eliminate the rest of the network. Check the top two designs again by
# full independent refactorization of their modified nodal matrices.
P = np.zeros((2*N,len(bad)))
P[bad,np.arange(len(bad))] = 1
P[bad+N,np.arange(len(bad))] = -1
resistance = P.T@spsolve(A,P)
delta = P.T@drops
rank = []
for triple in itertools.combinations(range(len(bad)),3):
    h = list(triple)
    K = resistance[np.ix_(h,h)] + np.diag(1/(1-weights[bad[h]]))
    power = (delta[h]*np.linalg.solve(K,delta[h])).sum()
    rank.append((-power,bad[h].tolist()))
rank.sort()
losses = []
for saving,choice in rank[:2]:
    matrix = G.copy()
    for i in choice:
        k = i+N
        g = 1-weights[i]
        matrix[i,i] += g
        matrix[k,k] += g
        matrix[k,i] -= g
        matrix[i,k] -= g
    new = spsolve(csc_matrix(matrix),loads)
    loss = (new*loads).sum()
    assert abs(loss-(drops*loads).sum()-saving)<1e-7
    if not losses:
        worst = new[N:].argmax(axis=0)
        print('worst pad margins',np.diff(np.sort(new[N:],axis=0)[-2:],axis=0))
    losses.append(loss)
print('objective gap',losses[1]-losses[0])
gt = {'open':np.where(weights==0)[0].tolist(),'weak':np.where(weights==.25)[0].tolist(),
      'repair':rank[0][1],'worst':worst.tolist()}
(root/'tests/gt.json').write_text(json.dumps(gt)+'\n',newline='\n')
