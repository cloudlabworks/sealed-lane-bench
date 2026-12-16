#!/bin/zsh -f
# Timing run: 12 fresh items (L1x1 L2x1 L3x2 per family), frozen v1.1 decoding (num_predict 4096).
cd "${0:A:h}" || exit 1
rm -f EXIT_CODE
python3 -I ../../slb/run_local.py qwen3.8:27b items.jsonl outputs.a.jsonl > run.log 2>&1
rc=$?
if [ $rc -eq 0 ]; then
  python3 -I ../../slb/grade.py items.jsonl outputs.a.jsonl > graded.a.jsonl 2> summary.a.txt
  rc=$?
fi
echo $rc > EXIT_CODE
