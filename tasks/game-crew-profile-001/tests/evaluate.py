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
    if set(obj) != {"A", "B"}:
        reject()
    summary = {}
    for name in gt:
        row = obj[name]
        if type(row) is not dict or set(row) != set(gt[name]):
            reject()
        if not integers(row["finish"], 20) or not integers(row["rows"], 16):
            reject()
        if any(type(row[k]) is not str for k in ("events", "profiles")):
            reject()
        summary[name] = [k for k in row if row[k] != gt[name][k]]
    return not any(summary.values()), {"mismatched_fields": summary}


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
