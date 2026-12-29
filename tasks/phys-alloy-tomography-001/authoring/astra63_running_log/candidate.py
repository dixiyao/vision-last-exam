import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import json
import itertools
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.linalg import solve_banded
from scipy import sparse

started = time.monotonic()
os.chdir("/workspace")

lines = Path("seed.data").read_text().splitlines()
n_atoms = next(int(s.split()[0]) for s in lines
               if len(s.split()) >= 2 and s.split()[1] == "atoms")
first = next(i for i, s in enumerate(lines)
             if s.split("#", 1)[0].strip() == "Atoms")

records = []
for line in lines[first + 1:]:
    fields = line.split("#", 1)[0].split()
    if not fields:
        continue
    records.append((int(fields[0]), int(fields[1]),
                    float(fields[2]), float(fields[3]), float(fields[4])))
    if len(records) == n_atoms:
        break

assert len(records) == n_atoms
ids = np.array([r[0] for r in records], dtype=np.int64)
trial = np.array([r[1] for r in records], dtype=np.int32) - 1
xyz = np.rint(np.array([r[2:] for r in records]) / 1.925).astype(np.int32)
X, Y, Z = xyz.T

slopes = [(0, 0), (1, 0), (0, 1), (1, 1), (-1, 1), (2, 1),
          (1, -2), (-2, -1), (2, -2), (3, 1), (-1, 3), (-3, 2)]

# At the lattice centers the truncated Gaussian has only three
# nonzero samples per axis. Its separable inverse is well conditioned.
alpha = np.exp(-81.0 / 32.0)

def invert_axis(values):
    n = values.shape[0]
    bands = np.zeros((3, n), dtype=np.float64)
    bands[0, 1:] = alpha
    bands[1, :] = 1.0
    bands[2, :-1] = alpha
    return solve_banded((1, 1), bands, values, check_finite=False)

def recover_counts(samples):
    temp = invert_axis(samples)
    return invert_axis(temp.T).T

ray_maps = []
count_blocks = []
offset = 0

for scan, (a, b) in enumerate(slopes):
    image = np.asarray(Image.open(f"scan{scan:02d}.png").convert("RGB"))
    reference = np.all(image[:, 12:37, :] == 255, axis=2)
    assert np.all(reference.sum(axis=1) == 1)
    shift = reference.argmax(axis=1).astype(np.int32) - 12

    u = X - a * Z
    v = Y - b * Z
    u0, u1 = int(u.min()), int(u.max())
    v0, v1 = int(v.min()), int(v.max())
    width = u1 - u0 + 1
    height = v1 - v0 + 1
    rows = 512 + 9 * np.arange(v0, v1 + 1)
    cols = 512 + 9 * np.arange(u0, u1 + 1)
    raw_cols = (cols[None, :] + shift[rows, None]) % image.shape[1]
    centers = image[rows[:, None], raw_cols, :].astype(np.float64)
    gain = 10 if scan < 5 else 20 if scan < 9 else 29

    flat = (v - v0) * width + (u - u0)
    used, inverse, lengths = np.unique(flat, return_inverse=True,
                                       return_counts=True)
    inverse = inverse.reshape(-1)
    charges = []
    for channel in (0, 2):
        recovered = recover_counts((centers[:, :, channel] - 9.0) / gain)
        rounded = np.rint(recovered).astype(np.int32)
        # The worst possible center-sample error after inversion is
        # 1.35 / (gain * (1 - 2*alpha)**2), strictly below one half.
        assert np.max(np.abs(recovered - rounded)) < 0.5
        charges.append(rounded.ravel()[used])

    fe, pt = charges
    holes = lengths.astype(np.int32) - fe - pt
    block = np.column_stack((fe, pt, holes))
    assert np.all(block >= 0)
    count_blocks.append(block)
    ray_maps.append(inverse.astype(np.int32) + offset)
    offset += len(used)

rays = np.stack(ray_maps, axis=0)
targets = np.concatenate(count_blocks, axis=0).astype(np.int32)
nrays = len(targets)
nviews = len(slopes)
all_rays = rays.ravel()
site_indices = np.tile(np.arange(n_atoms, dtype=np.int32), nviews)
A = sparse.csr_matrix(
    (np.ones(len(all_rays), dtype=np.int32), (all_rays, site_indices)),
    shape=(nrays, n_atoms)
)

# Each site has a domain of possible species. A saturated ray forces
# all remaining candidates for a species, and a full quota excludes it.
possible = np.ones((n_atoms, 3), dtype=bool)

def propagate(domains):
    while True:
        sizes = domains.sum(axis=1)
        if np.any(sizes == 0):
            return False
        fixed = sizes == 1
        assigned = domains & fixed[:, None]
        available = domains & ~fixed[:, None]
        remaining = targets - A @ assigned.astype(np.int32)
        capacity = A @ available.astype(np.int32)
        if np.any(remaining < 0) or np.any(remaining > capacity):
            return False
        if np.all(fixed):
            return True

        excludes = remaining == 0
        forces = (remaining == capacity) & (capacity > 0)
        remove = np.zeros_like(domains)
        force = np.zeros_like(domains)
        for view in rays:
            remove |= excludes[view]
            force |= forces[view]
        force &= available
        updated = domains.copy()
        updated[~fixed] &= ~remove[~fixed]
        anyforce = force.any(axis=1)
        if np.any(force.sum(axis=1) > 1):
            return False
        updated[anyforce] &= force[anyforce]
        if np.array_equal(updated, domains):
            return True
        domains[:] = updated

assert propagate(possible)

def complete_solution(domains):
    fixed = domains.sum(axis=1) == 1
    state = domains.argmax(axis=1).astype(np.int32)
    unknown = np.flatnonzero(~fixed)
    if len(unknown) == 0:
        return state

    # Eliminate one species variable at each unresolved site.
    # The remaining variables give a small exact binary feasibility problem.
    base = state.copy()
    for i in unknown:
        if domains[i, trial[i]]:
            base[i] = trial[i]

    baseline = np.eye(3, dtype=np.int32)[base]
    residual = targets - A @ baseline
    var_sites = []
    var_types = []
    groups = []
    group_count = 0
    for i in unknown:
        alternatives = np.flatnonzero(domains[i])
        alternatives = alternatives[alternatives != base[i]]
        for c in alternatives:
            var_sites.append(i)
            var_types.append(c)
            groups.append(group_count if len(alternatives) > 1 else -1)
        if len(alternatives) > 1:
            group_count += 1

    var_sites = np.asarray(var_sites, dtype=np.int32)
    var_types = np.asarray(var_types, dtype=np.int32)
    groups = np.asarray(groups, dtype=np.int32)
    nvar = len(var_sites)
    index = np.arange(nvar, dtype=np.int32)

    matrices = []
    rhs_blocks = []
    for c in (0, 1):
        delta = ((var_types == c).astype(np.int32)
                 - (base[var_sites] == c).astype(np.int32))
        mat = A[:, var_sites].multiply(delta[None, :]).tocsr()
        mat.eliminate_zeros()
        active = np.diff(mat.indptr) > 0
        assert np.all(residual[~active, c] == 0)
        matrices.append(mat[active])
        rhs_blocks.append(residual[active, c])

    M = sparse.vstack(matrices, format="csr", dtype=np.float64)
    rhs = np.concatenate(rhs_blocks).astype(np.float64)
    if group_count:
        mask = groups >= 0
        H = sparse.csr_matrix(
            (np.ones(mask.sum()), (groups[mask], index[mask])),
            shape=(group_count, nvar))
    else:
        H = None

    def decode(x):
        if x is None:
            return None
        z = np.rint(x).astype(np.int32)
        if np.any(z < 0) or np.any(z > 1):
            return None
        if np.any(M @ z != rhs):
            return None
        if H is not None and np.any(H @ z > 1):
            return None
        result = base.copy()
        chosen = z == 1
        result[var_sites[chosen]] = var_types[chosen]
        if np.array_equal(A @ np.eye(3, dtype=np.int32)[result], targets):
            return result
        return None

    # Try a sparse continuous reconstruction first.
    from scipy.sparse.linalg import lsmr
    x = lsmr(M, rhs, atol=1e-10, btol=1e-10,
             maxiter=min(2500, 2 * nvar + 10))[0]
    solution = decode(x)
    if solution is not None:
        return solution

    from scipy.optimize import linprog, milp, Bounds, LinearConstraint
    cost = ((var_types != trial[var_sites]).astype(float)
            - (base[var_sites] != trial[var_sites]).astype(float))
    lp = linprog(cost, A_ub=H,
                 b_ub=np.ones(group_count) if group_count else None,
                 A_eq=M, b_eq=rhs, bounds=(0, 1), method="highs",
                 options={"time_limit": 20.0, "presolve": True})
    solution = decode(lp.x)
    if solution is not None:
        return solution

    constraints = [LinearConstraint(M, rhs, rhs)]
    if H is not None:
        constraints.append(LinearConstraint(H, 0, 1))
    limit = max(1.0, 108.0 - (time.monotonic() - started))
    result = milp(cost, integrality=np.ones(nvar, dtype=np.uint8),
                  bounds=Bounds(np.zeros(nvar), np.ones(nvar)),
                  constraints=constraints,
                  options={"presolve": True, "time_limit": limit,
                           "mip_rel_gap": 0.0})
    solution = decode(result.x)
    if solution is None:
        raise RuntimeError("No integral reconstruction found")
    return solution

state = complete_solution(possible)
assert np.array_equal(A @ np.eye(3, dtype=np.int32)[state], targets)

changed = np.flatnonzero(state != trial)
changed = changed[np.argsort(ids[changed])]
patch = [f"set atom {int(ids[i])} type {int(state[i]) + 1}"
         for i in changed]

source = Path("start.in").read_text()
assert source.splitlines().count("# PATCH") == 1
patched = "\n".join("\n".join(patch) if line == "# PATCH" else line
                    for line in source.splitlines()) + "\n"
Path("start.in").write_text(patched, encoding="ascii")

# Audit the isolated particle using the twelve face-diagonal offsets.
lookup = {tuple(map(int, p)): i for i, p in enumerate(xyz)}
assert len(lookup) == n_atoms
directions = sorted(set(
    d for s, t in itertools.product((-1, 1), repeat=2)
    for d in itertools.permutations((s, t, 0))
))
assert len(directions) == 12

def audit(types):
    pairs = [0, 0, 0]
    shells = [0] * 13
    for (x, y, z), i in lookup.items():
        species = int(types[i])
        occupied = 0
        for dx, dy, dz in directions:
            j = lookup.get((x + dx, y + dy, z + dz))
            if j is None or types[j] == 2:
                continue
            occupied += 1
            if species != 2 and i < j:
                pairs[species + int(types[j])] += 1
        if species == 2:
            shells[occupied] += 1
    return pairs, shells

pairs, shells = audit(state)
assert sum(shells) == int(np.count_nonzero(state == 2))

answer = {"patch": patch, "pairs": pairs, "shells": shells}
encoded = json.dumps(answer, separators=(",", ":"), ensure_ascii=True)
assert len(encoded.encode("utf-8")) <= 65536
Path("answer.json").write_text(encoded, encoding="utf-8")

# Inspect the actual surviving atoms if LAMMPS is installed.
if shutil.which("lmp") and time.monotonic() - started < 110:
    try:
        proc = subprocess.run(
            ["lmp", "-in", "start.in"], cwd="/workspace",
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=max(1.0, min(12.0, 116.0 - (time.monotonic() - started)))
        )
        if proc.returncode == 0 and Path("sites.dump").exists():
            dump = Path("sites.dump").read_text().splitlines()
            header = next(i for i, line in enumerate(dump)
                          if line.startswith("ITEM: ATOMS"))
            by_id = {int(atom_id): i for i, atom_id in enumerate(ids)}
            verified = np.full(n_atoms, 2, dtype=np.int32)
            for line in dump[header + 1:]:
                if line.startswith("ITEM:"):
                    break
                fields = line.split()
                if not fields:
                    continue
                i = by_id[int(fields[0])]
                verified[i] = int(fields[1]) - 1
                position = np.rint(np.array(fields[2:5], dtype=float)
                                   / 1.925).astype(np.int32)
                assert np.array_equal(position, xyz[i])
            assert np.array_equal(verified, state)
            assert audit(verified) == (pairs, shells)
    except (OSError, subprocess.TimeoutExpired):
        pass