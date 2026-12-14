#!/bin/bash
# Local Base fork test of ownerMintSnapshot over all batches. Broadcasts nothing.
export PATH=$HOME/.foundry/bin:$PATH
cd "$(dirname "$0")/../.."
N=$(ls notes/migrate-base/batches/*.calldata | wc -l)
for n in $(seq 1 $N); do export MB_BATCH$n=0x$(cut -c11- notes/migrate-base/batches/batch-$(printf %02d $n).calldata); done
export MB_NBATCH=${1:-$N}
export MB_FORK_BLOCK=$(( $(cast block-number -r https://mainnet.base.org) - 30 ))
echo fork block $MB_FORK_BLOCK
FOUNDRY_TEST=notes/migrate-base/test forge test --skip script --match-contract OwnerMintSnapshotFork -vv
