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
    if set(obj) != {"patch", "pairs", "shells"} or type(obj["patch"]) is not list:
        reject()
    if not integers(obj["pairs"], 3) or not integers(obj["shells"], 13):
        reject()
    types = gt["initial"].copy()
    changed = set()
    for line in obj["patch"]:
        if type(line) is not str:
            reject()
        match = re.fullmatch(r"set atom ([1-9][0-9]{0,4}) type ([123])", line)
        if not match:
            reject()
        i, value = map(int, match.groups())
        if i > len(types) or i in changed or types[i-1] == value:
            reject()
        types[i-1] = value
        changed.add(i)
    bad = sum(a != b for a, b in zip(types, gt["target"]))
    audit = all(obj[key] == gt[key] for key in ("pairs", "shells"))
    return bad == 0 and audit, {"wrong_sites": bad, "audit": audit}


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
