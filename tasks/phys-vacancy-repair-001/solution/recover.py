"""Recover line sums by separable deconvolution and prove uniqueness by propagation."""
from pathlib import Path
import json
import re
import numpy as np
from PIL import Image

z, y, x = (s.ravel() - 11.5 for s in np.indices((24, 24, 24)))
constraints = []
for j, (a, b) in enumerate([(0, 0), (1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1)]):
    im = np.asarray(Image.open(f'view{j}.png'), float)
    u, v = (256 + 10*(x-a*z)).astype(int), (256 + 10*(y-b*z)).astype(int)
    cols, ci = np.unique(u, return_inverse=True)
    rows, ri = np.unique(v, return_inverse=True)
    def inverse(n):
        return np.linalg.inv(np.eye(n) + np.exp(-100/32) *
                             (np.eye(n, k=1) + np.eye(n, k=-1)))
    obs = (im[np.ix_(rows, cols)] - 12) / 8
    counts = np.rint(inverse(len(rows)) @ obs @ inverse(len(cols))).astype(int).ravel()
    constraints.append((ri * len(cols) + ci, counts))

state = np.full(len(x), -1)
while np.any(state < 0):
    before = (state < 0).sum()
    for idx, counts in constraints:
        free = state < 0
        residual = counts - np.bincount(idx[state == 1], minlength=len(counts))
        left = np.bincount(idx[free], minlength=len(counts))
        assert np.all((residual >= 0) & (residual <= left))
        state[free & (residual[idx] == 0)] = 0
        state[free & (residual[idx] == left[idx])] = 1
    assert (state < 0).sum() < before, 'unresolved sites'
for idx, counts in constraints:
    assert np.array_equal(np.bincount(idx[state == 1], minlength=len(counts)), counts)
target = set((np.where(state == 0)[0]+1).tolist())
start = set(map(int, re.findall(r'set atom ([0-9]+) type 2', Path('start.in').read_text())))
patch = [f'set atom {i} type {2 if i in target else 1}' for i in sorted(target ^ start)]
Path('answer.json').write_text(json.dumps(dict(patch=patch)))
