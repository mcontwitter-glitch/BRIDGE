#!/bin/bash
# Local Base fork test of the Big Neighbors upgrade + ownerMintBigNeighbors. Broadcasts nothing.
# With batches/ present it also mints every prepared batch on the fork and checks owner + tokenURI of all ids.
export PATH=$HOME/.foundry/bin:$PATH
cd "$(dirname "$0")/../.."
N=0
if ls notes/migrate-big/batches/*.calldata >/dev/null 2>&1; then
  N=$(ls notes/migrate-big/batches/*.calldata | wc -l)
  for n in $(seq 1 $N); do export BN_BATCH$n=0x$(cut -c11- notes/migrate-big/batches/batch-$(printf %02d $n).calldata); done
fi
export BN_NBATCH=$N
# Same build the signing page embeds (src only). via_ir output differs per compilation unit, so the test deploys these exact bytes.
forge build --skip script --skip test >/dev/null 2>&1 || { echo "forge build failed"; exit 1; }
python3 -c "import json;print(json.load(open('out/NftTwinMinterUpgradeable.sol/NftTwinMinterUpgradeable.json'))['bytecode']['object'])" > notes/migrate-big/impl-bytecode-tested.hex
export BN_IMPL_BYTECODE=$(cat notes/migrate-big/impl-bytecode-tested.hex)
echo "impl bytecode keccak $(cast keccak $BN_IMPL_BYTECODE)"
export BN_FORK_BLOCK=$(( $(cast block-number -r https://mainnet.base.org) - 30 ))
echo fork block $BN_FORK_BLOCK batches $N
FOUNDRY_TEST=notes/migrate-big/test forge test --skip script --match-contract BigNeighborsFork -vv
