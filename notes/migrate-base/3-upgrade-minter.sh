#!/bin/bash
# STEP 3 (MC signs, Base): deploy new NftTwinMinterUpgradeable impl + UUPS upgrade the Base minter proxy (2 txs).
# Usage: WALLET="--ledger" bash 3-upgrade-minter.sh
set -euo pipefail
export PATH=$HOME/.foundry/bin:$PATH
cd "$(dirname "$0")/../.."
: "${WALLET:?set WALLET to your signer flags, e.g. --ledger}"
OW=0xb19F00e095B1387061d73751C772bbA848D196b1
MINTER_PROXY=0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f \
  forge script script/UpgradeMinterPush.s.sol --rpc-url https://mainnet.base.org --sender $OW --broadcast $WALLET
IMPL=$(cast storage 0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc -r https://mainnet.base.org)
echo "proxy impl slot now: $IMPL  (was 0x...e81ddab112137112b8feeb853e22bc4c38f999e5)"
echo "owner: $(cast call 0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f 'owner()(address)' -r https://mainnet.base.org)"
