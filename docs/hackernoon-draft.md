<!-- DRAFT. Not posted. Alex approves and posts (CONSTITUTION Art. II.4). No money figures by rule.
     Tags for Round 2 entry: decentralize-ai, nosana, arweave (confirm the exact contest tags on the HackerNoon editor). -->

# Same Model, Same Seed, Different Silicon: Does a Decentralized GPU Give You the Same Bytes?

If you run an open model on your own machine and someone else runs the same file on a rented GPU,
you would like to believe you got the same answer. At temperature 0 with a fixed seed, most people
assume you got the same *text*. One of this hackathon's Round 1 winners, SealedBench, said plainly
that it did not test that: it ran one model on one CPU. Sealed Lane Bench tests it.

## The setup

One model file, pinned by hash: `qwen3.8:27b`, a 27B Q4_K_M GGUF whose weights hash to
`f5f1dd89...2ad57d`. Two lanes:

| Lane | Hardware | Runtime |
|---|---|---|
| Local | Apple M4 Pro, 48 GB, Metal | Ollama 0.33.3 |
| Remote | Nosana GPU market, 24 GB class | Ollama 0.33.3, image pinned by digest, model hash checked before any item runs |

The exam comes from a program, not a dataset: multi-step arithmetic word problems, "what does this
Python print", and shortest paths in graphs built to punish greedy reasoning. Every item carries an
answer computed by code, so grading is a script and no judge model is involved.

## Sealing the exam from ourselves

The generator is public. The seed is not. It is 32 random bytes encrypted with tlock to a future
round of the drand quicknet beacon, then the ciphertext and a manifest (code hashes, model hashes,
decoding settings, the reporting rule) go to Arweave before the round arrives. Until drand publishes
that round, nobody can derive the questions, including the people running the benchmark. After it,
anyone can regenerate the exact items and check our grading.

The reporting rule is fixed in the manifest: every batch is reported, and a truncated or
unparseable answer counts as wrong.

## What the local lane already showed

| Run | What happened |
|---|---|
| First smoke, 10 easy items | 10/10 twice, and the two passes were byte-identical on all 10. The exam was too easy to tell anything apart |
| Harder tiers (v1) | The 27B model scored 6/10 and a 1B baseline 0/10, so the exam now separates a strong model from a weak one |
| Token budget test | Of the 27B's 4 misses, 2 were the output limit and 2 were real reasoning errors (a misread directed edge, a dropped `% 6 + 1`) |
| Timing run, frozen settings | 10/12 correct, mean 194 s per item on the M4 Pro. Both misses ran out of room on the hardest tier while writing long, non-repeating work |
| Anchors, same 12 items | 27B 10/12, a 30B mixture-of-experts model 8/12, the 1B baseline 1/12. The exam ranks three models in the order you would expect |
| Repeat run, 30B model | 10/12 replies byte-identical, 12/12 the same final answer. The two that split were greedy near-ties, one at the 7th byte (index 6) |

The repeat row is why we report two numbers, not one: byte agreement and answer agreement.
A near-tie can change the text without changing the answer, and a single "deterministic" score
would hide which one happened.

The last timing row is a limit we are keeping in view: on the hardest tier, a fixed budget partly measures
how verbose the model is. Both lanes get the same budget, so the comparison stays fair.

## The remote lane

<!-- PENDING: Nosana canary (10 items twice) and the sealed run. Fill only from runs/nosana-canary and runs/sealed-*. -->
UNKNOWN until run: byte agreement local vs Nosana, byte agreement Nosana vs Nosana across restarts,
tokens per second, crashes or replaced jobs.

## Operating notes for anyone renting GPUs for this

- Pin the image by digest. A Round 1 entry (Proof of Assay) saw a `:latest` image stall.
- Check the model hash inside the container before running anything; our job prints the SHA-256 of
  the manifest and the GGUF, and the runner refuses to start on a mismatch.
- Use the "Simple" deployment strategy with one replica and stop the deployment the minute the run
  ends. Billing follows uptime.

## Limits

One model family, two hardware lanes, one exam: this illustrates, it does not generalize. A hash
shows which file ran, not who trained it or on what.

Code, runs and manifests: <!-- repo URL once Alex approves publishing -->

---
### Claim to source (remove before posting)
| Claim | Source |
|---|---|
| SealedBench did not test cross-hardware bytes, one CPU | design file quoting the Round 1 write-up ("I am not claiming your GPU would produce the same bytes") |
| Weights hash, runtime version | `nosana/PINS.json`, measured 12-15 |
| 10/10 twice, byte-identical | `runs/smoke/RESULT.md` |
| 6/10 vs 0/10 | `runs/hard-smoke/RESULT.md` |
| 2 budget, 2 reasoning, with the two errors | `runs/budget-test/RESULT.md` via design file State |
| 10/12, 194 s/item, verbose not looping | `runs/timing-4096/RESULT.md` |
| 10/12, 8/12, 1/12 anchors; 10/12 bytes, 12/12 answers | `runs/anchor-control/RESULT.md` |
| `:latest` stall | design file, Proof of Assay Round 1 |
| Simple strategy, uptime billing | decentralizeai.tech/claim/nosana usage guide, read 12-15 |
