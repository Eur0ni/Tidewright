#!/bin/sh
# Build every close-up island, then bake and export the four batches (one Blender at a time: the laptop's memory).
#   sh closeup/run_all.sh [ids...]      (from art/production/islands; no ids = all 21; EXPORT=1 exports after a partial build)
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
IDS=${*:-"H1 H2 H3 H4 H5 H6 G1 G2 G3 C1 C2 C3 C4 C5 C6 R1 R2 R3 R4 R5 R6"}
for id in $IDS; do
  "$B" -b --factory-startup --python closeup/build_closeup.py -- island=$id 2>&1 | grep -E "^PLAN|^CHECKS|^TRIANGLES|Traceback|Error:" | grep -v "CUEW\|HIPEW"
done
if [ -z "$*" ] || [ "$EXPORT" = 1 ]; then
  for batch in "homes H1,H2,H3,H4,H5,H6" "greats G1,G2,G3" "coves C1,C2,C3,C4,C5,C6" "reefs R1,R2,R3,R4,R5,R6"; do
    set -- $batch
    "$B" -b --factory-startup --python closeup/export_closeup.py -- islands=$2 batch=$1 2>&1 | grep -E "^EXPORTED|^BATCH|Traceback|Error:" | grep -v "CUEW\|HIPEW"
  done
fi
echo ALL-DONE
