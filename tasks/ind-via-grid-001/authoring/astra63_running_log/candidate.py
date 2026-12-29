import os
for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

import json
import numpy as np
from PIL import Image
from scipy.linalg import cho_factor, cho_solve, block_diag

ROOT = "/workspace"
N = 576
SIDE = 24
CENTERS = 20 + 40 * np.arange(SIDE)
R, C = np.divmod(np.arange(N), SIDE)

def read_image(name):
    with Image.open(os.path.join(ROOT, name + ".png")) as im:
        return np.asarray(im)

def lateral(name):
    image = read_image(name)
    matrix = np.zeros((N, N), dtype=np.float64)
    for r in range(SIDE):
        for c in range(SIDE):
            i = SIDE * r + c
            y, x = CENTERS[r], CENTERS[c]
            for dr, dc in ((0, 1), (1, 0)):
                if r + dr >= SIDE or c + dc >= SIDE:
                    continue
                j = i + SIDE * dr + dc
                if dc:
                    line = image[y-15:y+16, x+20]
                else:
                    line = image[y+20, x-15:x+16]
                bright = line > 125
                a = b = 15
                while a > 0 and bright[a-1]:
                    a -= 1
                while b < 30 and bright[b+1]:
                    b += 1
                width = b - a + 1
                g = (0.5, 1.0, 2.0)[int(np.argmin(np.abs(np.array([5, 9, 13]) - width)))]
                matrix[i, i] += g
                matrix[j, j] += g
                matrix[i, j] -= g
                matrix[j, i] -= g
    return matrix

upper = lateral("upper")
lower = lateral("lower")
sources = np.flatnonzero((R % 3 == 0) & (C % 3 == 0))
upper[sources, sources] += 4.0

loads = np.column_stack((
    1.0 + ((7*R + 11*C + R*C) % 9) / 8.0,
    1.0 + ((13*R + 5*C + 3*R*C) % 11) / 8.0
    + 2.0 * ((R >= 14) & (C < 11))
))
rhs = np.vstack((np.zeros_like(loads), loads))

offset = np.arange(960)[:, None] - CENTERS[None, :]
kernel = np.exp(-offset.astype(np.float64)**2 / (2.0 * 17.0**2))
kernel[np.abs(offset) > 95] = 0.0
gram = kernel.T @ kernel
pinv = np.linalg.solve(gram, kernel.T)
marks = [(5, 5), (5, 954), (954, 954), (954, 5)]

def decode(name):
    raw = read_image(name)
    for k in range(4):
        oriented = np.rot90(raw, k)
        if all(int(oriented[y, x]) == 60000 + 1000*i
               for i, (y, x) in enumerate(marks)):
            break
    else:
        raise ValueError("Invalid orientation marks")
    data = (oriented.astype(np.float64) - 300.0) / 800.0
    for y, x in marks:
        data[y-2:y+3, x-2:x+3] = 0.0
    projection = pinv @ data @ pinv.T
    initial = projection.copy()
    for _ in range(9):
        corrected = initial.copy()
        for y, x in marks:
            ys = slice(y-2, y+3)
            xs = slice(x-2, x+3)
            prediction = kernel[ys] @ projection @ kernel[xs].T
            corrected += pinv[:, ys] @ prediction @ pinv[:, xs].T
        projection = corrected
    return projection.ravel()

measured_u = np.column_stack([decode("u0"), decode("u1")])
measured_l = np.column_stack([decode("l0"), decode("l1")])
measured = np.vstack((measured_u, measured_l))

delta = measured_l - measured_u
flux_u = upper @ measured_u
flux_l = loads - lower @ measured_l
values = np.array([0.0, 0.25, 1.0])
errors = np.array([
    np.sum((flux_u - g*delta)**2 + (flux_l - g*delta)**2, axis=1)
    for g in values
])
conductance = values[np.argmin(errors, axis=0)]

base = block_diag(upper, lower)
idx = np.arange(N)
incidence = np.vstack((np.eye(N), -np.eye(N)))

def factor_network(g):
    mat = base.copy()
    mat[idx, idx] += g
    mat[N+idx, N+idx] += g
    mat[idx, N+idx] -= g
    mat[N+idx, idx] -= g
    return cho_factor(mat, lower=True, overwrite_a=True, check_finite=False)

def solve_network(factor, b):
    return cho_solve(factor, b, check_finite=False)

def weighted(a):
    out = np.empty_like(a)
    for layer in range(2):
        sl = slice(layer*N, (layer+1)*N)
        for t in range(2):
            out[sl, t] = (gram @ a[sl, t].reshape(SIDE, SIDE) @ gram).ravel()
    return out

# Refine any uncertain local classifications using the full voltage fields.
for iteration in range(30):
    factor = factor_network(conductance)
    voltage = solve_network(factor, rhs)
    residual = voltage - measured
    if np.max(np.abs(residual)) < 0.00010:
        break
    response = solve_network(factor, incidence)
    resistance = response[idx, idx] - response[N+idx, idx]
    difference = voltage[:N] - voltage[N:]
    wr = weighted(residual)
    cross = np.sum((response.T @ wr) * difference, axis=1)
    norms = np.zeros(N)
    for layer in range(2):
        h = response[layer*N:(layer+1)*N].T.reshape(N, SIDE, SIDE)
        wh = (gram @ h) @ gram
        norms += np.einsum("ijk,ijk->i", h, wh)
    norms *= np.sum(difference*difference, axis=1)
    best_gain = 0.0
    best_change = None
    for g in values:
        change = g - conductance
        q = change / (1.0 + change * resistance)
        gains = 2.0*q*cross - q*q*norms
        j = int(np.argmax(gains))
        if gains[j] > best_gain:
            best_gain = float(gains[j])
            best_change = (j, g)
    if best_change is None or best_gain < 1e-12:
        break
    conductance[best_change[0]] = best_change[1]

opens = np.flatnonzero(conductance == 0.0)
weaks = np.flatnonzero(conductance == 0.25)
defects = np.flatnonzero(conductance < 1.0)
m = len(defects)

factor = factor_network(conductance)
voltage = solve_network(factor, rhs)
z = solve_network(factor, incidence[:, defects])
interaction = z[defects, :] - z[N+defects, :]
interaction = (interaction + interaction.T) * 0.5
interaction[np.diag_indices(m)] += 1.0 / (1.0 - conductance[defects])
b = voltage[defects] - voltage[N+defects]

# Woodbury reduction gives the exact two-test power saving for each triple.
best = -np.inf
best_triple = None
diag = np.diag(interaction)
for i in range(m-2):
    remaining = np.arange(i+1, m)
    a = diag[i]
    v = interaction[i, remaining]
    reduced_diag = diag[remaining] - v*v/a
    reduced_b = b[remaining] - (v/a)[:, None]*b[i]
    first_gain = np.dot(b[i], b[i])/a
    j, k = np.triu_indices(len(remaining), 1)
    off = interaction[remaining[j], remaining[k]] - v[j]*v[k]/a
    dj = reduced_diag[j]
    dk = reduced_diag[k]
    squared = np.sum(reduced_b*reduced_b, axis=1)
    products = (reduced_b[j, 0]*reduced_b[k, 0]
                + reduced_b[j, 1]*reduced_b[k, 1])
    gains = first_gain + (
        dk*squared[j] + dj*squared[k] - 2.0*off*products
    ) / (dj*dk - off*off)
    p = int(np.argmax(gains))
    peak = float(gains[p])
    tolerance = 1e-12 * max(1.0, abs(peak))
    if peak > best + tolerance:
        p = int(np.flatnonzero(gains >= peak - tolerance)[0])
        best = peak
        best_triple = [
            int(defects[i]),
            int(defects[remaining[j[p]]]),
            int(defects[remaining[k[p]]])
        ]

repaired = conductance.copy()
repaired[best_triple] = 1.0
final_voltage = solve_network(factor_network(repaired), rhs)[N:]
worst = []
for t in range(2):
    column = final_voltage[:, t]
    top = np.max(column)
    worst.append(int(np.flatnonzero(column >= top - 1e-12 * max(1.0, abs(top)))[0]))

answer = {
    "open": opens.tolist(),
    "weak": weaks.tolist(),
    "repair": best_triple,
    "worst": worst
}
with open(os.path.join(ROOT, "answer.json"), "w", encoding="utf-8") as f:
    json.dump(answer, f, separators=(",", ":"), allow_nan=False)