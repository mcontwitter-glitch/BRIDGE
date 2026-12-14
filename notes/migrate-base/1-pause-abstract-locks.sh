#!/bin/bash
# STEP 1 (MC signs, Abstract): stop new locks by clearing every destination peer on the Abstract vault.
# _storeLock() reverts PeerNotSet when peers[destEid]==0, so push-locks (safeTransferFrom) and lockBatch both revert.
# Usage: WALLET="--ledger" bash 1-pause-abstract-locks.sh     (or --interactive / --account <name>; MC's wallet 0xb19F...96b1)
set -euo pipefail
export PATH=$HOME/.foundry/bin:$PATH
A=https://api.mainnet.abs.xyz
V=0xe81DdAB112137112B8FeeB853e22BC4c38F999e5
OW=0xb19F00e095B1387061d73751C772bbA848D196b1
Z=0x0000000000000000000000000000000000000000000000000000000000000000
: "${WALLET:?set WALLET to your signer flags, e.g. --ledger}"
# peers read at Dec 14 ~12:30 EST (for rollback: setPeer(eid, <old>)):
#  30101 ETH      0x...dd3e6cc04168bcfc1acae5e70748618c5b38092b
#  30102 BNB      0x...d59860c069db06a6b9f180bd0df33352b0d9e42f
#  30110 Arbitrum 0x...aab3eeb4ef0bc311d79898a0b84fc74d24f64622
#  30184 Base     0x...d59860c069db06a6b9f180bd0df33352b0d9e42f
#  30312 Ape      0x...d59860c069db06a6b9f180bd0df33352b0d9e42f
#  30416 RH       0x...d59860c069db06a6b9f180bd0df33352b0d9e42f
for E in 30184 30101 30102 30110 30312 30416; do
  cast send $V 'setPeer(uint32,bytes32)' $E $Z --from $OW -r $A $WALLET
done
for E in 30101 30102 30110 30168 30184 30312 30416; do echo "peer $E = $(cast call $V 'peers(uint32)(bytes32)' $E -r $A)"; done
echo "All must be 0x000...0. Then re-run the snapshot (see MIGRATE-BASE-PLAN.md)."
