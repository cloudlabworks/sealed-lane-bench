#!/bin/zsh -f
# Remote-lane canary: preflight pins, then the first N items twice on the Nosana endpoint.
# Usage: SLB_OLLAMA_URL=https://<id>.node.k8s.prd.nos.ci nosana/canary.sh [N=10]
# Writes runs/nosana-canary/{items10,outputs.r1,outputs.r2,compare.*}.jsonl and summary.txt.
# STOP THE DEPLOYMENT as soon as this prints CANARY_DONE (credits burn on uptime).
set -u
cd "${0:A:h}/.." || exit 1
N=${1:-10}
D=runs/nosana-canary; mkdir -p $D
: ${SLB_OLLAMA_URL:?set SLB_OLLAMA_URL}
python3 -I nosana/preflight.py | tee $D/preflight.txt || { echo "CANARY_ABORT preflight"; exit 1; }
head -n $N runs/timing-4096/items.jsonl > $D/items$N.jsonl
for r in r1 r2; do
  python3 -I slb/run_local.py qwen3.8:27b $D/items$N.jsonl $D/outputs.$r.jsonl 2>> $D/run.log || { echo "CANARY_ABORT run $r"; exit 1; }
done
python3 -I slb/compare.py $D/outputs.r1.jsonl $D/outputs.r2.jsonl > $D/compare.r1-r2.jsonl 2> $D/summary.txt
python3 -I slb/compare.py runs/timing-4096/outputs.a.jsonl $D/outputs.r1.jsonl --ids $N > $D/compare.local-r1.jsonl 2>> $D/summary.txt
python3 -I slb/grade.py $D/items$N.jsonl $D/outputs.r1.jsonl > $D/graded.r1.jsonl 2>> $D/summary.txt
cat $D/summary.txt; echo CANARY_DONE
