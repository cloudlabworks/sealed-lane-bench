"""Run items against a local Ollama model with frozen decoding; write raw outputs.

Usage: python3 -I run_local.py <model> items.jsonl outputs.jsonl
Decoding is frozen here and goes into the manifest verbatim.
"""
import json
import os
import sys
import time
import urllib.request

# Remote lane: SLB_OLLAMA_URL=https://<id>.node.k8s.prd.nos.ci (same code path, same decoding).
OLLAMA = os.environ.get("SLB_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
# v1.1: num_predict 4096 from runs/budget-test (v1 3072, v0 1536). Truncation = wrong.
# num_ctx 8192 covers the longest L3 prompt (~1.2k tokens) plus 4096 of output.
DECODING = {"temperature": 0, "top_k": 1, "top_p": 1, "min_p": 0, "seed": 42,
            "num_ctx": 8192, "num_predict": 4096}
# Local lane bypasses the egress proxy; the remote lane goes through the environment's proxy.
def _remote_opener():
    # The egress proxy re-signs TLS; CLT Python ignores SSL_CERT_FILE, so load it explicitly.
    import ssl
    ca = os.environ.get("SSL_CERT_FILE")
    ctx = ssl.create_default_context(cafile=ca) if ca else ssl.create_default_context()
    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))


NO_PROXY = (urllib.request.build_opener(urllib.request.ProxyHandler({}))
            if OLLAMA.startswith("http://127.0.0.1") else _remote_opener())


def post(path, body, timeout=900):
    req = urllib.request.Request(OLLAMA + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with NO_PROXY.open(req, timeout=timeout) as r:
        return json.loads(r.read())


def main(model, items_path, out_path, num_predict=None, num_ctx=None):
    opts = dict(DECODING)
    if num_predict:  # experiment override only; recorded on every output row
        opts["num_predict"] = int(num_predict)
    if num_ctx:
        opts["num_ctx"] = int(num_ctx)
    with open(out_path, "w") as out:
        for item in map(json.loads, open(items_path)):
            t0 = time.time()
            r = post("/api/chat", {"model": model, "stream": False, "think": False,
                                   "options": opts,
                                   "messages": [{"role": "user", "content": item["prompt"]}]})
            rec = {"id": item["id"], "model": model, "lane": OLLAMA, "options": opts, "response": r["message"]["content"],
                   "done_reason": r.get("done_reason"), "eval_count": r.get("eval_count"),
                   "eval_duration_ns": r.get("eval_duration"),
                   "prompt_eval_duration_ns": r.get("prompt_eval_duration"),
                   "load_duration_ns": r.get("load_duration"), "wall_s": round(time.time() - t0, 2)}
            out.write(json.dumps(rec, sort_keys=True) + "\n")
            out.flush()
            tps = rec["eval_count"] / (rec["eval_duration_ns"] / 1e9) if rec["eval_duration_ns"] else 0
            print(f"{item['id']} {rec['done_reason']} {rec['eval_count']} tok {tps:.1f} tok/s "
                  f"{rec['wall_s']}s", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:6])
