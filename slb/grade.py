"""Sealed Lane Bench grader (stdlib only, deterministic).

Rule: the last non-empty line, after stripping known runtime end markers, must be
`#### <integer>`. Unparseable = wrong. Truncated (done_reason == "length") = wrong.
SealedBench b2 lesson: llama.cpp appends `[end of text]` to the answer line, so the
end markers are stripped before parsing and the rule is fixed here, before sealing.

Usage: python3 -I grade.py items.jsonl outputs.jsonl > graded.jsonl  (summary on stderr)
"""
import json
import re
import sys

END_MARKERS = ["[end of text]", "<|im_end|>", "<|endoftext|>", "<|eot_id|>", "</s>",
               "<end_of_turn>"]
ANSWER_RE = re.compile(r"^####\s*(-?[\d,]+)\s*$")


def parse(text: str):
    t = text
    for m in END_MARKERS:
        t = t.replace(m, "")
    lines = [ln.strip() for ln in t.strip().splitlines() if ln.strip()]
    if not lines:
        return None, "empty"
    last = lines[-1].strip("*` ")  # tolerate markdown bold/code wrappers around the line
    m = ANSWER_RE.match(last)
    if not m:
        return None, "unparseable"
    try:
        return int(m.group(1).replace(",", "")), "ok"
    except ValueError:
        return None, "unparseable"


def grade(item: dict, out: dict) -> dict:
    if out.get("done_reason") == "length":
        got, status = None, "truncated"
    else:
        got, status = parse(out["response"])
    return {"id": item["id"], "family": item["family"], "level": item.get("level", 1),
            "answer": item["answer"],
            "got": got, "status": status, "correct": status == "ok" and got == item["answer"]}


if __name__ == "__main__":
    items = {j["id"]: j for j in map(json.loads, open(sys.argv[1]))}
    rows = [grade(items[o["id"]], o) for o in map(json.loads, open(sys.argv[2]))]
    for row in rows:
        print(json.dumps(row, sort_keys=True))
    groups = sorted({f"{r['family']}/L{r['level']}" for r in rows})
    for f in groups + ["ALL"]:
        rs = [r for r in rows if f == "ALL" or f"{r['family']}/L{r['level']}" == f]
        bad = {s: sum(r["status"] == s for r in rs) for s in ("unparseable", "truncated", "empty")}
        print(f"{f:16s} {sum(r['correct'] for r in rs)}/{len(rs)} correct  {bad}", file=sys.stderr)
