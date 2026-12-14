#!/bin/bash
# LATE SNAPSHOT (run right before minting, after Phase 1 is signed). Read-only: no keys, no txs.
# usage: bash run-late-snapshot.sh [abstractBlock]   -> raw/recipients/meta/batches + full fork test of all batches
set -euo pipefail
export PATH=$HOME/.foundry/bin:$PATH
cd "$(dirname "$0")"
OUT=$(node snapshot.mjs "$@")
echo "$OUT"
B=$(echo "$OUT" | python3 -c 'import json,sys; print(json.load(sys.stdin)["block"])')
python3 build-recipients.py "$B"
python3 make-batches.py "$B"
bash check-base-recipients.sh "$B"
bash run-fork-test.sh
echo "snapshot block $B ready -> next: generate the mint signing page from batches/ (not built yet)"
