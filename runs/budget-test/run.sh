#!/bin/zsh -f
# Budget test: rerun the 4 items truncated at 3072 with num_predict 8192, num_ctx 12288.
# Detached-safe: writes everything to files in this directory, then EXIT_CODE.
cd "${0:A:h}" || exit 1
rm -f EXIT_CODE
python3 -I ../../slb/run_local.py qwen3.8:27b items.jsonl outputs.8192.jsonl 8192 12288 > run.log 2>&1
rc=$?
if [ $rc -eq 0 ]; then
  python3 -I ../../slb/grade.py items.jsonl outputs.8192.jsonl > graded.8192.jsonl 2> summary.8192.txt
  rc=$?
fi
echo $rc > EXIT_CODE
