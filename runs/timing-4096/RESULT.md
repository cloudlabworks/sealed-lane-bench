# Timing run result (2026-12-15 19:41-20:20 PT, M4 Pro 48 GB, Ollama 0.33.3)

Frozen v1.1 decoding (num_predict 4096, num_ctx 8192, temp 0, top_k 1, seed 42, think=false).
Stand-in seed (NOT sealed): sha256("timing-4096-standin-not-sealed"). 12 fresh items, L1x1 L2x1 L3x2 per family.

| Model | Correct | Truncated | Unparseable | Wall | Mean/item |
|---|---|---|---|---|---|
| qwen3.8:27b Q4_K_M | 10/12 | 2 (both L3) | 0 | 2328 s | 194 s |

Mean wall per level: L1 98 s, L2 165 s, L3 257 s (n = 3, 3, 6). Throughput 9.4-11.0 tok/s.

## The two truncations are verbosity, not loops (measured)
- code_output-L3-000: 164 non-empty lines, 159 distinct. The model derives a closed form for the
  recursive helper `g(n)` instead of tracing it, and runs out at 4096 mid-derivation.
- graph_path-L3-001: 238 lines, 236 distinct. Correct Dijkstra relaxations, then re-verifies every node.
Decision: keep v1.1 frozen. Same budget on both lanes, truncated = wrong, reported per item.
At L3 the exam partly measures verbosity under a fixed budget; this goes into the write-up's limits.

## Exam size from these times (one pass, local lane)
| Option | Per family L1/L2/L3 | Items | Local hours |
|---|---|---|---|
| S | 5/5/5 | 45 | 2.2 |
| ~~M (proposed)~~ superseded: frozen at 120 in `slb/EXAM_SPEC` (e3f2483, earlier) | 6/8/10 | 72 | 3.7 |
| L | 6/10/14 | 90 | 4.9 |
M gives a Wald 95% half-width of about +-9 points overall at 80% accuracy (+-16 per family).
Remote-lane time per item: UNKNOWN until the Nosana canary.
