"""Independent vectorized inverse with explicit 2x2 determinants."""
from pathlib import Path
import json
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image

states = np.indices((12,12,5,5,2)).reshape(5,-1).T
u,v,d,e,sw = states.T
def cos(x):
    return np.cos(np.deg2rad(x))


def fields(f,h):
    a,b = .38*(d-2)-f-1j, .38*(e-2)+.13-f-.86j
    j = .27*cos(15*(u-v))+.08j
    x,y = cos(h-15*u), .88*cos(h-15*v)
    det = a*b-j*j
    return abs((b*x-j*y)/det)**2, abs((a*y-j*x)/det)**2


def ab(laser,alpha,beta,band):
    x,y = fields(laser,alpha)
    m,n = fields(laser-[.43,.94][band],beta)
    return np.where(sw,y*n,x*m)*[1,.19][band],np.where(sw,x*m,y*n)*[.24,.91][band]


pos = 35+30*np.arange(20)
diff = pos[:,None]-pos
K = np.exp(-.5*(diff/17.4)**2)*(abs(diff)<=75)
inv = np.linalg.inv(K)
dark = np.asarray(Image.open("dark.png"),float)
est,book = [],[]
for i in range(12):
    frame = np.asarray(Image.open(f"map{i:02}.png"),float) - dark
    est.append((inv@frame[np.ix_(pos,pos)]@inv.T/5200).ravel())
    a = 60*(i//4)
    book.append(sum(ab(0,a,a+90*((i//2)%2),i%2)))
dist,labels = cKDTree(np.array(book).T).query(np.array(est).T,k=2)
idx = labels[:,0]
scores = []
for k in range(36):
    a,b = (c[idx].sum() for c in ab(.62,37,5*k,0))
    scores.append(a/np.sqrt(1+a+b))
print('max error, nearest runner-up',max(dist[:,0]),min(dist[:,1]))
Path("answer.json").write_text(json.dumps(dict(cells=states[idx].tolist(),analyzer=int(np.argmax(scores)))))
