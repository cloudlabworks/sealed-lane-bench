#!/bin/zsh -f
# Weak anchor (llama3.2:1b) on the same 12 items + control pass b for byte determinism. One runner at a time.
cd "${0:A:h}" || exit 1
rm -f EXIT_CODE2
python3 -I ../../slb/run_local.py llama3.2:1b items.jsonl outputs.weak.jsonl > run2.log 2>&1 && \
python3 -I ../../slb/grade.py items.jsonl outputs.weak.jsonl > graded.weak.jsonl 2> summary.weak.txt && \
python3 -I ../../slb/run_local.py qwen3:30b-a3b-instruct-2507-q4_K_M items.jsonl outputs.b.jsonl >> run2.log 2>&1 && \
python3 -I ../../slb/compare.py outputs.a.jsonl outputs.b.jsonl > compare.a-b.jsonl 2> summary.ab.txt
echo $? > EXIT_CODE2
