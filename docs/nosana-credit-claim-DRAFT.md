# Nosana credit claim: DRAFT, not submitted (2026-12-15)

Form: https://decentralizeai.tech/claim/nosana (read live 2026-12-15 20:15 PT).
Offer: free credits for the first 500 hackathon participants, one claim per team, approval by email,
credits only for Decentralize AI Hackathon work. Usage guide: set Deployment Strategy "Simple",
replica 1, short container timeout; billing runs on uptime.

## Why it is not submitted
| Field | Blocker |
|---|---|
| GitHub repository URL | `~/sealed-lane-bench` has no remote. A public repo is publishing (Art. II.4): Alex decides |
| Phone number | Not marked optional (only "Social links" is). Parent limit: no personal phone. Alex supplies a CLW number or says leave blank |
| Email | Should match the Nosana account under cloudlabworks. Which address is UNKNOWN to this worker |

## Field text (ready to paste)

**Project name:** Sealed Lane Bench

**Proposal description:**
Same model file, two kinds of hardware, one exam nobody can read in advance. Sealed Lane Bench runs
one pinned open-weight model (qwen3.8 27B, Q4_K_M GGUF, SHA-256 in the manifest) on an Apple M4 Pro
and on a rented Nosana GPU. The exam generator is sealed with tlock to a future drand round and the
ciphertext plus manifest go to Arweave before unlock, so the questions exist publicly but cannot be
read early, including by us. Grading is a deterministic program (arithmetic word problems, program
output tracing, graph shortest paths), no judge model. The headline measurement is byte agreement:
for each item, does the Nosana GPU produce the same bytes as Apple silicon at temperature 0 with a
fixed seed? Plus accuracy with confidence intervals per lane, tokens per second, and the operating
work (crashes, restarts, pin drift). A Round 1 winner explicitly left cross-hardware byte identity
untested; this measures it.

**Model / workload details:**
qwen3.8:27b Q4_K_M (16.8 GB GGUF), Ollama 0.33.3 pinned by image digest, 24 GB VRAM class
(RTX 3090/4090), num_ctx 8192, num_predict 4096, temp 0, seed 42. Canary: 10 items twice (~1 h of GPU),
then the sealed exam once (size set by the timing run, a few GPU hours). Simple strategy, replica 1,
stopped at completion.

**Deploy on Nosana:** Yes

**Team members:** (cloudlabworks GitHub handle), Alex to confirm

**Social links:** cloudlabworks.dev

**Country:** United States
