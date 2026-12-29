"""Fit the illuminated arcs in the video, then plan in position space."""
import json
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import linprog

cv2.setNumThreads(2)
cap = cv2.VideoCapture('survey.mp4')
specs = np.array([(b, a, p) for b in range(-24, 25) for a in (1, 2) for p in range(16)])
j = np.arange(32)
b, a, p = specs.T[:, :, None]
waves = 125 * (b + a * (4 - np.abs((j + p) % 16 - 8)))
targets = []
for shot in range(14):
    samples = []
    for f in j:
        ok, frame = cap.read()
        blue, green, red = cv2.split(frame)
        mask = ((blue > 170) & (green > 175) & (red < 155)).astype('float32')
        obs = []
        for depth in (16, 36, 56):
            r = round(896 / depth)
            pattern = np.zeros((2*r+9, 2*r+9), np.float32)
            cv2.circle(pattern, (r+4, r+4), r, 1, 3)
            votes = cv2.matchTemplate(mask, pattern, cv2.TM_CCORR)
            _, score, _, (u, v) = cv2.minMaxLoc(votes)
            coord = np.array([u+r+4-480, v+r+4-270]) * (1000 * depth / 896)
            obs.append(coord + [120*(f-15), 50*(abs(f-15)-8)])
        samples.append(obs)
    for trace in np.array(samples).transpose(1, 2, 0):
        idx = [np.argmin(np.median(abs(waves - z), axis=1)) for z in trace]
        targets.append(waves[idx, 8 * (len(targets)+1) % 16])
cap.release()

# Minimize peak acceleration subject to speed and centre constraints.
n = 8 * len(targets)
D = np.eye(n) - np.eye(n, k=-1)
A = D @ D
mat = np.vstack((D, -D, A, -A))
mat = np.column_stack((mat, np.repeat([0, -1], 2*n)))
rhs = np.repeat([740, 0], 2*n)
plans = []
for y in np.array(targets).T:
    bounds = [(None, None)] * n + [(0, 247)]
    for k, v in enumerate(y):
        bounds[8*k+7] = (v-190, v+190)
    res = linprog(np.eye(1, n+1, n)[0], mat, rhs, bounds=bounds)
    if not res.success:
        raise RuntimeError(res.message)
    plans.append(np.diff(np.r_[0, 0, np.rint(res.x[:-1]).astype(int)], n=2))
controls = [[2500, int(x), int(y)] for x, y in zip(*plans)]
Path('answer.json').write_text(json.dumps(dict(controls=controls)))
