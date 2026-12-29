"""Generate the specimen in serial LAMMPS and project its actual surviving atoms."""
from pathlib import Path
import tempfile
import subprocess
import json
import numpy as np
from scipy.ndimage import convolve1d
from PIL import Image

root = Path(__file__).resolve().parents[1]
media = root / 'environment/assets'
rng = np.random.default_rng(712354)
ids = rng.permutation(np.arange(1, 24**3+1)).tolist()
initial = sorted(ids[:525])
target = sorted(ids[215:810])


def script(holes):
    return """units lj
atom_style atomic
boundary f f f
region cube block -0.5 23.5 -0.5 23.5 -0.5 23.5 units box
create_box 2 cube
lattice sc 1.0
create_atoms 1 box
mass * 1.0
""" + ''.join(f'set atom {i} type 2\n' for i in holes) + """# PATCH
group voids type 2
delete_atoms group voids compress no
write_dump all custom sites.dump id type x y z modify sort id
"""


def simulate(source):
    with tempfile.TemporaryDirectory() as temp:
        d = Path(temp)
        (d / 'model.in').write_text(source)
        subprocess.run(['lmp', '-in', 'model.in', '-log', 'none', '-screen', 'none'],
                       check=True, cwd=d)
        data = np.loadtxt(d/'sites.dump', skiprows=9)
        i, kind, x, y, z = data.T
        assert np.all(i == 1 + x + y*24 + z*576) and np.all(kind == 1)
        return data


if __name__ == '__main__':
    (media / 'start.in').write_text(script(initial), newline='\n')
    start = simulate(script(initial))
    truth = simulate(script(target))
    full = set(range(1, 13825))
    record = {key: sorted(full - set(arr[:, 0].astype(int).tolist()))
              for key, arr in [('initial', start), ('target', truth)]}
    (root / 'tests/gt.json').write_text(json.dumps(record) + '\n', newline='\n')
    x, y, z = truth[:, 2:].T - 11.5
    kernel = np.exp(-np.arange(-15, 16)**2 / 32)
    for j, (a, b) in enumerate([(0, 0), (1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1)]):
        frame = np.zeros((512, 512))
        np.add.at(frame, ((256+10*(y-b*z)).astype(int), (256+10*(x-a*z)).astype(int)), 8)
        for axis in [0, 1]:
            frame = convolve1d(frame, kernel, axis=axis, mode='constant')
        frame += 12 + rng.uniform(-0.8, 0.8, frame.shape)
        assert frame.max() < 255
        Image.fromarray(np.rint(frame).astype('uint8')).save(media/f'view{j}.png')
