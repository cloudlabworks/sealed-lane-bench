"""Sealed Lane Bench question generator v1 (stdlib only).

Deterministic: the same seed bytes always yield the same items. Every item carries
its own oracle answer computed by a program, never by a model.

Families and levels:
  arith_word  L1 2-5 steps, one store | L2 6-9 steps, adds percentages
              L3 9-12 steps, two stores with transfers between them
  code_output random program composer; L1 ~4 statements, L2 ~8 with nesting,
              L3 ~12 with helper functions, recursion, dicts and strings
  graph_path  L1 6-8 nodes undirected | L2 10-14 nodes undirected, shuffled edge list
              L3 12-16 nodes directed. L2/L3 prefer pairs where the fewest-hops path
              is NOT the cheapest path (a trap for greedy reasoning).

Usage: python3 -I generate.py <seed_hex> <family:level=count> [...] > items.jsonl
  e.g. python3 -I generate.py ab12 arith_word:2=3 code_output:3=4 graph_path:2=3
"""
import hashlib
import heapq
import json
import random
import subprocess
import sys

VERSION = "slb/v1"
PROMPT_SUFFIX = (
    "\n\nWork it out, then end your reply with one final line of the form\n"
    "#### <integer>\n"
    "with nothing else on that line."
)


def rng_for(seed: bytes, family: str, level: int, idx: int) -> random.Random:
    tag = f"{VERSION}|".encode() + seed + f"|{family}|L{level}|{idx}".encode()
    return random.Random(int.from_bytes(hashlib.sha256(tag).digest(), "big"))


# ---------- arith_word ----------
NOUNS = ["apples", "bolts", "tickets", "books", "seedlings", "cables", "jars", "stamps",
         "batteries", "tiles", "notebooks", "valves", "candles", "spools"]
PLACES = ["warehouse", "school library", "hardware store", "greenhouse", "print shop",
          "bakery", "repair depot", "pottery studio", "bike shop", "community kitchen"]


def arith_word(r: random.Random, level: int) -> dict:
    noun = r.choice(NOUNS)
    nloc = 2 if level == 3 else 1
    names = r.sample(PLACES, nloc)
    held = [r.randint(40, 400) for _ in range(nloc)]
    steps = {1: (2, 5), 2: (6, 9), 3: (9, 12)}[level]
    if nloc == 1:
        lines = [f"A {names[0]} starts the week with {held[0]} {noun}."]
    else:
        lines = [f"A {names[0]} starts the week with {held[0]} {noun}, and a {names[1]} "
                 f"starts with {held[1]} {noun}."]
    doubles = 0
    ops = ["crates", "give", "double", "split"] + (["percent"] if level >= 2 else []) + \
          (["transfer", "transfer"] if nloc == 2 else [])
    for _ in range(r.randint(*steps)):
        i = r.randrange(nloc)
        who = "It" if nloc == 1 else f"The {names[i]}"
        op = r.choice(ops)
        if op == "double" and (doubles >= 2 or held[i] > 2000):
            op = "crates"
        if op in ("give", "transfer", "percent", "split") and held[i] < 4:
            op = "crates"  # never let a store go negative or divide a near-empty stock
        if op == "crates":
            k, each = r.randint(2, 9), r.randint(3, 25)
            held[i] += k * each
            lines.append(f"{who} receives {k} crates with {each} {noun} in each crate.")
        elif op == "give":
            s = r.randint(1, max(1, held[i] // 2))
            held[i] -= s
            lines.append(f"{who} then gives away {s} {noun}.")
        elif op == "double":
            doubles += 1
            held[i] *= 2
            lines.append(f"{who} gets a delivery equal to everything it currently holds.")
        elif op == "split":
            parts = [d for d in range(2, 7) if held[i] % d == 0]
            if parts and held[i] > 0:
                p = r.choice(parts)
                held[i] //= p
                lines.append(f"{who} splits its {noun} evenly into {p} groups, keeps one "
                             f"group and ships the rest to other branches.")
            else:
                s = r.randint(1, 9)
                held[i] += s
                lines.append(f"A customer returns {s} {noun} to the {names[i]}.")
        elif op == "percent":
            ps = [p for p in (10, 20, 25, 50, 75) if held[i] * p % 100 == 0 and held[i] > 0]
            if ps:
                p = r.choice(ps)
                held[i] -= held[i] * p // 100
                lines.append(f"{who} sells {p}% of the {noun} it holds.")
            else:
                s = r.randint(2, 12)
                held[i] += s
                lines.append(f"{who} finds {s} more {noun} in the back room.")
        else:  # transfer, two stores only
            j = 1 - i
            t = r.randint(1, max(1, held[i] // 2))
            held[i] -= t
            held[j] += t
            lines.append(f"The {names[i]} sends {t} {noun} to the {names[j]}.")
    if nloc == 1:
        lines.append(f"How many {noun} does it hold at the end?")
        ans = held[0]
    else:
        q = r.choice(["together", "first", "second"])
        if q == "together":
            lines.append(f"How many {noun} do the two hold together at the end?")
            ans = held[0] + held[1]
        else:
            k = 0 if q == "first" else 1
            lines.append(f"How many {noun} does the {names[k]} hold at the end?")
            ans = held[k]
    return {"prompt": " ".join(lines) + PROMPT_SUFFIX, "answer": ans}


# ---------- code_output: random program composer, oracle = real stdout ----------
WORDS = ["cloud", "lab", "works", "tame", "metal", "glass", "river", "kiln", "cedar",
         "ember", "otter", "quartz"]
LOOPVARS = ["i", "j", "k"]


def _simple(r, loopvars, feats):
    a, b = r.sample(["a", "b", "c"], 2)
    K = r.randint(2, 9)
    lv = loopvars[-1] if loopvars else None
    choices = [
        lambda: f"{a} = ({a} * {K} + {b}) % {r.choice([97, 101, 89, 53])}",
        lambda: f"{a} = {a} + {b} - {K}",
        lambda: f"{a} = max({a}, {b}) - min({a}, {K})",
        lambda: f"{a} += {b} // {K}",
        lambda: f"xs.append({a} % {K + 3})",
        lambda: f"{a} += len(xs)",
        lambda: f"{a} = sum(xs[-{K % 4 + 1}:]) + {b} % {K}",
    ]
    if lv:
        choices += [lambda: f"{a} += {lv} * {K}", lambda: f"{a} -= {lv} % {K}",
                    lambda: f"xs.append({lv} + {a} % {K})"]
    if "dict" in feats:
        choices.append(lambda: f"d[{a} % 5] = d.get({a} % 5, 0) + {K}")
    if "str" in feats:
        choices += [lambda: f"s = s[{K % 5 + 1}:] + s[:{K % 5 + 1}]",
                    lambda: f"{a} += s.count({r.choice('aeiorlt')!r})",
                    lambda: f"{a} += s.find({r.choice('aeiorlt')!r})"]
    if "func" in feats:
        choices += [lambda: f"{a} = f({a}) + {b} % {K}", lambda: f"{a} += f({b} % 7)"]
    if "rec" in feats:
        choices.append(lambda: f"{a} += g({b} % 6 + 1)")
    return r.choice(choices)()


def _block(r, n, depth, loopvars, feats, budget):
    out = []
    for _ in range(n):
        roll = r.random()
        if depth > 0 and roll < 0.30 and len(loopvars) < 3:
            lv = LOOPVARS[len(loopvars)]
            lo = r.randint(0, 4)
            span = r.randint(2, 6 if budget[0] < 30 else 3)
            budget[0] *= span
            out.append(f"for {lv} in range({lo}, {lo + span}):")
            out += ["    " + x for x in _block(r, r.randint(1, 3), depth - 1, loopvars + [lv],
                                                feats, budget)]
            budget[0] //= span
        elif depth > 0 and roll < 0.50:
            a, b = r.sample(["a", "b", "c"], 2)
            cond = r.choice([f"{a} > {b}", f"{a} % {r.randint(2, 5)} == 0",
                             f"len(xs) > {r.randint(1, 4)}"])
            out.append(f"if {cond}:")
            out += ["    " + x for x in _block(r, r.randint(1, 2), depth - 1, loopvars, feats,
                                                budget)]
            if r.random() < 0.6:
                out.append("else:")
                out += ["    " + x for x in _block(r, 1, depth - 1, loopvars, feats, budget)]
        elif depth > 0 and roll < 0.58:
            a, b = r.sample(["a", "b", "c"], 2)
            out.append(f"if {a} < {b}:")
            out.append(f"    {a}, {b} = {b}, {a}")
        else:
            out.append(_simple(r, loopvars, feats))
    return out


def _prog(r: random.Random, level: int) -> str:
    n, depth, nfeat = {1: (4, 1, 0), 2: (7, 2, 1), 3: (9, 2, 3)}[level]
    feats = set(r.sample(["dict", "str", "func", "rec"], nfeat))
    head = []
    if "func" in feats:
        head.append(f"def f(x):\n    return (x * {r.randint(2, 7)} + {r.randint(1, 9)}) "
                    f"% {r.randint(11, 31)}")
    if "rec" in feats:
        head.append(f"def g(n):\n    return 1 if n <= 1 else g(n - 1) + n % {r.randint(2, 5)}")
    init = [f"a, b, c = {r.randint(1, 30)}, {r.randint(1, 30)}, {r.randint(1, 30)}", "xs = []"]
    if "dict" in feats:
        init.append("d = {}")
    if "str" in feats:
        init.append(f"s = {''.join(r.sample(WORDS, 3))!r}")
    body = _block(r, n, depth, [], feats, [1])
    tail = r.choice(["a + b - c + sum(xs)", "a * 2 - b + c + len(xs)",
                     "(a + b + c) % 1000 + sum(xs[:3])", "a - b * 2 + c + max(xs + [0])"])
    if "dict" in feats:
        tail += " + sum(d.values())"
    return "\n".join(head + init + body + [f"print({tail})"])


TRACER = (
    "import sys\n"
    "src = sys.stdin.read()\n"
    "n = [0]\n"
    "def t(frame, event, arg):\n"
    "    if frame.f_code.co_filename == '<p>' and event == 'line':\n"
    "        n[0] += 1\n"
    "    return t\n"
    "code = compile(src, '<p>', 'exec')\n"
    "sys.settrace(t)\n"
    "exec(code, {'__name__': '__main__'})\n"
    "sys.settrace(None)\n"
    "sys.stderr.write(str(n[0]))\n"
)
TRACE_BUDGET = {1: (6, 20), 2: (25, 60), 3: (60, 120)}  # executed lines, min..max


def run_oracle(code: str):
    """Return (stdout integer, executed line count). Runs in an isolated interpreter."""
    out = subprocess.run([sys.executable, "-I", "-c", TRACER], input=code, capture_output=True,
                         text=True, timeout=5, check=True)
    return int(out.stdout.strip()), int(out.stderr.strip())


def code_output(r: random.Random, level: int) -> dict:
    lo, hi = TRACE_BUDGET[level]
    for _ in range(200):  # deterministic rejection sampling on the same rng
        code = _prog(r, level)
        ans, trace = run_oracle(code)
        if lo <= trace <= hi:
            break
    else:
        raise RuntimeError(f"no program within trace budget for L{level}")
    prompt = ("What does this Python program print? It uses no imports and no input.\n\n"
              f"```python\n{code}\n```" + PROMPT_SUFFIX)
    return {"prompt": prompt, "answer": ans, "code": code, "trace_lines": trace}


# ---------- graph_path: weighted shortest path, oracle = Dijkstra ----------
def _dijkstra(adj, s):
    dist, pq = {s: 0}, [(0, s)]
    while pq:
        d, x = heapq.heappop(pq)
        if d > dist.get(x, 1 << 30):
            continue
        for y, w in adj[x]:
            if d + w < dist.get(y, 1 << 30):
                dist[y] = d + w
                heapq.heappush(pq, (d + w, y))
    return dist


def _bfs(adj, s):
    """Hop count, plus the cheapest weight among fewest-hop paths."""
    hops, wt, frontier = {s: 0}, {s: 0}, [s]
    while frontier:
        nxt = []
        for x in frontier:
            for y, w in adj[x]:
                if y not in hops:
                    hops[y] = hops[x] + 1
                    wt[y] = wt[x] + w
                    nxt.append(y)
                elif hops[y] == hops[x] + 1:
                    wt[y] = min(wt[y], wt[x] + w)
        frontier = nxt
    return hops, wt


def graph_path(r: random.Random, level: int) -> dict:
    for _ in range(50):  # regenerate until a valid (start, end) pair exists
        it = _graph_once(r, level)
        if it:
            return it
    raise RuntimeError(f"no valid graph for L{level}")


def _graph_once(r: random.Random, level: int):
    lo, hi, wmax, directed = {1: (6, 8, 9, False), 2: (10, 14, 20, False),
                              3: (12, 16, 25, True)}[level]
    n = r.randint(lo, hi)
    nodes = [chr(ord("A") + i) for i in range(n)]
    order = nodes[:]
    r.shuffle(order)
    edges = {}
    key = (lambda u, v: (u, v)) if directed else (lambda u, v: tuple(sorted((u, v))))
    for i in range(1, n):  # random spanning tree, oriented outward from order[0] if directed
        u, v = order[r.randrange(i)], order[i]
        edges[key(u, v)] = r.randint(1, wmax)
    for _ in range(r.randint(n if level > 1 else 2, 2 * n if level > 1 else n)):
        u, v = r.sample(nodes, 2)
        edges.setdefault(key(u, v), r.randint(1, wmax))
    adj = {x: [] for x in nodes}
    for (u, v), w in edges.items():
        adj[u].append((v, w))
        if not directed:
            adj[v].append((u, w))
    min_hops = 2 if level == 1 else 3
    pairs, traps = [], []
    for s in nodes:
        hops, hopwt = _bfs(adj, s)
        dist = _dijkstra(adj, s)
        for t in nodes:
            if t == s or t not in hops or (not directed and t < s) or hops[t] < min_hops:
                continue
            pairs.append((s, t, dist[t]))
            if hopwt[t] > dist[t]:
                traps.append((s, t, dist[t]))
    if not pairs:
        return None
    s, t, ans = r.choice(traps if (level > 1 and traps) else pairs)
    sep = "->" if directed else "-"
    edge_lines = [f"{u}{sep}{v}: {w}" for (u, v), w in edges.items()]
    if level == 1:
        edge_lines.sort()
    else:
        r.shuffle(edge_lines)
    kind = ("A directed graph has these weighted edges (an edge X->Y can only be used "
            "from X to Y):\n") if directed else "An undirected graph has these weighted edges:\n"
    prompt = (kind + "\n".join(edge_lines) +
              f"\n\nWhat is the total weight of the shortest path from {s} to {t}?" + PROMPT_SUFFIX)
    return {"prompt": prompt, "answer": ans}


FAMILIES = {"arith_word": arith_word, "code_output": code_output, "graph_path": graph_path}


def parse_spec(spec: str):
    fam, rest = spec.split(":")
    level, count = rest.split("=")
    assert fam in FAMILIES and level in ("1", "2", "3"), spec
    return fam, int(level), int(count)


def generate(seed: bytes, specs: list) -> list:
    items = []
    for fam, level, n in specs:
        for i in range(n):
            it = FAMILIES[fam](rng_for(seed, fam, level, i), level)
            it.update({"id": f"{fam}-L{level}-{i:03d}", "family": fam, "level": level,
                       "gen": VERSION})
            items.append(it)
    return items


if __name__ == "__main__":
    seed = bytes.fromhex(sys.argv[1])
    for it in generate(seed, [parse_spec(s) for s in sys.argv[2:]]):
        print(json.dumps(it, sort_keys=True))
