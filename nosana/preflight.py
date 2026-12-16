"""Refuse to run unless the remote Ollama serves the pinned runtime and model manifest.

Usage: SLB_OLLAMA_URL=https://<id>.node.k8s.prd.nos.ci python3 -I nosana/preflight.py
Exit 0 = pinned match; 1 = mismatch (do not run); 2 = unreachable.
Pins come from nosana/PINS.json, measured on the M4 Pro lane.
"""
import json
import os
import sys
import urllib.request

PINS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "PINS.json")))
URL = os.environ.get("SLB_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
def _remote_opener():
    # The egress proxy re-signs TLS; CLT Python ignores SSL_CERT_FILE, so load it explicitly.
    import ssl
    ca = os.environ.get("SSL_CERT_FILE")
    ctx = ssl.create_default_context(cafile=ca) if ca else ssl.create_default_context()
    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))


OPEN = (urllib.request.build_opener(urllib.request.ProxyHandler({}))
        if URL.startswith("http://127.0.0.1") else _remote_opener())


def get(path):
    with OPEN.open(URL + path, timeout=30) as r:
        return json.loads(r.read())


def main():
    try:
        ver = get("/api/version")["version"]
        tags = get("/api/tags")["models"]
    except Exception as ex:  # noqa: BLE001
        print(f"UNREACHABLE {URL}: {ex}")
        return 2
    m = next((t for t in tags if t["name"] == PINS["model"]), None)
    checks = {
        "runtime": (ver, PINS["ollama_version"]),
        "manifest_digest": (m and m["digest"], PINS["manifest_sha256"]),
    }
    ok = True
    for k, (got, want) in checks.items():
        hit = got == want
        ok &= hit
        print(f"{k}: {'OK' if hit else 'MISMATCH'} got={got} want={want}")
    print("PREFLIGHT=" + ("ok" if ok else "mismatch"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
