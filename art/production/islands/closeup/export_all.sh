#!/bin/sh
# Bake and export the four close-up batches, one Blender at a time (from art/production/islands).
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
for batch in "reefs R1,R2,R3,R4,R5,R6" "coves C1,C2,C3,C4,C5,C6" "greats G1,G2,G3" "homes H1,H2,H3,H4,H5,H6"; do
  set -- $batch
  "$B" -b --factory-startup --python closeup/export_closeup.py -- islands=$2 batch=$1 2>&1 | grep -E "^EXPORTED|^BATCH|Traceback|Error:" | grep -v "CUEW\|HIPEW"
done
echo ALL-DONE
