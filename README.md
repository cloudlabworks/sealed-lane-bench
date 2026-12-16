# Sealed Lane Bench

Same model file, two kinds of hardware, one exam nobody can read in advance.

One pinned open-weight model (`qwen3.8:27b`, Q4_K_M GGUF, SHA-256 below) runs on an Apple M4 Pro
and on a rented Nosana GPU. The exam is generated from a seed that is tlock-sealed to a future drand
round, so the questions cannot be read early, by us or anyone. Grading is a program, not a judge model.
The headline number is **byte agreement**: for each item, do two lanes produce the same bytes?

```
 seed (32 B, os.urandom) --tlock--> seed.tle --+--> Arweave (ciphertext + manifest, before unlock)
                                               |
 drand quicknet round R  ---- unlock ----------+--> seed --> slb/generate.py --> items.jsonl
                                                                     |
                     +-----------------------------------------------+------------------+
                     v                                                                  v
          Local lane: M4 Pro, Ollama 0.33.3                     Remote lane: Nosana GPU, Ollama 0.33.3
          (same manifest aaee06c3..., GGUF f5f1dd89...)         (image digest pinned, preflight checks pins)
                     |                                                                  |
                     +----------------> slb/grade.py (oracle answers) <-----------------+
                                        slb/compare.py (byte agreement per item)
```

## Layout
| Path | What |
|---|---|
| `slb/generate.py` | Deterministic generator: arith_word, code_output, graph_path at L1-L3; oracle answer per item |
| `slb/grade.py` | Deterministic grader. Truncated or unparseable = wrong |
| `slb/run_local.py` | Runner with frozen decoding (temp 0, top_k 1, seed 42, ctx 8192, predict 4096). `SLB_OLLAMA_URL` selects the lane |
| `slb/compare.py` | Per-item byte agreement between two output files |
| `nosana/` | Pinned job definition, `PINS.json`, `preflight.py` (refuses on pin mismatch), `canary.sh` |
| `seal/` | `seal.py` (tlock seal/open), `upload.mjs` (Arweave via Turbo; dry-run by default), `RUNBOOK.md` |
| `runs/` | Every run with its items, raw outputs, grades and a RESULT.md |

## Pins (measured 2026-12-15)
| Thing | Value |
|---|---|
| Ollama manifest `qwen3.8:27b` | `aaee06c39dcf2437cde036998d960e1fc1494b8191be7cc9657d01e509097813` |
| GGUF weights blob | `f5f1dd8920d417aac2718b0bda3403da274301efdd6760b4f0f4b864ff2ad57d` (16,810,714,464 B) |
| Ollama image (amd64) | `ollama/ollama@sha256:57a73f11f75b32b97b59b003f351445c9c2a8af4b9d586ecdc928dee6150ef26` (tag 0.33.3) |
| drand chain | quicknet `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971` |

## Results so far (local lane only, stand-in seeds, not sealed)
| Run | Model | Result |
|---|---|---|
| `runs/smoke` (v0) | 27B | 10/10 twice, 10/10 byte-identical between passes: exam at ceiling |
| `runs/hard-smoke` (v1, predict 3072) | 27B / 1B | 6/10 (4 truncated) / 0/10 |
| `runs/budget-test` | 27B | 2 of the 4 truncations were budget, 2 were reasoning errors; predict frozen at 4096 |
| `runs/timing-4096` (v1.1) | 27B | 10/12, 2 L3 truncations (verbose, not looping), 194 s/item |

## Reproduce
```zsh
python3 -I slb/generate.py <seed_hex> arith_word:2=3 code_output:3=2 > items.jsonl
python3 -I slb/run_local.py qwen3.8:27b items.jsonl outputs.jsonl
python3 -I slb/grade.py items.jsonl outputs.jsonl > graded.jsonl
```

## Limits
One model family, two hardware lanes, one exam: it illustrates, it does not generalize. A hash shows
which file ran, not who trained it or on what. At L3 the fixed token budget partly measures verbosity.
