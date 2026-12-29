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


def check(obj, gt):
    if set(obj) != {"cells", "analyzer"} or type(obj["analyzer"]) is not int:
        reject()
    rows = obj["cells"]
    if type(rows) is not list or len(rows) != 400 or not all(integers(row,5) for row in rows):
        reject()
    wrong = sum(x != y for x,y in zip(rows,gt["cells"]))
    optimal = obj["analyzer"] == gt["analyzer"]
    return not wrong and optimal, {"mismatched_cells": wrong, "optimal": optimal}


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
