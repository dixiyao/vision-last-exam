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


rng = np.random.default_rng(517313)
mandatory = set(rng.choice(16, 5, replace=False))
records = {}
shots = []
for name, cautious in zip('AB', rng.permutation([False, True])):
    ids = list(range(1, 21))
    rows = []
    events = profiles = ''
    score = 0
    for k in range(16):
        route = rng.permutation(20)
        exits = [None] * 20
        for i, d in enumerate(route):
            exits[d] = ids[i]
        ids = exits
        r = ids.index(11)
        rows.append(r+1)
        tokens = rng.permutation(list('MMMMMMSSSSSSSKKKKKKK')).tolist()
        desired = 'M' if k in mandatory else 'S' if cautious else 'K'
        q = int(rng.choice([i for i, v in enumerate(tokens) if v == desired]))
        tokens[r], tokens[q] = tokens[q], tokens[r]
        shots.append((route, tokens))
        events += desired
        score += 2 if desired == 'S' else -3 if desired == 'K' else 0
        score = max(-9, min(score, 9))
        profiles += 'P' if score > 3 else 'C' if score < -3 else 'N'
    records[name] = dict(finish=ids, rows=rows, events=events, profiles=profiles)


def frames():
    lane = np.full((540, 960, 3), (37, 31, 24), np.uint8)
    for i in range(21):
        y = 10+26*i
        for x in range(0, 839, 32):
            cv2.line(lane, (x, y), (x+15, y), (84, 78, 68), 1)
    lane[:, 840:] = (26, 21, 15)
    for route, tokens in shots:
        for j in range(25):
            im = lane.copy()
            for i, d in enumerate(route):
                x = 36 + 36*min(j, 22) + round(18*(i % 5)*min(1, max(0, (14-j)/10)))
                y = round(23 + 26*i + 26*(int(d)-i)*min(j, 20)/20)
                cv2.rectangle(im, (x-8, y-5), (x+8, y+5), (130, 109, 90), -1)
                cv2.rectangle(im, (x-6, y-4), (x+5, y+4), (57, 44, 27), -1)
                cv2.line(im, (x-8, y-3), (x-8, y+3), (60, 81, 203), 1)
                cv2.rectangle(im, (x-1, y-1), (x+1, y+1), (255, 255, 255), -1)
            cv2.rectangle(im, (274, 0), (612, 540), (53, 45, 40), -1)
            for u in range(282, 610, 18):
                cv2.line(im, (u, 0), (u, 539), (73, 64, 55), 2)
            for u in [274, 612]:
                for h in range(0, 540, 20):
                    cv2.line(im, (u-3, h), (u+3, h+9), (64, 161, 225), 3)
            if j >= 18:
                for i, token in enumerate(tokens):
                    y = 23 + 26*i
                    if token == 'M':
                        pts = np.array([[0,-8],[8,0],[0,8],[-8,0]], np.int32)+[864,y]
                        cv2.polylines(im, [pts.astype(np.int32)], True, (234,)*3, 2)
                    else:
                        cv2.circle(im, (864, y), 8, (234,)*3, 2, cv2.LINE_AA)
                    if token == 'S':
                        cv2.line(im, (899, y), (913, y), (205, 221, 42), 3)
                    else:
                        for dy in [-6, 6]:
                            cv2.line(im, (900, y-dy), (912, y+dy), (45, 128, 249), 3)
            yield im


export(records, frames(), 'replays.mp4', 25)
