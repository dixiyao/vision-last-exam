"""Undo line drift, solve column counts, force discrete site labels, audit bonds."""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

data = np.loadtxt(Path("seed.data").read_text().split("Atoms")[-1].strip().splitlines())
old = data[:, 1].astype(int)
xyz = np.rint(data[:, 2:] / 1.925).astype(int)
x, y, z = xyz.T
rules = []
angles = [(0,0),(1,0),(0,1),(1,1),(-1,1),(2,1),(1,-2),(-2,-1),(2,-2),(3,1),(-1,3),(-3,2)]


def inverse(n):
    return np.linalg.inv(np.eye(n) + np.exp(-81/32) * (np.eye(n,k=1) + np.eye(n,k=-1)))


for k, (a, b) in enumerate(angles):
    img = np.asarray(Image.open(f"scan{k:02}.png"))
    dx = img[:, 12:37, 0].argmax(axis=1) - 12
    u, v = x-a*z, y-b*z
    cols = 512 + 9*np.arange(u.min(), u.max()+1)
    rows = 512 + 9*np.arange(v.min(), v.max()+1)
    samples = img[rows[:, None], cols[None, :] + dx[rows, None]].astype(float)
    idx = (v-v.min()) * len(cols) + u-u.min()
    gain = 10 if k<5 else 20 if k<9 else 29
    counts = [np.rint(inverse(len(rows)) @ ((samples[:,:,c]-9)/gain) @ inverse(len(cols)))
              .astype(int).ravel() for c in (0,2)]
    counts.append(np.bincount(idx,minlength=counts[0].size) - counts[0] - counts[1])
    rules.append((idx, np.array(counts)))

possible = np.ones((3,len(old)), bool)
while np.any(possible.sum(axis=0) > 1):
    before = possible.sum()
    for idx, counts in rules:
        for c, goal in enumerate(counts):
            fixed = possible[c] & (possible.sum(axis=0)==1)
            free = possible[c] & ~fixed
            needed = goal - np.bincount(idx[fixed], minlength=len(goal))
            left = np.bincount(idx[free], minlength=len(goal))
            assert np.all((0 <= needed) & (needed <= left))
            possible[c,free & (needed[idx]==0)] = False
            forced = free & (left[idx] == needed[idx])
            possible[:,forced] = False
            possible[c,forced] = True
    assert possible.sum() < before, 'insufficient constraints'
    assert possible.any(axis=0).all()
state = possible.argmax(axis=0)+1
for idx, counts in rules:
    for c, goal in enumerate(counts):
        assert np.array_equal(np.bincount(idx[state==c+1], minlength=len(goal)),goal)
patch = [f"set atom {i+1} type {state[i]}" for i in np.where(state!=old)[0]]
i,j = cKDTree(xyz).query_pairs(1.5,output_type='ndarray').T
bond = (state[i]!=3) & (state[j]!=3)
pairs = np.bincount((state[i]+state[j])[bond]-2,minlength=3)
degree = np.bincount(np.r_[i[state[j]!=3],j[state[i]!=3]],minlength=len(old))
shells = np.bincount(degree[state==3],minlength=13)
Path("answer.json").write_text(json.dumps(dict(patch=patch,pairs=pairs.tolist(),shells=shells.tolist())))
