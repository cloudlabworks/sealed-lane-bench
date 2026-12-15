# Step 0 smoke result (2026-12-14, M4 Pro 48 GB, Ollama 0.33.3)

Stand-in seed (NOT sealed): sha256("smoke-standin-not-sealed") = b57813ef...709ad
Items: 4 arith_word, 3 code_output, 3 graph_path. items.jsonl sha256 0ff5dede...9f3870
Model: qwen3.8:27b, Q4_K_M, 27.3B. Weights blob sha256 f5f1dd89...2ad57d (file hash verified);
vision projector blob ac3714bf...04448e (recorded, not hashed). think=false.
Decoding: temp 0, top_k 1, top_p 1, min_p 0, seed 42, num_ctx 4096, num_predict 1536.

| Check | Result |
|---|---|
| tlock round-trip (tle v1.2.0, quicknet, via proxy bypass) | early decrypt refused, late decrypt OK |
| Generator same seed -> same bytes | yes |
| Spread: 200 seeds | 200 distinct sets, 1808/2000 distinct prompts (code_output templates repeat) |
| Grader unit cases ([end of text], **bold**, commas, trailing text, empty) | as designed |
| Accuracy pass A / pass B | 10/10, 10/10 (0 unparseable, 0 truncated) |
| Byte-identical outputs, pass A vs pass B | 10/10 |
| Speed | 8.5-10.8 tok/s decode; 26-135 s per item; 1261 s for 20 completions |

Findings that change the design before sealing:
1. Ceiling: 10/10 means the exam cannot tell lanes apart on accuracy. Add harder tiers
   (6-9 step arithmetic, 10-14 node graphs, longer programs) and a weak low anchor model.
2. code_output spread is thin; widen templates.
3. Budget: ~63 s/item local -> 140 items ~2.5 h per model per pass on the M4 Pro.
