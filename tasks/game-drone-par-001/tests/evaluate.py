"""Offline, binary verifier. Never execute contestant input."""
import json
import sys
from pathlib import Path


def reject(*args):
    raise ValueError("invalid JSON")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        reject()
    return obj


def integers(row, n):
    return type(row) is list and len(row) == n and all(type(x) is int for x in row)


def centre(spec, tick):
    b, a, p = spec
    return 125 * (b + a * (4 - abs((tick + p) % 16 - 8)))


def check(obj, gt):
    rows = obj["controls"]
    if set(obj) != {"controls"} or type(rows) is not list or not 1 <= len(rows) < 348:
        reject()
    s = vx = vy = x = y = cleared = 0
    for t, row in enumerate(rows):
        if not integers(row, 3):
            reject()
        ds, ax, ay = row
        vx += ax
        vy += ay
        if ds not in (2000, 2500) or max(abs(ax), abs(ay)) > 250 or max(abs(vx), abs(vy)) > 750:
            return False, {"limit_at_tick": t + 1}
        gap = (cleared + 1) * 20000 - s
        if gap <= ds:
            # Keep the common denominator ds through the radius comparison.
            norm2 = 0
            for pos, vel, spec in zip((x, y), (vx, vy), gt[cleared]):
                left, right = centre(spec, t), centre(spec, t + 1)
                norm2 += ((pos - left) * ds + gap * (vel - right + left)) ** 2
            if norm2 > (500 * ds) ** 2:
                return False, {"missed_gate": cleared + 1, "squared_mm": norm2 / ds ** 2}
            cleared += 1
            if cleared == len(gt):
                return t + 1 == len(rows), {"finish_seconds": (t + 1) / 4}
        x += vx
        y += vy
        s += ds
    return False, {"cleared": cleared}


def main():
    pred, reward, report = map(Path, sys.argv[1:])
    gt = json.loads(Path(__file__).with_name("gt.json").read_text())
    result = {"reward": 0, "reason": "invalid submission"}
    try:
        if not pred.is_symlink() and pred.is_file() and pred.stat().st_size <= 65536:
            obj = json.loads(pred.read_text(encoding="utf-8"), object_pairs_hook=unique,
                             parse_constant=reject, parse_float=reject)
            if type(obj) is dict:
                ok, details = check(obj, gt)
                result = {"reward": int(ok), **details}
    except (OSError, ValueError, TypeError, OverflowError, RecursionError, KeyError, IndexError):
        pass
    report.write_text(json.dumps(result) + "\n")
    reward.write_text(str(result["reward"]) + "\n")


if __name__ == "__main__":
    main()
