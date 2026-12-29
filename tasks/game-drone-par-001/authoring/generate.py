from pathlib import Path
import subprocess
import json
import numpy as np
import cv2

root = Path(__file__).resolve().parents[1]


def export(data, frames, filename, fps):
    (root / 'tests/gt.json').write_text(json.dumps(data, indent=2) + '\n', newline='\n')
    dest = root / 'environment/assets' / filename
    args = ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
            '-s', '960x540', '-r', str(fps), '-i', '-', '-an', '-map_metadata', '-1',
            '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', str(dest)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for frame in frames:
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('encoding failed')


rng = np.random.default_rng(89143)
gates = []
last = np.zeros(2, int)
for i in range(42):
    while True:
        b = rng.integers([-23, -15], [24, 16])
        a = rng.integers(1, 3, 2)
        p = rng.integers(16, size=2)
        target = b + a * (4 - abs((p + 8*(i+1)) % 16 - 8))
        if np.max(abs(target - last)) <= 29:
            break
    last = target
    gates.append(np.stack([b, a, p], axis=1).tolist())


def frames():
    sky = np.empty((540, 960, 3), np.uint8)
    sky[:] = np.linspace([57, 28, 24], [158, 141, 97], 540)[:, None, :]
    for shot in range(14):
        skyline = sky.copy()
        for x in range(0, 960, 30):
            height = int(rng.integers(120, 305))
            cv2.rectangle(skyline, (x, height), (x+29, 540), (69, 52, 43), -1)
            for y in range(height+6, 420, 11):
                cv2.line(skyline, (x+5, y), (x+21, y), (98, 80, 72), 2)
        for j in range(32):
            im = skyline.copy()
            cam = np.array([120*(j-15), 50*(abs(j-15)-8)])
            for k in range(2, -1, -1):
                scale = 896 / (16 + k*20)
                b, a, p = np.array(gates[shot*3+k]).T
                xy = 125 * (b + a * (4 - abs((p+j) % 16 - 8)))
                u, v = np.rint([480, 270] + (xy-cam)*scale/1000).astype(int)
                r = round(scale)
                for side in [-1, 1]:
                    x = u + side*(r+5)
                    cv2.line(im, (x, v), (x+side*45, 540), (45, 34, 28), 6)
                cv2.circle(im, (u, v), r, (37, 28, 25), 10, cv2.LINE_AA)
                cv2.circle(im, (u, v), r, (246, 246, 44), 3, cv2.LINE_AA)
                for angle in (20, 110, 200, 290):
                    cv2.ellipse(im, (u, v), (r, r), 0, angle, angle+12, (74, 133, 249), 6)
            yield im


export(gates, frames(), 'survey.mp4', 16)
