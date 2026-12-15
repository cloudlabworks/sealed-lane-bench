# Budget test result (2026-12-15, M4 Pro, qwen3.8:27b Q4_K_M)

Question: were the 4 hard-smoke misses (all truncated at num_predict 3072) a budget problem
or a reasoning problem? Rerun of those 4 items only, num_predict 8192, num_ctx 12288,
other decoding unchanged. One pass. Detached run, 10:10-10:46 PT, EXIT_CODE 0.

| Item | At 3072 | At 8192 | Tokens used | Cause |
|---|---|---|---|---|
| graph_path-L2-000 | truncated | correct (35) | 3191 | budget |
| code_output-L3-001 | truncated | correct (550) | 3693 | budget |
| graph_path-L3-000 | truncated | wrong (47 vs 55) | 4874 | reasoning: used one-way edge I->N (15) as N->I; real N->I is 25, so its path costs 57 |
| code_output-L3-000 | truncated | truncated | 8192 | reasoning: dropped `% 6 + 1` from `g(b % 6 + 1)` and unrolled g(1)..g(221) |

Oracle for graph_path-L3-000 rechecked by an independent Dijkstra on the edges parsed from
the prompt: 55. The oracle is right; the model is wrong.

Rescored hard smoke at 8192: 8/10 (was 6/10 at 3072).

## Decision: num_predict 4096, num_ctx 8192 (slb v1.1)
1. Both budget misses finish under 3.7k tokens; 4096 covers them with ~10% headroom.
2. The two reasoning misses stay misses at any budget. One loops forever, so a bigger budget
   only costs time: ~6.5 min per runaway at 4096 vs ~12 min at 8192.
3. graph_path-L3-000 used 4874 tokens and would truncate at 4096. It was wrong anyway, so the
   score is the same; the miss type changes from wrong to truncated.
4. Truncation still counts as wrong, the same on both lanes.

Run time estimate at 4096: UNKNOWN until a full-mix run; upper bound ~6.8 min/item
(4096 tokens at ~10 tok/s) if every item hits the cap.
