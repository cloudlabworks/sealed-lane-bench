#!/bin/zsh -f
# Middle anchor: local control model on the 12 timing items, frozen v1.1 decoding.
cd "${0:A:h}" || exit 1
rm -f EXIT_CODE
python3 -I ../../slb/run_local.py qwen3:30b-a3b-instruct-2507-q4_K_M items.jsonl outputs.a.jsonl > run.log 2>&1
rc=$?
[ $rc -eq 0 ] && { python3 -I ../../slb/grade.py items.jsonl outputs.a.jsonl > graded.a.jsonl 2> summary.a.txt; rc=$?; }
echo $rc > EXIT_CODE
