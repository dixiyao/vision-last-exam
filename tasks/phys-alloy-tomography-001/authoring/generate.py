"""Construct directly measured serial LAMMPS dumps, then synthesize the scans."""
from pathlib import Path
import tempfile
import subprocess
import itertools
import json
import numpy as np
from scipy.ndimage import convolve1d
from PIL import Image

root = Path(__file__).resolve().parents[1]
media = root / 'environment/assets'
rng = np.random.default_rng(908521)
q = np.indices((33,33,33)).reshape(3,-1).T-16
q = q[(q.sum(axis=1)%2==0)&(abs(q).sum(axis=1)<=24)&(abs(q).max(axis=1)<=14)&((q*q).sum(axis=1)<=264)]
x,y,z = q.T
n = len(q)
# Different L1_0 stacking directions in three crystallites.
phase = np.where(x+y>7, y, np.where(x-2*z<-7, x, z))
perfect = 1 + phase%2
target = perfect.copy()
flip = rng.random(n) < np.where((q*q).sum(axis=1)>168,.18,.038)
target[flip] = 3-target[flip]
target[rng.random(n)<.038] = 3
old = target.copy()
errors = rng.choice(n,1350,replace=False)
old[errors] = 1+(old[errors]+rng.integers(0,2,len(errors)))%3
header = f"""Faceted binary alloy

{n} atoms
3 atom types

-40 40 xlo xhi
-40 40 ylo yhi
-40 40 zlo zhi

Atoms

"""
body = ''.join(f'{i} {t} {a:.4f} {b:.4f} {c:.4f}\n' for i,(t,(a,b,c)) in enumerate(zip(old,q*1.925),1))
(media/'seed.data').write_text(header+body,newline='\n')
script = """units metal
atom_style atomic
boundary f f f
read_data seed.data
mass 1 55.845
mass 2 195.084
mass 3 1
# PATCH
group holes type 3
delete_atoms group holes compress no
write_dump all custom sites.dump id type x y z modify sort id
"""
(media/'start.in').write_text(script,newline='\n')
patch = [f"set atom {i+1} type {target[i]}" for i in errors]
with tempfile.TemporaryDirectory() as d:
    path = Path(d)
    (path/'seed.data').write_text(header+body)
    for name, edits in [('initial',[]),('target',patch)]:
        (path/'model.in').write_text(script.replace('# PATCH','\n'.join(edits)))
        subprocess.run(['lmp','-in','model.in','-screen','none'],cwd=d,check=True)
        dump = np.loadtxt(path/'sites.dump',skiprows=9)
        ids = dump[:,0].astype(int)-1
        measured = np.full(n,3)
        measured[ids] = dump[:,1]
        assert np.array_equal(measured, old if name=='initial' else target)
        assert np.allclose(dump[:,2:],q[ids]*1.925)

state = dict(zip(map(tuple,q),measured))
steps = [d for d in itertools.product([-1,0,1],repeat=3) if sum(map(abs,d))==2]
pairs, shells = [0]*3,[0]*13
for loc,t in state.items():
    count = 0
    for delta in steps:
        nb = tuple(a+b for a,b in zip(loc,delta))
        if state.get(nb,3) == 3:
            continue
        count += 1
        if t!=3 and loc<nb:
            pairs[t+state[nb]-2] += 1
    if t==3:
        shells[count] += 1
gt = dict(initial=old.tolist(),target=measured.tolist(),pairs=pairs,shells=shells)
(root/'tests/gt.json').write_text(json.dumps(gt)+'\n',newline='\n')
kernel = np.exp(-np.arange(-16,17)**2/32)
angles = [(0,0),(1,0),(0,1),(1,1),(-1,1),(2,1),(1,-2),(-2,-1),(2,-2),(3,1),(-1,3),(-3,2)]
for k,(a,b) in enumerate(angles):
    u,v = 512+9*(x-a*z),512+9*(y-b*z)
    im = np.zeros((1024,1024,3),float)
    g = 10 if k<5 else 20 if k<9 else 29
    for t,colour in [(1,[g,2,0]),(2,[0,5,g])]:
        np.add.at(im,(v[measured==t],u[measured==t]),colour)
    contrast = im[:,:,1].copy()
    for axis in [0,1]:
        contrast = convolve1d(contrast,np.exp(-np.arange(-10,11)**2/8),axis=axis)
        im = convolve1d(im,kernel,axis=axis)
    im[:,:,1] = 170*(1-np.exp(-contrast/14))
    im += 9+rng.uniform(-.85,.85,im.shape)
    print(k,im.max())
    assert im.max()<255 and u.min()>50 and v.min()>20
    im[:,24] = 255
    drift = np.clip(np.rint(8*np.sin(np.arange(1024)/65+k)+rng.normal(0,.48,1024)),-12,12).astype(int)
    im = np.stack([np.roll(row,d,axis=0) for row,d in zip(im,drift)])
    Image.fromarray(np.rint(im).astype('uint8')).save(media/f'scan{k:02}.png')
print(n, 'sites')
