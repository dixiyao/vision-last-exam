"""Replay the published, validated answer on an isolated copy of the seed."""
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import numpy as np

root = Path(__file__).resolve().parents[1]
assets = root / "environment/assets"
truth = json.loads((root / "tests/gt.json").read_text())
result = json.loads((root / "authoring/astra63_running_log/submission.json").read_text())
edits = [f"set atom {i} type {b}" for i, (a, b) in
         enumerate(zip(truth["initial"], truth["target"]), 1) if a != b]
if sorted(result["patch"]) != sorted(edits):
    raise ValueError("Invalid type patch")
if any(result[k] != truth[k] for k in ("pairs", "shells")):
    raise ValueError("Network mismatch")
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp)
    shutil.copy(assets / "seed.data", path)
    seed = np.loadtxt((path / "seed.data").read_text().split("Atoms")[-1].strip().splitlines())
    script = (assets / "start.in").read_text().replace("# PATCH", "\n".join(edits))
    (path / "model.in").write_text(script)
    subprocess.run(["lmp", "-in", "model.in", "-screen", "none"], cwd=temp, check=True)
    measured = np.loadtxt(path / "sites.dump", skiprows=9)
    expected = seed.copy()
    expected[:, 1] = truth["target"]
    expected = expected[expected[:, 1] != 3]
    np.testing.assert_allclose(measured, expected, atol=1e-6, rtol=0)
    print(len(measured), "surviving atoms. IDs, species and coordinates verified.")
