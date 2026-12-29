import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import json
import itertools
import numpy as np
from PIL import Image

ROOT = "/workspace"

def read_image(name):
    with Image.open(os.path.join(ROOT, name)) as im:
        return np.asarray(im, dtype=np.float64)

dark = read_image("dark.png")
images = np.stack([
    read_image("map%02d.png" % k) - dark for k in range(12)
])

centers = 35 + 30 * np.arange(20)
offsets = np.arange(dark.shape[0])[:, None] - centers[None, :]
G = np.exp(-0.5 * (offsets / 17.4) ** 2)
G[np.abs(offsets) > 75] = 0.0

P = np.linalg.pinv(G)
estimated = (P @ images @ P.T).reshape(12, 400).T

states = np.array(list(itertools.product(
    range(12), range(12), range(5), range(5), range(2)
)), dtype=np.int64)

def contributions(rows, laser, alpha, beta, band):
    t1, t2, d1, d2, swap = rows.T
    th1 = np.deg2rad(15.0 * t1)
    th2 = np.deg2rad(15.0 * t2)
    w1 = 0.38 * (d1 - 2)
    w2 = 0.38 * (d2 - 2) + 0.13
    J = 0.27 * np.cos(th1 - th2) + 0.08j

    def power(f, angle):
        h = np.deg2rad(np.asarray(angle, dtype=np.float64))
        a = w1 - f - 1.00j
        b = w2 - f - 0.86j
        det = a * b - J * J
        x = np.cos(h - th1)
        y = 0.88 * np.cos(h - th2)
        f1 = (b * x - J * y) / det
        f2 = (a * y - J * x) / det
        return np.abs(f1) ** 2, np.abs(f2) ** 2

    u1, u2 = power(laser, alpha)
    v1, v2 = power(laser - (0.43, 0.94)[band], beta)
    m1 = u1 * v1
    m2 = u2 * v2
    A = (1.0, 0.19)[band] * np.where(swap == 0, m1, m2)
    B = (0.24, 0.91)[band] * np.where(swap == 0, m2, m1)
    return A, B

library = np.empty((len(states), 12), dtype=np.float64)
for p in range(3):
    for q in range(2):
        for b in range(2):
            k = 4 * p + 2 * q + b
            A, B = contributions(states, 0.0, 60 * p, 60 * p + 90 * q, b)
            library[:, k] = 5200.0 * (A + B)

# Propagate the absolute detector error through the separable left inverse.
tol = 1.900001
row_norm = np.sum(np.abs(P), axis=1)
bounds = tol * np.outer(row_norm, row_norm).ravel() + 1e-7

candidates = []
for i in range(400):
    diff = np.abs(library - estimated[i])
    ids = np.flatnonzero(np.all(diff <= bounds[i], axis=1))
    if ids.size == 0:
        ids = np.array([np.argmin(np.sum(diff * diff, axis=1))])
    candidates.append(ids)

def envelopes():
    lo = np.empty((400, 12))
    hi = np.empty((400, 12))
    for i, ids in enumerate(candidates):
        values = library[ids]
        lo[i] = values.min(axis=0)
        hi[i] = values.max(axis=0)
    return lo, hi

def render(coefficients, kernel):
    return kernel @ coefficients.T.reshape(12, 20, 20) @ kernel.T

# The nonnegative PSF permits rigorous interval elimination at cell centers.
Gc = G[centers]
observed_centers = images[:, centers, :][:, :, centers]
for iteration in range(30):
    unresolved = [i for i, ids in enumerate(candidates) if len(ids) > 1]
    if not unresolved:
        break
    lo, hi = envelopes()
    residual_lo = (observed_centers - render(hi, Gc)).reshape(12, 400).T
    residual_hi = (observed_centers - render(lo, Gc)).reshape(12, 400).T
    changed = False
    for i in unresolved:
        ids = candidates[i]
        lower = hi[i] + residual_lo[i] - tol
        upper = lo[i] + residual_hi[i] + tol
        vals = library[ids]
        keep = np.all((vals >= lower) & (vals <= upper), axis=1)
        if keep.any() and not keep.all():
            candidates[i] = ids[keep]
            changed = True
    if not changed:
        break

# Use every affected pixel for any remaining discrete ambiguities.
patches = []
for i in range(400):
    r, c = divmod(i, 20)
    ys = slice(max(0, centers[r] - 75), min(G.shape[0], centers[r] + 76))
    xs = slice(max(0, centers[c] - 75), min(G.shape[0], centers[c] + 76))
    patches.append((ys, xs, r, c))

for iteration in range(12):
    unresolved = [i for i, ids in enumerate(candidates) if len(ids) > 1]
    if not unresolved:
        break
    lo, hi = envelopes()
    lower_res = images - render(hi, G) - tol
    upper_res = images - render(lo, G) + tol
    changed = False
    for i in unresolved:
        ys, xs, r, c = patches[i]
        kernel = np.outer(G[ys, r], G[xs, c])
        lower = hi[i] + np.max(lower_res[:, ys, xs] / kernel, axis=(1, 2))
        upper = lo[i] + np.min(upper_res[:, ys, xs] / kernel, axis=(1, 2))
        ids = candidates[i]
        vals = library[ids]
        keep = np.all((vals >= lower - 1e-7) &
                      (vals <= upper + 1e-7), axis=1)
        if keep.any() and not keep.all():
            candidates[i] = ids[keep]
            changed = True
    if not changed:
        break

selected = np.array([
    ids[np.argmin(np.sum((library[ids] - estimated[i]) ** 2, axis=1))]
    for i, ids in enumerate(candidates)
], dtype=np.int64)

unresolved = [i for i, ids in enumerate(candidates) if len(ids) > 1]

if unresolved:
    # Minimize the joint image residual with the exact PSF Gram matrix.
    gram = np.kron(G.T @ G, G.T @ G)
    matched = (G.T @ images @ G).reshape(12, 400).T
    coeff = library[selected].copy()
    residual_projection = matched - gram @ coeff

    for iteration in range(60):
        changed = False
        order = unresolved if iteration % 2 == 0 else unresolved[::-1]
        for i in order:
            ids = candidates[i]
            delta = library[ids] - coeff[i]
            scores = (gram[i, i] * np.sum(delta * delta, axis=1)
                      - 2.0 * (delta @ residual_projection[i]))
            j = int(np.argmin(scores))
            if scores[j] < -1e-10:
                residual_projection -= gram[:, i, None] * delta[j]
                selected[i] = ids[j]
                coeff[i] = library[ids[j]]
                changed = True
        if not changed:
            break

    # Enumerate small connected ambiguity groups to remove local minima.
    remaining = set(unresolved)
    while remaining:
        seed = remaining.pop()
        component = [seed]
        pos = 0
        while pos < len(component):
            i = component[pos]
            neighbors = [j for j in remaining if gram[i, j] > 1e-12]
            remaining.difference_update(neighbors)
            component.extend(neighbors)
            pos += 1

        count = 1
        for i in component:
            count *= len(candidates[i])
            if count > 200000:
                break
        if count > 200000 or len(component) < 2:
            continue

        idx = np.array(component)
        local_gram = gram[np.ix_(idx, idx)]
        local_proj = residual_projection[idx]
        best_score = 0.0
        best_ids = selected[idx].copy()
        choices = itertools.product(*(candidates[i] for i in component))
        while True:
            batch = list(itertools.islice(choices, 1024))
            if not batch:
                break
            batch = np.asarray(batch, dtype=np.int64)
            delta = library[batch] - coeff[idx][None, :, :]
            scores = np.einsum("bij,bij->b", delta, local_gram @ delta)
            scores -= 2.0 * np.einsum("bij,ij->b", delta, local_proj)
            j = int(np.argmin(scores))
            if scores[j] < best_score:
                best_score = scores[j]
                best_ids = batch[j].copy()
        if best_score < -1e-10:
            delta = library[best_ids] - coeff[idx]
            residual_projection -= gram[:, idx] @ delta
            selected[idx] = best_ids
            coeff[idx] = library[best_ids]

    # Favor solutions consistent with the absolute error bound.
    residual = images - render(library[selected], G)
    for iteration in range(10):
        changed = False
        for i in unresolved:
            ys, xs, r, c = patches[i]
            kernel = np.outer(G[ys, r], G[xs, c])
            patch = residual[:, ys, xs]
            old = selected[i]

            def loss(z):
                excess = np.maximum(np.abs(z) - tol, 0.0)
                return np.sum(z * z) + 1e8 * np.sum(excess * excess)

            best = old
            best_loss = loss(patch)
            for candidate in candidates[i]:
                if candidate == old:
                    continue
                delta = library[candidate] - library[old]
                trial = patch - delta[:, None, None] * kernel
                score = loss(trial)
                if score < best_loss:
                    best_loss = score
                    best = candidate
            if best != old:
                patch -= (library[best] - library[old])[:, None, None] * kernel
                selected[i] = best
                changed = True
        if not changed:
            break

cells = states[selected]
betas = 5.0 * np.arange(36)[:, None]
A, B = contributions(cells, 0.62, 37.0, betas, 0)
A0 = A.sum(axis=1)
B0 = B.sum(axis=1)
objective = A0 / np.sqrt(1.0 + A0 + B0)
analyzer = int(np.argmax(objective))

with open(os.path.join(ROOT, "answer.json"), "w", encoding="utf-8") as out:
    json.dump({"cells": cells.tolist(), "analyzer": analyzer},
              out, separators=(",", ":"), allow_nan=False)