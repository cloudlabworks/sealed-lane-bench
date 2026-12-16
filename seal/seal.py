"""Seal the exam seed to a future drand quicknet round (tlock). Stdlib + bin/tle.

  python3 -I seal/seal.py dryrun                  round trip on a throwaway seed, unlock ~90 s out
  python3 -I seal/seal.py seal --hours 24 OUTDIR  REAL seal: new 32-byte seed, never written in plaintext
  python3 -I seal/seal.py open OUTDIR             after unlock: decrypt, regenerate items, check hashes

The seed exists only in this process's memory and on tle's stdin; nobody (us included) can read the
exam before the round. The exam spec, code hashes, pins and decoding go into OUTDIR/manifest.json.
Publishing (Arweave upload of seed.tle + manifest.json) is a separate, Alex-gated step: seal/upload.mjs.
"""
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TLE = os.path.join(ROOT, "bin", "tle")
CHAIN = "52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971"  # quicknet
DRAND = ["https://api.drand.sh", "https://drand.cloudflare.com"]
# Exam spec: fixed before sealing. Size set from runs/timing-4096 (see State in the design file).
# Single source: slb/EXAM_SPEC (frozen 120 items, 8:16:16 per family, commit e3f2483).
# SLB_EXAM_SPEC overrides only for dry runs; the manifest records whichever was used.
with open(os.path.join(ROOT, "slb", "EXAM_SPEC")) as _f:
    EXAM_SPEC = os.environ.get("SLB_EXAM_SPEC", _f.read().strip())
CODE = ["slb/generate.py", "slb/grade.py", "slb/run_local.py", "slb/compare.py", "nosana/PINS.json",
        "nosana/ollama-qwen38-27b.json", "nosana/preflight.py"]
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def info():
    for base in DRAND:
        try:
            with DIRECT.open(f"{base}/{CHAIN}/info", timeout=15) as r:
                return json.loads(r.read()), base
        except Exception:  # noqa: BLE001
            continue
    raise SystemExit("drand unreachable on both endpoints")


def round_at(t, inf):
    return int((t - inf["genesis_time"]) // inf["period"]) + 1


def sha(path):
    return hashlib.sha256(open(os.path.join(ROOT, path), "rb").read()).hexdigest()


def tle(args, data):
    r = subprocess.run([TLE, *args], input=data, capture_output=True)
    if r.returncode:
        raise SystemExit(f"tle failed: {r.stderr.decode()[-300:]}")
    return r.stdout


def generate(seed_hex, spec):
    r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "slb/generate.py"), seed_hex, *spec.split()],
                       capture_output=True, check=True)
    return r.stdout


def dryrun():
    inf, base = info()
    rnd = round_at(time.time() + 90, inf)
    seed = os.urandom(32)
    ct = tle(["-e", "-c", CHAIN, "-r", str(rnd), "--armor"], seed.hex().encode())
    print(f"sealed throwaway seed to round {rnd} via {base}; ciphertext {len(ct)} B")
    early = subprocess.run([TLE, "-d"], input=ct, capture_output=True)
    print(f"decrypt before unlock: rc={early.returncode} (expect nonzero) {early.stderr.decode().strip()[:120]}")
    unlock = inf["genesis_time"] + (rnd - 1) * inf["period"]
    time.sleep(max(0, unlock - time.time()) + 8)
    pt = tle(["-d"], ct).decode().strip()
    ok = pt == seed.hex() and early.returncode != 0
    print("DRYRUN=" + ("ok" if ok else "fail"))
    return 0 if ok else 1


def seal(hours, outdir):
    if not EXAM_SPEC:
        raise SystemExit("set SLB_EXAM_SPEC (e.g. 'arith_word:1=10 ...'); it is frozen into the manifest")
    os.makedirs(outdir, exist_ok=False)  # never overwrite a seal
    inf, base = info()
    rnd = round_at(time.time() + hours * 3600, inf)
    seed = os.urandom(32)
    ct = tle(["-e", "-c", CHAIN, "-r", str(rnd), "--armor"], seed.hex().encode())
    del seed  # plaintext never written; only ciphertext leaves this process
    open(os.path.join(outdir, "seed.tle"), "wb").write(ct)
    git = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    man = {
        "bench": "sealed-lane-bench", "manifest_version": 1, "sealed_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "drand": {"chain_hash": CHAIN, "round": rnd, "unlock_utc": time.strftime(
            "%Y-%m-%dT%H:%M:%SZ", time.gmtime(inf["genesis_time"] + (rnd - 1) * inf["period"])), "endpoint": base},
        "ciphertext_sha256": hashlib.sha256(ct).hexdigest(), "exam_spec": EXAM_SPEC, "git_head": git,
        "code_sha256": {p: sha(p) for p in CODE},
        "pins": json.load(open(os.path.join(ROOT, "nosana/PINS.json"))),
        "decoding": "slb/run_local.py DECODING (hash above)",
        "reporting_rule": "Every batch is reported. Truncated or unparseable = wrong. No reruns of failed items.",
        "validity_rule": "Valid only if the Arweave L1 block holding this manifest is 10+ min before unlock, checked on two gateways.",
    }
    open(os.path.join(outdir, "manifest.json"), "w").write(json.dumps(man, indent=2, sort_keys=True) + "\n")
    print(json.dumps(man["drand"]), "ciphertext_sha256", man["ciphertext_sha256"])
    return 0


def open_(outdir):
    man = json.load(open(os.path.join(outdir, "manifest.json")))
    ct = open(os.path.join(outdir, "seed.tle"), "rb").read()
    assert hashlib.sha256(ct).hexdigest() == man["ciphertext_sha256"], "ciphertext hash mismatch"
    for p, h in man["code_sha256"].items():
        assert sha(p) == h, f"code changed since seal: {p}"
    seed_hex = tle(["-d"], ct).decode().strip()
    items = generate(seed_hex, man["exam_spec"])
    open(os.path.join(outdir, "seed.txt"), "w").write(seed_hex + "\n")
    open(os.path.join(outdir, "items.jsonl"), "wb").write(items)
    print(f"opened: {len(items.splitlines())} items, items sha256 {hashlib.sha256(items).hexdigest()}")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["dryrun"]:
        sys.exit(dryrun())
    if a[:1] == ["seal"] and len(a) == 4 and a[1] == "--hours":
        sys.exit(seal(float(a[2]), a[3]))
    if a[:1] == ["open"] and len(a) == 2:
        sys.exit(open_(a[1]))
    print(__doc__)
    sys.exit(2)
