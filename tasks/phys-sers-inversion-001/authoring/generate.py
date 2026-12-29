"""Solve two coupled complex modes directly and render the detector."""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

root = Path(__file__).resolve().parents[1]
media = root/'environment/assets'
rng = np.random.default_rng(317541)
cells = rng.integers([0,0,0,0,0],[12,12,5,5,2],size=(400,5))
theta = np.deg2rad(cells[:,:2]*15)
omega = .38*(cells[:,2:4]-2)+[0,.13]
J = .27*np.cos(theta[:,0]-theta[:,1])+.08j
species = np.column_stack([cells[:,4],1-cells[:,4]])
weights = np.array([[1,.19],[.24,.91]])


def response(frequency, angle):
    matrix = np.zeros((400,2,2),complex)
    matrix[:,0,1] = matrix[:,1,0] = J
    matrix[:,[0,1],[0,1]] = omega-frequency-1j*np.array([1,.86])
    rhs = np.cos(np.deg2rad(angle)-theta)*[1,.88]
    sol = np.linalg.solve(matrix,rhs[:,:,None])[:,:,0]
    return sol.real**2+sol.imag**2


def measure(laser, angle, analyzer, band):
    excite = response(laser,angle)
    emit = response(laser-[.43,.94][band],analyzer)
    return excite*emit*weights[species,band]


scores = []
for k in range(36):
    signal = measure(.62,37,5*k,0)
    scores.append(signal[species==0].sum()/np.sqrt(1+signal.sum()))
assert np.diff(sorted(scores)[-2:])[0] > 1e-5
print('readout margin',np.diff(sorted(scores)[-2:])[0])
gt = dict(cells=cells.tolist(),analyzer=int(np.argmax(scores)))
(root/'tests/gt.json').write_text(json.dumps(gt)+'\n',newline='\n')
bg = gaussian_filter(rng.normal(size=(640,640)),24)
bg = np.rint(700+3900*(bg-bg.min())/np.ptp(bg))
Image.fromarray(bg.astype(np.uint16)).save(media/'dark.png')
r = np.arange(640)[:,None] - (35+30*np.arange(20))
H = np.exp(-r*r/(2*17.4**2))*(abs(r)<=75)
for i in range(12):
    a = 60*(i//4)
    intensity = measure(0,a,a+90*((i//2)%2),i%2).sum(axis=1).reshape(20,20)
    frame = bg+5200*H@intensity@H.T+rng.uniform(-1.4,1.4,bg.shape)
    assert frame.max()<65535
    Image.fromarray(np.rint(frame).astype(np.uint16)).save(media/f'map{i:02}.png')
