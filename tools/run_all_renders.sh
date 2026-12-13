#!/bin/bash
# Full interaction render in chunks (2 workers), encode, then per-character deliverables.
cd "$(dirname "$0")/.."
mkdir -p checks/logs
T=checks/logs/times.txt
t0=$(date +%s)
seq 1 4 240 | xargs -P 1 -I{} sh -c 'a={}; b=$((a+3)); blender -b animations/hospital_interaction_test.blend --python tools/render_interaction.py -- $a $b > checks/logs/interaction_$a.log 2>&1'
# second pass picks up any chunk that died (resume skips finished frames)
seq 1 4 240 | xargs -P 1 -I{} sh -c 'a={}; b=$((a+3)); blender -b animations/hospital_interaction_test.blend --python tools/render_interaction.py -- $a $b >> checks/logs/interaction_retry.log 2>&1'
blender -b animations/hospital_interaction_test.blend --python tools/render_interaction.py -- encode > checks/logs/interaction_encode.log 2>&1
echo "interaction_render seconds=$(( $(date +%s) - t0 ))" >> $T
tools/run_deliverables.sh skip_interaction
