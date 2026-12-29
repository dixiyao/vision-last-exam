"""Reconstruct the row permutation from the pre-occlusion roof lights."""
import cv2
import json
import numpy as np
from pathlib import Path

cap = cv2.VideoCapture('replays.mp4')
result = {}
for run in 'AB':
    order = np.arange(1, 21)
    rows, events, profiles, score = [], '', '', 0
    for scene in range(16):
        frames = [cap.read()[1] for j in range(25)]
        dest = []
        for i in range(20):
            x = 36 + 36*4 + 18*(i % 5)
            y = 23 + 26*i
            # Recover by enumerating the 20 candidate projected heights.
            choices = []
            for k in range(20):
                v = round(y + (k-i)*26/5)
                choices.append(frames[4][v-1:v+2, x-1:x+2].mean())
            dest.append(int(np.argmax(choices)))
        assert sorted(dest) == list(range(20))
        order = order[np.argsort(dest)]
        r = order.tolist().index(11)
        rows.append(r+1)
        y = 23+26*r
        img = frames[24]
        # A circle extends to the diagonal corners that a diamond misses.
        circle = np.mean([img[y+dy, 864+dx].mean() for dy in (-6, 6) for dx in (-6, 6)]) > 140
        event = ('K' if img[y, 906, 2] > 150 else 'S') if circle else 'M'
        events += event
        score = min(9, max(-9, score + {'K': -3, 'S': 2, 'M': 0}[event]))
        profiles += 'C' if score <= -4 else 'P' if score >= 4 else 'N'
    result[run] = dict(finish=order.tolist(), rows=rows, events=events, profiles=profiles)
Path('answer.json').write_text(json.dumps(result))
