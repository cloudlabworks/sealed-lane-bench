"""Seal validity check: the Arweave L1 block holding the manifest must be 10+ min before unlock,
confirmed on two independently operated gateways. Writes <sealdir>/validity.json.

  python3 -I seal/validity.py <sealdir>            one check, exit 0 valid / 1 pending / 2 invalid
  python3 -I seal/validity.py <sealdir> --watch    poll every 10 min until valid, invalid or unlock
"""
import calendar
import json
import os
import ssl
import sys
import time
import urllib.request

GATEWAYS = ["https://arweave.net/graphql", "https://vilenarios.com/graphql"]
MARGIN_S = 600
Q = '{ transaction(id:"%s") { id block { height timestamp } bundledIn { id } } }'
CTX = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or None)


def lookup(url, txid):
    req = urllib.request.Request(url, data=json.dumps({"query": Q % txid}).encode(),
                                 headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
            return (json.loads(r.read()).get("data") or {}).get("transaction")
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:160]}


def check(sealdir):
    man = json.load(open(os.path.join(sealdir, "manifest.json")))
    ar = json.load(open(os.path.join(sealdir, "arweave.json")))
    unlock = calendar.timegm(time.strptime(man["drand"]["unlock_utc"], "%Y-%m-%dT%H:%M:%SZ"))
    rec = {"checked_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "unlock_utc": man["drand"]["unlock_utc"],
           "margin_s": MARGIN_S, "gateways": {}}
    blocks = []
    for gw in GATEWAYS:
        tx = {k: lookup(gw, ar[k]) for k in ("manifest_tx", "ciphertext_tx")}
        rec["gateways"][gw] = tx
        b = [(t or {}).get("block") for t in tx.values()]
        blocks.append(b if all(b) else None)
    if all(blocks):
        latest = max(x["timestamp"] for bl in blocks for x in bl)
        heights = {x["height"] for bl in blocks for x in bl}
        rec["block_heights"] = sorted(heights)
        rec["latest_block_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(latest))
        rec["lead_s"] = int(unlock - latest)
        rec["verdict"] = "valid" if unlock - latest >= MARGIN_S else "invalid"
    else:
        rec["verdict"] = "invalid" if time.time() > unlock - MARGIN_S else "pending"
    with open(os.path.join(sealdir, "validity.json"), "w") as f:
        f.write(json.dumps(rec, indent=2, sort_keys=True) + "\n")
    print(rec["checked_utc"], rec["verdict"], rec.get("block_heights", ""), flush=True)
    return {"valid": 0, "pending": 1, "invalid": 2}[rec["verdict"]]


if __name__ == "__main__":
    d = sys.argv[1]
    rc = check(d)
    while "--watch" in sys.argv and rc == 1:
        time.sleep(600)
        rc = check(d)
    sys.exit(rc)
