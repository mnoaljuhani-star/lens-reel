#!/bin/bash
# Renders and saves every deliverable, one Blender process per step.
# Logs go to checks/logs/. Times are written to checks/logs/times.txt.
set -u
cd "$(dirname "$0")/.."
mkdir -p checks/logs
T=checks/logs/times.txt
step() {
  local name=$1; shift
  local t0=$(date +%s)
  blender --background --python build.py -- "$@" > checks/logs/$name.log 2>&1
  local rc=$?
  echo "$name rc=$rc seconds=$(( $(date +%s) - t0 ))" >> $T
}
ALL=doctor_male,doctor_female,patient_female_young,patient_male_young,patient_female_elderly,patient_male_elderly
if [ "${1:-}" != "skip_interaction" ]; then
  step interaction --chars doctor_male,doctor_female,patient_female_elderly --interaction
fi
t0=$(date +%s); blender -b --python tools/stats.py > checks/logs/stats.log 2>&1; echo "stats rc=$? seconds=$(( $(date +%s) - t0 ))" >> $T
blender -b --python tools/lipsync_test.py -- checks/logs/test_speech.wav > checks/logs/lipsync_test.log 2>&1; echo "lipsync_test rc=$?" >> $T
blender -b --python tools/save_environment.py > checks/logs/environment.log 2>&1; echo "environment rc=$?" >> $T
for c in ${ALL//,/ }; do
  step deliver_$c --chars $c --actions --save --renders --portraits --turntable
done
step library --chars $ALL --actions --library
echo done >> $T
