import cv2
import numpy as np
import json
from scipy.optimize import linear_sum_assignment

cv2.setNumThreads(1)
cap = cv2.VideoCapture('/workspace/replays.mp4')
ys = 23 + 26 * np.arange(20)
entrances = np.arange(20)
exits = np.arange(20)
missions = []

def ramp_scores(frame, j):
    light = np.min(frame, axis=2).astype(np.float32)
    light = np.clip((light - 110.0) / 110.0, 0.0, 1.0)
    response = cv2.boxFilter(light, -1, (3, 3), normalize=False)
    scores = np.zeros((20, 20), dtype=np.float64)
    for r in range(20):
        x = 36 + 36 * j + 18 * (r % 5)
        target = ys[r] + 26.0 * (exits - r) * j / 20.0
        lo = np.floor(target).astype(int)
        hi = np.ceil(target).astype(int)
        a = response[lo, x].astype(float)
        b = response[hi, x].astype(float)
        frac = target - lo
        scores[r] = np.where(
            np.abs(frac - 0.5) < 1e-7,
            np.maximum(a, b),
            np.where(frac < 0.5, a, b)
        )
        scores[r] += 0.15 * ((1.0 - frac) * a + frac * b)
    return scores

dy, dx = np.mgrid[-11:12, -11:12]
radius = np.hypot(dx, dy)
diagonal = (np.abs(dx) >= 4) & (np.abs(dy) >= 4) & (radius >= 7) & (radius <= 10)

def marker_features(frame):
    badge = []
    action = []
    for y in ys:
        patch = frame[y-11:y+12, 853:876].astype(np.float32)
        white = np.clip((np.min(patch, axis=2) - 70) / 145, 0, 1)
        badge.append(float(white[diagonal].sum()))
        icon = frame[y-11:y+12, 895:918].astype(np.float32)
        b, g, r = cv2.split(icon)
        action.append(float(np.sum(r - b)))
    return np.array(badge), np.array(action)

for m in range(32):
    scores = np.zeros((20, 20), dtype=float)
    badge_samples = []
    action_samples = []
    for j in range(25):
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError('Unexpected end of replay')
        if j in (1, 2, 3):
            scores += ramp_scores(frame, j)
        if 20 <= j <= 24:
            badge, action = marker_features(frame)
            badge_samples.append(badge)
            action_samples.append(action)
    src, dst = linear_sum_assignment(-scores)
    mapping = np.empty(20, dtype=int)
    mapping[src] = dst
    missions.append((mapping, np.median(badge_samples, axis=0),
                     np.median(action_samples, axis=0)))
cap.release()

def cluster_threshold(values):
    values = np.asarray(values, dtype=float).ravel()
    low, high = float(values.min()), float(values.max())
    for _ in range(100):
        mid = (low + high) / 2
        left = values[values <= mid]
        right = values[values > mid]
        if not len(left) or not len(right):
            break
        new_low, new_high = float(left.mean()), float(right.mean())
        if abs(new_low - low) + abs(new_high - high) < 1e-8:
            break
        low, high = new_low, new_high
    return (low + high) / 2

badge_threshold = cluster_threshold([m[1] for m in missions])
action_threshold = cluster_threshold([m[2] for m in missions])

answer = {}
for index, name in enumerate(('A', 'B')):
    convoy = np.arange(1, 21, dtype=int)
    player = 10
    rows = []
    events = []
    profiles = []
    score = 0
    for mapping, badges, actions in missions[index*16:(index+1)*16]:
        new_convoy = np.empty_like(convoy)
        new_convoy[mapping] = convoy
        convoy = new_convoy
        player = int(mapping[player])
        rows.append(player + 1)
        if actions[player] < action_threshold:
            event = 'S'
            score += 2
        elif badges[player] < badge_threshold:
            event = 'M'
        else:
            event = 'K'
            score -= 3
        score = max(-9, min(9, score))
        events.append(event)
        profiles.append('P' if score >= 4 else 'C' if score <= -4 else 'N')
    answer[name] = {
        'finish': convoy.tolist(),
        'rows': rows,
        'events': ''.join(events),
        'profiles': ''.join(profiles)
    }

with open('/workspace/answer.json', 'w', encoding='utf-8') as f:
    json.dump(answer, f, separators=(',', ':'), allow_nan=False)