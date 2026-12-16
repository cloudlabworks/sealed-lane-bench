"""Byte agreement between two output files (same items, any lanes).

Usage: python3 -I slb/compare.py A.jsonl B.jsonl [--ids N]
Prints one JSON row per shared item and a summary line. Compares the raw response bytes (UTF-8)
and, separately, the parsed final answers (a byte split can still reach the same answer).
first_diff = index of the first differing byte, or null when identical.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grade import parse  # noqa: E402  same parser as grading


def load(p):
    return {r["id"]: r for r in map(json.loads, open(p))}


def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return None if len(a) == len(b) else min(len(a), len(b))


def main(pa, pb, *rest):
    a, b = load(pa), load(pb)
    ids = [i for i in a if i in b]
    if rest and rest[0] == "--ids":
        ids = ids[: int(rest[1])]
    same = ans_same = 0
    for i in ids:
        ra, rb = a[i]["response"].encode(), b[i]["response"].encode()
        d = first_diff(ra, rb)
        same += d is None
        pa_, pb_ = parse(a[i]["response"]), parse(b[i]["response"])
        ans_same += pa_ == pb_
        print(json.dumps({"id": i, "identical": d is None, "first_diff": d, "answer_a": pa_, "answer_b": pb_, "answer_same": pa_ == pb_, "len_a": len(ra), "len_b": len(rb),
                          "sha_a": hashlib.sha256(ra).hexdigest()[:16], "sha_b": hashlib.sha256(rb).hexdigest()[:16]}))
    print(f"SUMMARY identical {same}/{len(ids)} answers_same {ans_same}/{len(ids)}", file=sys.stderr)


if __name__ == "__main__":
    main(*sys.argv[1:])
