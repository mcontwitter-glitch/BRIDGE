#!/bin/bash
# Read-only: flag mint recipients that have code on Base (contracts / EIP-7702 delegations) - a safeMint to them can revert
# or hand the token to a sweeper. usage: bash check-base-recipients.sh <block>
export PATH=$HOME/.foundry/bin:$PATH
cd "$(dirname "$0")"
B=$1; n=0
for a in $(tail -n +2 recipients-by-wallet-$B.csv | cut -d, -f1); do
  c=$(cast code $a -r https://base-rpc.publicnode.com 2>/dev/null || cast code $a -r https://mainnet.base.org)
  if [ "$c" != "0x" ]; then n=$((n+1)); echo "HAS CODE ON BASE: $a $(echo $c | head -c 60) tokens=$(grep -i "^$a," recipients-by-wallet-$B.csv | cut -d, -f2)"; fi
done
echo "recipients with code on Base: $n"
