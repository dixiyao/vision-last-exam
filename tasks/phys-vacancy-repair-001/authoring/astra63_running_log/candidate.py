import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.optimize import milp, Bounds, LinearConstraint

root = Path("/workspace")
source = (root / "start.in").read_text(encoding="utf-8")
n = 24 ** 3
initial = np.zeros(n, dtype=bool)
for line in source.split("# PATCH")[0].splitlines():
    match = re.fullmatch(r"\s*set\s+atom\s+(\d+)\s+type\s+([12])\s*", line)
    if match:
        initial[int(match.group(1)) - 1] = match.group(2) == "2"

ids = np.arange(n)
x = ids % 24
y = (ids // 24) % 24
z = ids // 576
slopes = [(0, 0), (1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1)]

def kernel(centres):
    d = centres[:, None] - centres[None, :]
    return np.exp(-(d.astype(float) ** 2) / 32.0) * (np.abs(d) <= 15)

ray_indices = []
requirements = []
offset = 0

for k, (a, b) in enumerate(slopes):
    image = np.asarray(Image.open(root / f"view{k}.png").convert("L"), dtype=float)
    u = 256 + 5 * ((2 * x - 23) - a * (2 * z - 23))
    v = 256 + 5 * ((2 * y - 23) - b * (2 * z - 23))
    cols, ci = np.unique(u, return_inverse=True)
    rows, ri = np.unique(v, return_inverse=True)
    ray = ri.ravel() * len(cols) + ci.ravel()
    size = len(rows) * len(cols)
    full = np.bincount(ray, minlength=size)
    measured = (image[np.ix_(rows, cols)] - 12.0) / 8.0
    ky = kernel(rows)
    kx = kernel(cols)
    decoded = np.linalg.solve(ky, measured)
    decoded = np.linalg.solve(kx, decoded.T).T
    occupied = np.rint(decoded).astype(np.int64).ravel()
    missing = full - occupied
    assert np.all((missing >= 0) & (missing <= full))
    ray_indices.append(ray + offset)
    requirements.append(missing)
    offset += size

rays = np.asarray(ray_indices, dtype=np.int64)
target_counts = np.concatenate(requirements)
remaining = target_counts.copy()
unknown = np.ones(n, dtype=bool)
vacant = np.zeros(n, dtype=bool)

while unknown.any():
    candidates = np.flatnonzero(unknown)
    active_rays = rays[:, candidates]
    capacity = np.bincount(active_rays.ravel(), minlength=offset)
    assert np.all((remaining >= 0) & (remaining <= capacity))
    reject = np.any(remaining[active_rays] == 0, axis=0)
    accept = np.any(remaining[active_rays] == capacity[active_rays], axis=0)
    assert not np.any(reject & accept)
    fixed = reject | accept
    if not fixed.any():
        break
    selected = candidates[accept]
    vacant[selected] = True
    unknown[candidates[fixed]] = False
    remaining -= np.bincount(rays[:, selected].ravel(), minlength=offset)

if unknown.any():
    candidates = np.flatnonzero(unknown)
    m = len(candidates)
    row_idx = rays[:, candidates].ravel()
    col_idx = np.tile(np.arange(m), len(slopes))
    matrix = coo_matrix(
        (np.ones(len(row_idx)), (row_idx, col_idx)),
        shape=(offset, m)
    ).tocsr()
    used = np.flatnonzero(matrix.getnnz(axis=1))
    matrix = matrix[used].tocsc()
    rhs = remaining[used].astype(float)
    cost = np.where(initial[candidates], -1.0, 1.0)
    result = milp(
        c=cost,
        integrality=np.ones(m, dtype=np.uint8),
        bounds=Bounds(np.zeros(m), np.ones(m)),
        constraints=LinearConstraint(matrix, rhs, rhs),
        options={"presolve": True, "mip_rel_gap": 0.0, "time_limit": 95.0}
    )
    assert result.x is not None
    vacant[candidates] = result.x > 0.5

assert np.array_equal(
    np.bincount(rays[:, vacant].ravel(), minlength=offset),
    target_counts
)

patch = [
    f"set atom {int(i) + 1} type {2 if vacant[i] else 1}"
    for i in np.flatnonzero(initial != vacant)
]
payload = json.dumps({"patch": patch}, separators=(",", ":"))
assert len(payload.encode("utf-8")) <= 65536
(root / "answer.json").write_text(payload, encoding="utf-8")

if shutil.which("lmp"):
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        (work / "start.in").write_text(
            source.replace("# PATCH", "\n".join(patch), 1),
            encoding="utf-8"
        )
        run = subprocess.run(
            ["lmp", "-in", "start.in"],
            cwd=work,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15
        )
        dump = work / "sites.dump"
        if run.returncode == 0 and dump.exists():
            lines = dump.read_text(encoding="utf-8").splitlines()
            header = next(i for i, line in enumerate(lines) if line.startswith("ITEM: ATOMS"))
            survivors = np.zeros(n, dtype=bool)
            for line in lines[header + 1:]:
                fields = line.split()
                if fields:
                    survivors[int(fields[0]) - 1] = True
            assert np.array_equal(survivors, ~vacant)