# Nosana canary runbook (ready; blocked on login + credits)

Spend gate: free hackathon credits only. If the dashboard asks for a card, deposit or top-up, STOP and ask Alex.

## Markets (public list, dashboard.k8s.prd.nos.ci/api/markets, read 2026-12-15 20:35 PT)
| Use | Market | Address |
|---|---|---|
| Primary | NVIDIA 4090 (PREMIUM) | `97G9NnvBDQ2WpKu6fasoMsAKmfj63C9rhysJnkeWodAf` |
| Fallback | NVIDIA 3090 (PREMIUM) | `CA5pMpqkYFKtme7K31pNB1s62X2SdhEv1nN9RdxKCpuQ` |
Both are 24 GB class; the model is 16.8 GB of weights plus an 8192 context.

## Steps
1. deploy.nosana.com > Deployments > Create. Paste `nosana/ollama-qwen38-27b.json`.
   UNVERIFIED until the dashboard validator accepts it: `entrypoint` and `meta.system_requirements` keys.
   If rejected, drop `meta.system_requirements` first (the market already fixes the GPU).
2. Configure > Deployment Configuration: Strategy **Simple**, Replica Count **1**, Container Timeout **2 h**.
3. Market: primary above. Launch. Record the deployment id and the exposed URL `https://<id>.node.k8s.prd.nos.ci`.
4. Watch the job log for `SLB_PULL_OK`, `SLB_MANIFEST`, `SLB_GGUF`, `SLB_READY`. The two hashes must equal
   `nosana/PINS.json` (`manifest_sha256`, `gguf_sha256`). Save the log to `runs/nosana-canary/job.log`.
5. `SLB_OLLAMA_URL=https://<id>.node.k8s.prd.nos.ci nosana/canary.sh 10`
   (preflight refuses on any pin mismatch, then 10 items twice, then byte compare vs the local timing run).
6. **Stop the deployment the minute `CANARY_DONE` prints.** Confirm it shows stopped; record credit balance before/after
   (internal only, never in a post).

## What the canary answers
| Question | File |
|---|---|
| Remote byte determinism across two passes | `runs/nosana-canary/compare.r1-r2.jsonl` |
| Byte agreement M4 Pro vs Nosana | `runs/nosana-canary/compare.local-r1.jsonl` |
| Remote accuracy on the same items | `runs/nosana-canary/graded.r1.jsonl` |
| Remote tokens/s and wall time | `runs/nosana-canary/run.log` |
