"""Sealed Lane Bench question generator (stdlib only).

Deterministic: the same seed bytes always yield the same items. Every item carries
its own oracle answer computed by a program, never by a model.

Usage: python3 -I generate.py <seed_hex> <n_arith> <n_code> <n_graph> > items.jsonl
"""
import hashlib
import heapq
import json
import random
import subprocess
import sys

PROMPT_SUFFIX = (
    "\n\nWork it out, then end your reply with one final line of the form\n"
    "#### <integer>\n"
    "with nothing else on that line."
)


def rng_for(seed: bytes, family: str, idx: int) -> random.Random:
    h = hashlib.sha256(b"slb/v0|" + seed + b"|" + family.encode() + b"|" + str(idx).encode())
    return random.Random(int.from_bytes(h.digest(), "big"))


# ---------- arith_word: 2-5 step integer word problems ----------
NOUNS = ["apples", "bolts", "tickets", "books", "seedlings", "cables", "jars", "stamps"]
PLACES = ["a warehouse", "a school library", "a hardware store", "a greenhouse", "a print shop"]


def arith_word(r: random.Random) -> dict:
    noun, place = r.choice(NOUNS), r.choice(PLACES)
    total = r.randint(40, 400)
    lines = [f"{place.capitalize()} starts the week with {total} {noun}."]
    for _ in range(r.randint(2, 5)):
        op = r.choice(["crates", "sell", "double_back", "split"])
        if op == "crates":
            k, each = r.randint(2, 9), r.randint(3, 25)
            total += k * each
            lines.append(f"It receives {k} crates with {each} {noun} in each crate.")
        elif op == "sell":
            s = r.randint(1, max(1, total // 2))
            total -= s
            lines.append(f"It then gives away {s} {noun}.")
        elif op == "double_back":
            add = total
            total += add
            lines.append(f"A matching delivery arrives, equal to everything it currently holds.")
        else:  # split, keep integer
            parts = r.choice([d for d in range(2, 7) if total % d == 0] or [1])
            if parts == 1:
                s = r.randint(1, 9)
                total += s
                lines.append(f"A customer returns {s} {noun}.")
            else:
                total //= parts
                lines.append(
                    f"It splits everything evenly into {parts} branches and keeps one share."
                )
    lines.append(f"How many {noun} does it hold at the end?")
    return {"prompt": " ".join(lines) + PROMPT_SUFFIX, "answer": total}


# ---------- code_output: short pure-Python programs, oracle = real stdout ----------
def _prog(r: random.Random) -> str:
    kind = r.choice(["loop_acc", "list_ops", "nested", "while_collatz", "string_count"])
    if kind == "loop_acc":
        a, b, m = r.randint(2, 9), r.randint(5, 15), r.randint(3, 7)
        return (f"total = 0\nfor i in range({a}, {a + b}):\n"
                f"    if i % {m} == 0:\n        total += i * 2\n    else:\n        total -= 1\n"
                f"print(total)")
    if kind == "list_ops":
        xs = [r.randint(-9, 20) for _ in range(r.randint(5, 8))]
        k = r.randint(1, 3)
        return (f"xs = {xs}\nys = [x * {k} for x in xs if x > 0]\n"
                f"ys.sort(reverse=True)\nprint(sum(ys[:3]) - len(xs))")
    if kind == "nested":
        n, m = r.randint(3, 6), r.randint(2, 5)
        return (f"c = 0\nfor i in range({n}):\n    for j in range({m}):\n"
                f"        if (i + j) % 2 == 1:\n            c += i - j\nprint(c)")
    if kind == "while_collatz":
        n = r.randint(6, 40)
        return (f"n = {n}\nsteps = 0\nwhile n != 1:\n"
                f"    n = n // 2 if n % 2 == 0 else 3 * n + 1\n    steps += 1\nprint(steps)")
    words = ["cloud", "lab", "works", "tame", "metal", "glass", "river", "kiln"]
    s = " ".join(r.choice(words) for _ in range(r.randint(5, 9)))
    ch = r.choice("aeiolr")
    return f"s = {s!r}\nprint(sum(w.count({ch!r}) for w in s.split()) + len(s.split()))"


def run_oracle(code: str) -> int:
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True,
                         text=True, timeout=5, check=True)
    return int(out.stdout.strip())


def code_output(r: random.Random) -> dict:
    code = _prog(r)
    prompt = ("What does this Python program print? It uses no imports and no input.\n\n"
              f"```python\n{code}\n```" + PROMPT_SUFFIX)
    return {"prompt": prompt, "answer": run_oracle(code), "code": code}


# ---------- graph_path: weighted shortest path, oracle = Dijkstra ----------
def graph_path(r: random.Random) -> dict:
    n = r.randint(6, 8)
    nodes = [chr(ord("A") + i) for i in range(n)]
    edges = {}
    order = nodes[:]
    r.shuffle(order)
    for i in range(1, n):  # random spanning tree keeps it connected
        u, v = order[i], order[r.randrange(i)]
        edges[frozenset((u, v))] = r.randint(1, 9)
    for _ in range(r.randint(2, n)):
        u, v = r.sample(nodes, 2)
        edges.setdefault(frozenset((u, v)), r.randint(1, 9))
    adj = {x: [] for x in nodes}
    for e, w in edges.items():
        u, v = tuple(e)
        adj[u].append((v, w))
        adj[v].append((u, w))

    def bfs_hops(s):
        d, q = {s: 0}, [s]
        for x in q:
            for y, _ in adj[x]:
                if y not in d:
                    d[y] = d[x] + 1
                    q.append(y)
        return d

    pairs = [(s, t) for s in nodes for t in nodes if s < t and bfs_hops(s)[t] >= 2]
    s, t = r.choice(pairs)
    dist, pq = {s: 0}, [(0, s)]
    while pq:
        d, x = heapq.heappop(pq)
        if d > dist.get(x, 1 << 30):
            continue
        for y, w in adj[x]:
            if d + w < dist.get(y, 1 << 30):
                dist[y] = d + w
                heapq.heappush(pq, (d + w, y))
    edge_lines = sorted(f"{min(tuple(e))}-{max(tuple(e))}: {w}" for e, w in edges.items())
    prompt = ("An undirected graph has these weighted edges:\n" + "\n".join(edge_lines) +
              f"\n\nWhat is the total weight of the shortest path from {s} to {t}?" + PROMPT_SUFFIX)
    return {"prompt": prompt, "answer": dist[t]}


FAMILIES = {"arith_word": arith_word, "code_output": code_output, "graph_path": graph_path}


def generate(seed: bytes, counts: dict) -> list:
    items = []
    for fam, n in counts.items():
        for i in range(n):
            it = FAMILIES[fam](rng_for(seed, fam, i))
            it.update({"id": f"{fam}-{i:03d}", "family": fam})
            items.append(it)
    return items


if __name__ == "__main__":
    seed = bytes.fromhex(sys.argv[1])
    counts = dict(zip(FAMILIES, map(int, sys.argv[2:5])))
    for it in generate(seed, counts):
        print(json.dumps(it, sort_keys=True))
