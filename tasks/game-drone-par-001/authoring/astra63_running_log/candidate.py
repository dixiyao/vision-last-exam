import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import cv2
import numpy as np
import json
import time
from scipy import sparse
from scipy.optimize import linprog

started = time.monotonic()
cv2.setNumThreads(1)

params = np.array([(b, a, p) for b in range(-24, 25)
                   for a in (1, 2) for p in range(16)], dtype=np.int32)
phase = np.arange(16)
wave = 4 - np.abs((phase[None, :] + params[:, 2:3]) % 16 - 8)
seq = params[:, 0:1] + params[:, 1:2] * wave
idxseq = (seq + 32).astype(np.int32)
values = np.arange(-32, 33) * 125
js = np.arange(32)
ox = 120 * (js - 15)
oy = 50 * (np.abs(js - 15) - 8)

def make_kernel(r):
    d = r + 6
    yy, xx = np.mgrid[-d:d+1, -d:d+1]
    dist = np.abs(np.hypot(xx, yy) - r)
    core = np.clip(3.15 - dist, 0, 1)
    return core.astype(np.float32), d

geometry = []
for depth in (16, 36, 56):
    f = 896.0 / (1000 * depth)
    cx = np.rint(480 + f * (values[None, :] - ox[:, None])).astype(np.int32)
    cy = np.rint(270 + f * (values[None, :] - oy[:, None])).astype(np.int32)
    radius = round(896 / depth)
    kernel, pad = make_kernel(radius)
    geometry.append((cx, cy, radius, kernel, pad))

def detect(frames, layer, previous):
    cx, cy, radius, kernel, pad = geometry[layer]
    scores = np.zeros((16, 65, 65), dtype=np.float32)
    for j in range(32):
        x0, x1 = int(cx[j, 0]), int(cx[j, -1])
        y0, y1 = int(cy[j, 0]), int(cy[j, -1])
        left, right = x0 - pad, x1 + pad + 1
        top, bottom = y0 - pad, y1 + pad + 1
        im = frames[j][max(0, top):min(540, bottom),
                       max(0, left):min(960, right)].copy()
        if top < 0 or bottom > 540 or left < 0 or right > 960:
            im = cv2.copyMakeBorder(im, max(0, -top), max(0, bottom - 540),
                                    max(0, -left), max(0, right - 960),
                                    cv2.BORDER_CONSTANT, value=0.0)
        for px, py, pr in previous:
            cv2.circle(im, (int(px[j]) - left, int(py[j]) - top),
                       pr, 0.0, 12, cv2.LINE_8)
        match = cv2.matchTemplate(im, kernel, cv2.TM_CCORR)
        scores[j % 16] += match[np.ix_(cy[j] - y0, cx[j] - x0)]
    n = len(params)
    total = np.zeros((n, n), dtype=np.float32)
    for t in range(16):
        ii = idxseq[:, t]
        total += scores[t][ii[:, None], ii[None, :]]
    iy, ix = np.unravel_index(np.argmax(total), total.shape)
    xseq = seq[ix].copy()
    yseq = seq[iy].copy()
    px = cx[js, xseq[js % 16] + 32]
    py = cy[js, yseq[js % 16] + 32]
    return np.stack((xseq, yseq), axis=1) * 125, (px, py, radius)

cap = cv2.VideoCapture("/workspace/survey.mp4")
gates = []
for shot in range(14):
    frames = []
    for j in range(32):
        ok, im = cap.read()
        if not ok:
            raise RuntimeError("Incomplete survey")
        b, g, r = cv2.split(im)
        cyan = cv2.subtract(cv2.min(g, b), r)
        orange = cv2.subtract(r, b)
        chroma = cv2.max(cyan, orange).astype(np.float32)
        signal = np.clip((chroma - 43.0) / 110.0, 0.0, 1.0) - 0.5
        frames.append(signal)
    prev = []
    for layer in range(3):
        gate, ring = detect(frames, layer, prev)
        gates.append(gate)
        prev.append(ring)
cap.release()
gates = np.asarray(gates, dtype=np.float64)
G = len(gates)

# A timing state records accumulated slow ticks at the integer tick
# immediately preceding the crossing, and the speed of its partial tick.
timings = []
for delay in range(56):
    rem = delay % 5
    if rem == 0:
        timings.append((delay, 0.0, -1))
    else:
        timings.append((delay, rem / 5.0, 0))
        if rem < 4:
            timings.append((delay, rem / 4.0, 1))
D = np.array([z[0] for z in timings], dtype=np.int32)
F = np.array([z[1] for z in timings])
S = np.array([z[2] for z in timings], dtype=np.int32)
Q = D // 5
M = len(timings)
edges = [[] for _ in range(M)]
for dest in range(M):
    for src in range(M):
        n = 8 + int(Q[dest] - Q[src])
        delta = int(D[dest] - D[src])
        fixed = int(S[src])
        if fixed == -1:
            valid = 0 <= delta <= n
        else:
            valid = fixed <= delta <= fixed + n - 1
        if valid:
            edges[dest].append(src)

centres = np.empty((G, M, 2))
for i in range(G):
    ticks = (8 * (i + 1) + Q) % 16
    centres[i] = (gates[i, ticks] * (1.0 - F[:, None]) +
                  gates[i, (ticks + 1) % 16] * F[:, None])
signed_centres = centres[:, :, [0, 0, 1, 1]] * np.array([1, -1, 1, -1])
opp = np.array([1, 0, 3, 2])

def widths_for(angles, clearance):
    a = np.deg2rad(np.asarray(angles))
    widths = clearance * np.stack((np.cos(a), np.sin(a)), axis=1)
    return widths[:, [0, 0, 1, 1]]

def select_states(v, x, past, limit):
    # For each sign of each axis, the upper reachable endpoint and its
    # velocity determine all future upper displacement bounds.
    metrics = np.concatenate((v, x + v), axis=1)
    quality = (x + 3.0 * v).sum(axis=1)
    order = np.argsort(-(quality + 1.0e-5 * past), kind="stable")
    chosen = []
    while len(order) and len(chosen) < limit:
        j = order[0]
        chosen.append(j)
        rest = order[1:]
        if not len(rest):
            break
        keep = np.any(metrics[rest] > metrics[j] + 1.e-7, axis=1)
        order = rest[keep]
    return np.asarray(chosen, dtype=np.int32)

def search(widths, limit, A=248.0, V=749.0, deadline=110):
    v = np.full((1, 4), A)
    x = np.zeros((1, 4))
    state = np.zeros(1, dtype=np.int32)
    history = np.zeros(1)
    layers = []
    nw = len(widths)
    for gi in range(G):
        if time.monotonic() - started > deadline:
            return None
        groups = [np.flatnonzero(state == s) for s in range(M)]
        parents = []
        destinations = []
        for d in range(M):
            pieces = [groups[s] for s in edges[d] if len(groups[s])]
            if pieces:
                p = np.concatenate(pieces)
                parents.append(p)
                destinations.append(np.full(len(p), d, dtype=np.int32))
        if not parents:
            return None
        parent = np.concatenate(parents)
        dest = np.concatenate(destinations)
        n = 8 + Q[dest] - Q[state[parent]]
        vv = v[parent][:, opp]
        xx = x[parent][:, opp]
        # Bound the final velocity by splitting the maximum displacement
        # envelope into acceleration from the initial endpoint and braking
        # toward the requested terminal velocity.
        sums = np.zeros_like(vv)
        all_base = []
        all_m = []
        maxn = int(n.max())
        for k in range(maxn + 1):
            m = n - k
            base = xx + sums + (0.5 * A * m * (m + 1))[:, None]
            all_base.append(base)
            all_m.append(m)
            if k < maxn:
                sums += np.where((n > k)[:, None],
                                 np.minimum(V, vv + A * k), 0.0)
        free_x = (xx + sums)[:, opp]
        new_v_list = []
        new_x_list = []
        new_par_list = []
        new_dest_list = []
        new_hist_list = []
        for width in widths:
            H = signed_centres[gi, dest] + width
            vmax = np.full_like(vv, V)
            good = np.ones(len(parent), dtype=bool)
            for base, m in zip(all_base, all_m):
                denom = m + F[dest]
                numerator = base + H
                active = m >= 0
                zero = active & (denom < 1.e-10)
                if np.any(zero):
                    good[zero] &= np.all(numerator[zero] >= -1.e-7, axis=1)
                bound = numerator / np.where(denom > 0, denom, 1.0)[:, None]
                np.minimum(vmax, np.where((active & (denom > 0))[:, None],
                                           bound, V), out=vmax)
            good &= (vmax[:, 0] + vmax[:, 1] >= -1.e-7)
            good &= (vmax[:, 2] + vmax[:, 3] >= -1.e-7)
            if not np.any(good):
                continue
            ind = np.flatnonzero(good)
            new_v = vmax[ind]
            new_x = np.minimum(free_x[ind], H[ind] - F[dest[ind], None] * new_v)
            new_v_list.append(new_v)
            new_x_list.append(new_x)
            new_par_list.append(parent[ind])
            new_dest_list.append(dest[ind])
            new_hist_list.append(history[parent[ind]] * 0.95 +
                                 (new_x + 3.0 * new_v).sum(axis=1))
        if not new_par_list:
            return None
        nv = np.concatenate(new_v_list)
        nx = np.concatenate(new_x_list)
        np_ = np.concatenate(new_par_list)
        nd = np.concatenate(new_dest_list)
        nh = np.concatenate(new_hist_list)
        order = np.argsort(nd, kind="stable")
        bounds = np.searchsorted(nd[order], np.arange(M + 1))
        selected = []
        for d in range(M):
            inds = order[bounds[d]:bounds[d+1]]
            if len(inds):
                if len(inds) == 1:
                    selected.append(inds)
                else:
                    chosen = select_states(nv[inds], nx[inds], nh[inds], limit)
                    selected.append(inds[chosen])
        sel = np.concatenate(selected)
        v, x, state, history = nv[sel], nx[sel], nd[sel], nh[sel]
        layers.append((state.copy(), np_[sel].copy()))
    rank = np.lexsort((-history, Q[state] + (F[state] > 0), D[state]))
    paths = []
    seen = set()
    for k in rank:
        path = []
        for st, par in layers[::-1]:
            path.append(int(st[k]))
            k = int(par[k])
        path = tuple(reversed(path))
        if path not in seen:
            paths.append(path)
            seen.add(path)
    return paths

def forward_plan(path):
    forward = []
    prev = 0
    for i, d in enumerate(path):
        n = 8 + int(Q[d] - Q[prev])
        count = int(D[d] - D[prev])
        chunk = []
        if S[prev] != -1:
            chunk.append(2000 if S[prev] else 2500)
            count -= int(S[prev])
        chunk.extend([2000] * count)
        chunk.extend([2500] * (n - len(chunk)))
        forward.extend(chunk)
        prev = d
    if F[prev] > 0:
        forward.append(2000 if S[prev] else 2500)
    return forward

def replay(controls):
    if not 1 <= len(controls) <= 347:
        return False
    position = np.zeros(2, dtype=np.int64)
    vel = np.zeros(2, dtype=np.int64)
    distance = 0
    gate = 0
    for t, row in enumerate(controls):
        speed, ax, ay = row
        if speed not in (2000, 2500) or max(abs(ax), abs(ay)) > 250:
            return False
        vel += (ax, ay)
        if np.max(np.abs(vel)) > 750:
            return False
        if gate >= G:
            return False
        plane = (gate + 1) * 20000
        if distance + speed >= plane:
            f = (plane - distance) / speed
            target = (1-f) * gates[gate, t % 16] + f * gates[gate, (t+1) % 16]
            delta = position + f * vel - target
            if delta @ delta > 250000.000001:
                return False
            gate += 1
        distance += speed
        position += vel
    return gate == G

def solve_path(path, A=248.0, V=749.0, sides=32):
    forward = forward_plan(path)
    N = len(forward)
    if N > 347:
        return None
    eye = sparse.eye(N, format="csr")
    shift = sparse.diags(np.ones(N-1), -1, shape=(N, N), format="csr")
    diff = eye - shift
    accel = diff @ diff
    single = sparse.vstack((diff, -diff, accel, -accel), format="csr")
    dyn = sparse.block_diag((single, single), format="csr")
    b_dyn = np.tile(np.repeat([V, V, A, A], N), 2)
    dyn = sparse.hstack((dyn, sparse.csr_matrix((dyn.shape[0], 1))), format="csr")
    path_array = np.asarray(path)
    ticks = 8 * np.arange(1, G + 1) + Q[path_array]
    frac = F[path_array]
    rows, cols, data = [], [], []
    for i, (t, f) in enumerate(zip(ticks, frac)):
        rows.append(i)
        cols.append(int(t)-1)
        data.append(1.0-f)
        if f > 0:
            rows.append(i)
            cols.append(int(t))
            data.append(f)
    cross = sparse.csr_matrix((data, (rows, cols)), shape=(G, N))
    angle = 2*np.pi*np.arange(sides)/sides
    dirs = np.stack((np.cos(angle), np.sin(angle)), axis=1)
    targets = centres[np.arange(G), path_array]
    cx = sparse.kron(cross, dirs[:, 0:1], format="csr")
    cy = sparse.kron(cross, dirs[:, 1:2], format="csr")
    radial = sparse.hstack((cx, cy, -np.ones((G*sides, 1))), format="csr")
    b_radial = (targets @ dirs.T).ravel()
    matrix = sparse.vstack((dyn, radial), format="csr")
    b = np.concatenate((b_dyn, b_radial))
    objective = np.zeros(2*N+1)
    objective[-1] = 1
    result = linprog(objective, A_ub=matrix, b_ub=b,
                     bounds=[(None, None)]*(2*N)+[(0, None)],
                     method="highs", options={"time_limit": 5.0})
    if not result.success:
        return None
    positions = result.x[:-1].reshape(2, N).T
    def make_controls(pos):
        vel = np.diff(pos, axis=0, prepend=np.zeros((1, 2), dtype=np.int64))
        acc = np.diff(vel, axis=0, prepend=np.zeros((1, 2), dtype=np.int64))
        return [[int(s), int(a[0]), int(a[1])] for s, a in zip(forward, acc)]
    rounded = np.rint(positions).astype(np.int64)
    controls = make_controls(rounded)
    if replay(controls):
        return controls
    if result.fun > 502:
        return None
    velocities = np.diff(positions, axis=0, prepend=np.zeros((1, 2)))
    # A common rounding threshold preserves integer velocity-difference
    # bounds. Search thresholds independently on both axes.
    candidates = []
    for axis in range(2):
        vel = velocities[:, axis]
        thresholds = np.unique(np.r_[0.0, 0.5, 1.0 - np.mod(vel, 1)])
        thresholds = (thresholds[:-1] + thresholds[1:]) / 2
        all_v = np.floor(vel[None, :] + thresholds[:, None]).astype(np.int64)
        valid = (np.max(np.abs(all_v), axis=1) <= 750) & (
            np.max(np.abs(np.diff(all_v, axis=1, prepend=0)), axis=1) <= 250)
        all_pos = np.cumsum(all_v[valid], axis=1)
        if not len(all_pos):
            return None
        errors = (cross @ all_pos.T).T - targets[:, axis]
        candidates.append((all_pos, errors*errors))
    px, ex = candidates[0]
    py, ey = candidates[1]
    for i in np.argsort(ex.max(axis=1)):
        good = np.flatnonzero(np.all(ex[i] + ey <= 250000.000001, axis=1))
        if len(good):
            controls = make_controls(np.column_stack((px[i], py[good[0]])))
            if replay(controls):
                return controls
    return None

def save(controls):
    with open("/workspace/answer.json", "w", encoding="utf-8") as f:
        json.dump({"controls": controls}, f, separators=(",", ":"))

attempts = [
    (widths_for([45], 498.5), 12, 248.0, 749.0),
    (widths_for([45, 30, 60, 15, 75], 498.5), 12, 248.0, 749.0),
    (widths_for([45, 35, 55, 25, 65, 15, 75, 5, 85], 500.0),
     18, 250.0, 750.0),
    (np.full((1, 4), 500.0), 30, 250.0, 750.0),
]
finished = False
tried = set()
for widths, limit, A, V in attempts:
    if time.monotonic() - started > 110:
        break
    paths = search(widths, limit, A, V, deadline=111)
    if not paths:
        continue
    for path in paths:
        if time.monotonic() - started > 114:
            break
        key = (path, A, V)
        if key in tried:
            continue
        tried.add(key)
        controls = solve_path(path, A, V)
        if controls is not None:
            save(controls)
            finished = True
            break
    if finished:
        break
if not finished:
    save([[2500, 0, 0] for _ in range(336)])