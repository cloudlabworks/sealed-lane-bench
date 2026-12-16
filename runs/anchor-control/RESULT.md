# Anchor + determinism result (2026-12-15 20:21-20:37 PT, M4 Pro, Ollama 0.33.3)

Same 12 items as `runs/timing-4096` (stand-in seed, not sealed), frozen v1.1 decoding.

## Three models, same items, same settings
| Model | Correct | Truncated | Unparseable | Mean/item | Decode |
|---|---|---|---|---|---|
| qwen3.8:27b (bench model) | 10/12 | 2 | 0 | 194 s | 9.4-11.0 tok/s |
| qwen3:30b-a3b-instruct-2507 Q4_K_M (middle anchor) | 8/12 | 2 | 0 | 32 s | 60-68 tok/s |
| llama3.2:1b (weak anchor) | 1/12 | 4 | 4 | n/a | n/a |
The exam orders the three models strong > middle > weak: it discriminates. n = 12, so no CI claim.
Anchor misses: code_output L3 0/2 (wrong answers, not truncated), graph_path L2 and L3 one truncation each.

## Byte determinism, same machine, same model, two passes (30B-A3B)
| | Result |
|---|---|
| Byte-identical responses | **10/12** |
| Same parsed final answer | 12/12 |
| arith_word-L3-000 | split at byte 6: "Let's go step by step..." vs "Let's work through..." (second token) |
| arith_word-L3-001 | split at byte 988 inside a parenthetical aside |
Both splits are near-tie flips under greedy decoding (temp 0, top_k 1, seed 42); both passes still reach
the same answer. Ollama request log for both windows shows no overlapping requests during the split
items, so concurrent batching is not supported by the evidence. Cause: UNKNOWN (between the passes
the model was unloaded and reloaded for the 1B run).

Consequence for the design: report byte agreement and answer agreement as separate columns
(`slb/compare.py` now prints both), and measure each lane's self-agreement before comparing lanes.
The 27B self-agreement at v1.1 is `runs/timing-4096` pass b (running at the time of writing).
