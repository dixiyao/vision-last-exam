"""Rebuild and test a submitted patch with serial LAMMPS, independently of the grader."""
from pathlib import Path
import json
import tempfile
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
gt = json.loads((root / "tests/gt.json").read_text())
raw = (root / "environment/assets/start.in").read_text()
patch = json.loads(Path(sys.argv[1]).read_text())["patch"]
expected = {f"set atom {i} type {2 if i in gt['target'] else 1}"
            for i in set(gt["target"]) ^ set(gt["initial"])}
if len(patch) != len(expected) or set(patch) != expected:
    raise ValueError("Patch differs from the exact set of permitted changes")
for key, lines in [("initial", []), ("target", patch)]:
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "rebuilt.in").write_text(raw.replace("# PATCH", "\n".join(lines)))
        subprocess.run(["lmp", "-in", "rebuilt.in", "-screen", "none"], cwd=d, check=True)
        atoms = (d / "sites.dump").read_text().splitlines()[9:]
        present = set()
        for line in atoms:
            idx, typ, x, y, z = map(float, line.split())
            assert typ == 1 and idx == 1 + x + 24*y + 576*z
            present.add(int(idx))
        assert len(present) == len(atoms)
        assert set(range(1, 13825)) - present == set(gt[key])
        print(key, len(present), "occupied sites, all IDs and coordinates agree")
