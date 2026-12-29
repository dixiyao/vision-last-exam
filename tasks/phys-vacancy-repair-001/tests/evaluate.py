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


import re


def check(obj, gt):
    lines = obj["patch"]
    if set(obj) != {"patch"} or type(lines) is not list:
        reject()
    missing = set(gt["initial"])
    changed = set()
    for line in lines:
        if type(line) is not str:
            reject()
        m = re.fullmatch(r"set atom ([1-9][0-9]{0,4}) type ([12])", line)
        if not m:
            reject()
        i, new = map(int, m.groups())
        if i > 13824 or i in changed or (i in missing) == (new == 2):
            reject()
        missing.symmetric_difference_update({i})
        changed.add(i)
    diff = len(missing ^ set(gt["target"]))
    return diff == 0, {"wrong_sites": diff, "edits": len(changed)}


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
