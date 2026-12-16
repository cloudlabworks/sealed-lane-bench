# Timing run result (2026-12-15, M4 Pro, qwen3.8:27b Q4_K_M, slb v1.1)

12 fresh items, stand-in seed sha256("timing-4096-standin-not-sealed") (NOT sealed),
items sha256 1cd62c1c...58f1a8. Per family L1x1 L2x1 L3x2. Decoding frozen v1.1:
temp 0, top_k 1, seed 42, num_ctx 8192, num_predict 4096, think=false. Detached, 19:41-20:19 PT, EXIT 0.

| Family | L1 | L2 | L3 | L3 |
|---|---|---|---|---|
| arith_word | 36 s ok | 102 s ok | 121 s ok | 141 s ok |
| code_output | 129 s ok | 160 s ok | 382 s truncated | 258 s ok |
| graph_path | 128 s ok | 232 s ok | 207 s ok | 432 s truncated |

Score 10/12; both misses are L3 runs to the 4096 cap. Decode 9.4-11.0 tok/s.
Total 2328 s, mean 194 s/item. Mean by level: L1 98 s, L2 165 s, L3 257 s.
Evidence tier: low (1-4 items per cell). Sizing below carries a margin for that.

## Sizing (local lane is the bottleneck; the GPU lane is faster)

| Mix L1:L2:L3 | Mean s/item | Fits in 8 h | 140 items |
|---|---|---|---|
| 1:1:2 (this run) | 194 | 148 | 7.6 h |
| 1:2:2 | 188 | 153 | 7.3 h |
| 1:1:1 | 173 | 166 | 6.7 h |

## Decision: 120 items, 40 per family, L1:L2:L3 = 8:16:16
1. 120 x 188 s = ~6.3 h per local pass; ~1.7 h slack inside an 8 h night for runaway L3 items
   and the low-evidence timing. 140 items (7.3 h) leaves under 45 min.
2. L1 stays at 20%: the 27B is at ceiling there, but the 1B baseline needs items it can score.
3. Accuracy precision cost of 120 vs 140 is small: Wald 95% half-width at p=0.8 is
   +/-7.2 points at 120 vs +/-6.6 at 140. The headline metric, byte agreement per item, is
   unaffected in kind.
4. Weak baseline llama3.2:1b adds ~25 min (13 s/item measured).

Generator spec at sealing:
`arith_word:1=8 arith_word:2=16 arith_word:3=16 code_output:1=8 code_output:2=16 code_output:3=16 graph_path:1=8 graph_path:2=16 graph_path:3=16`
