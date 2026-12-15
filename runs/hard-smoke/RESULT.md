# Hard smoke result (2026-12-15, M4 Pro 48 GB, Ollama)

Generator slb/v1 (commit 84afe43). Stand-in seed (NOT sealed): sha256("hard-smoke-standin-not-sealed"), in seed.txt.
Items: arith_word L2x2 L3x2, code_output L2x1 L3x2, graph_path L2x1 L3x2.
items.jsonl sha256 0f5b8798...43ad15.
Decoding v1: temp 0, top_k 1, top_p 1, min_p 0, seed 42, num_ctx 8192, num_predict 3072, think=false.
One pass per model (byte-identical repeat already shown in step 0; not re-run here).

| Model | Correct | Truncated | Unparseable | Wall time | Output tokens |
|---|---|---|---|---|---|
| qwen3.8:27b Q4_K_M | 6/10 | 4 | 0 | 1981 s (mean 198 s/item) | 18453 |
| llama3.2:1b Q8_0 (weak baseline) | 0/10 | 4 | 1 | 130 s | 13544 |

Per level, qwen3.8:27b: arith L2 2/2, arith L3 2/2, code L2 1/1, code L3 0/2, graph L2 0/1, graph L3 1/2.

## Generator checks (200 seeds x 36 items)
| Check | Result |
|---|---|
| Same seed gives the same bytes | yes |
| Distinct exams across 200 seeds | 200/200 |
| Distinct prompts per family/level | 800/800 for all 9 (v0 code_output was ~90%) |
| Program trace budget (executed lines) | L1 7-20, L2 25-60, L3 60-120, enforced by rejection sampling |
| Arithmetic stock never negative (900 items) | min answer 1 |

## Findings
1. Ceiling is gone: 27B 6/10, 1B 0/10. The exam now separates strong from weak.
2. All 4 of the 27B misses are truncations at 3072 tokens, not wrong final answers. The 27B
   works through the problem in long step-by-step text (it fully unrolls programs, lists every
   path in the graph) and runs out of room. Same budget on both lanes keeps the comparison fair,
   but at L3 the exam partly measures how verbose the model is.
3. Budget: mean 198 s/item on the M4 Pro. A 140-item exam at this mix is ~7.7 h per pass for
   the 27B, up from ~2.5 h at v0.
4. The 1B still answers arithmetic in the right format (4/4 parseable, all wrong), so it
   works as a low baseline.

UNKNOWN: whether the 4 truncated items are solvable with more room or are endless loops.
Next test: rerun those 4 with num_predict 8192 (~20 min).
