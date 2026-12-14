#!/bin/bash
# STEP 4 (MC signs, Base): send the ownerMintSnapshot batches in order. Each batch is dry-run (eth_call) first;
# the script stops on the first dry-run failure or failed receipt. Re-running skips batches already minted.
# Usage: WALLET="--ledger" bash 4-send-batches.sh [firstBatch] [lastBatch]
set -euo pipefail
export PATH=$HOME/.foundry/bin:$PATH
cd "$(dirname "$0")"
: "${WALLET:?set WALLET to your signer flags, e.g. --ledger}"
B=https://mainnet.base.org
P=0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f
TW=0x1Ec054906b4A45DeBa936Aa88492D725cb06508e
OW=0xb19F00e095B1387061d73751C772bbA848D196b1
N=$(ls batches/*.calldata | wc -l)
for n in $(seq ${1:-1} ${2:-$N}); do
  f=batches/batch-$(printf %02d $n)
  CD=$(cat $f.calldata)
  FIRST=$(python3 -c "import json;print(json.load(open('$f.json'))['ids'][0])")
  LAST=$(python3 -c "import json;print(json.load(open('$f.json'))['ids'][-1])")
  if cast call $TW 'ownerOf(uint256)(address)' $LAST -r $B >/dev/null 2>&1; then echo "batch $n already minted (id $LAST exists), skip"; continue; fi
  if cast call $TW 'ownerOf(uint256)(address)' $FIRST -r $B >/dev/null 2>&1; then echo "batch $n PARTIAL?? id $FIRST exists but $LAST not. STOP."; exit 1; fi
  echo "batch $n: dry run..."; cast call $P $CD --from $OW -r $B >/dev/null
  G=$(cast estimate $P $CD --from $OW -r $B); echo "  est gas $G"
  if [ "$G" -gt 16000000 ]; then echo "  gas > 16M, STOP"; exit 1; fi
  cast send $P $CD --from $OW -r $B --gas-limit $(( G * 12 / 10 )) $WALLET | tee /tmp/mb_send_$n.txt
  grep -qE '^status +1' /tmp/mb_send_$n.txt || { echo "batch $n failed"; exit 1; }
done
echo "done. Now run: node verify-base.mjs <snapshotBlock>"
