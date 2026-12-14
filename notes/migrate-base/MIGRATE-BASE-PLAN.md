# LIL FOOTS: Abstract → Base migration plan (prepared Dec 14, 2026; nothing has been sent)

None of this has been signed or sent, and nothing was pushed. No private key was read or used.
Every on-chain fact below came from read-only calls (`cast call`, `eth_call`, `eth_getCode`) or from a local forge fork, which broadcasts nothing.
MC signs every step with **0xb19F00e095B1387061d73751C772bbA848D196b1**. Scripts take your signer flags through `WALLET="--ledger"`, `--interactive`, or `--account <name>`.

## Verified state (Dec 14, ~11:20–12:40 EST)
- Base twin `0x1Ec0…508e` (LIL FOOTS / FOOT): `hasRole(MINTER_ROLE, minter proxy 0xD598…e42f)` = true. Owner 0xb19F has DEFAULT_ADMIN and does not have MINTER_ROLE.
- Base minter proxy owner = 0xb19F. Impl slot = `0xe81d…99e5`. `collectionOf(Abstract LIL FOOTS)` = the twin. `peers[30324]` = Abstract vault.
- The 30 function selectors in the deployed impl exactly match the repo source as it was before my change. Byte size differs: 20,100 B deployed vs 19,523 B local, probably compiler settings.
- tokenURI is `ipfs://QmeY3guj7YMSDLbByqhU7ESDCXSsXenJtUAaxKKtkerChd/<id>`. Checked on Base twins 215, 575, 1858, 1938 and on the Abstract originals 1, 215, 4404.
- None of the 4,080 IDs to mint exist on the Base twin yet (`verify-base.mjs` returned 0/4080). The 17 IDs already on Base are all vault-held.
- Abstract vault owner = 0xb19F. It has no pause function. Its peers are set for 30101, 30102, 30110 (Arbitrum), 30184, 30312, 30416.
- Owner balances: Base **0.00238 ETH**, Abstract 0.00305 ETH.

## Fresh snapshot: Abstract block 90304183 (2026-12-14 11:21:41 EST, "safe" tag)
The "finalized" tag was about 25.5 h behind (block 90281005), so I used "safe".
- totalSupply 4404, and every `ownerOf` call succeeded. The **vault holds 324**, up from 200 on Oct 8. 124 more were locked since then, and none left the vault. Every vault ID has an active lock.
- **To mint: 4,080 tokens**, 463 unique recipients.
  - **The 8 deployer wallets, all AGW: 969 tokens → 0xCa89AE48a5C61D13E78236DAA4Ac29EE588ea475**, with no signer remap. 0xCa89 also holds 35 tokens itself as an EOA, so **1,004 tokens go to 0xCa89 in total**.
  - Other AGW holders: 260 wallets with 1,960 tokens, minted to each wallet's single k1 signer.
  - EOA holders: 203 wallets with 1,151 tokens, minted to the holder address.
- 311 of the IDs to mint have changed owner since Oct 8.
- No anomalies: every AGW has exactly 1 k1 signer, there are no unknown contract holders, and no signer is shared.
- 40 recipients have code on Base: 39 EIP-7702-delegated EOAs and 1 ERC-1967 proxy, `0xafc5…2b07`. All 40 answer `onERC721Received` correctly, and the full fork run minted to all of them.
- The 324 vault IDs keep their existing twins: 254 on RH, 38 on ETH, 11 on Ape, 5 on Arbitrum, 4 on BNB, and 12 on Base. **Only 17 of them are on Base**, which is now the home chain.

## Minter change (`src/upgradeable/NftTwinMinterUpgradeable.sol`, +23 lines, uncommitted)
`ownerMintSnapshot(address[] to, uint256[] ids)` is `onlyOwner nonReentrant`. It checks the lengths, requires 1 ≤ id ≤ 4404 and a non-zero `to`, and calls `twin.mintWithURI(to, id, PREFIX + id)`.
- The prefix and origin are constants, so storage is unchanged: slots 0–47 are identical, checked with `forge inspect`.
- Runtime size is 20,610 B, under the 24,576 B limit.

## Fork test (local Base fork at block 70388174; nothing broadcast)
`run-fork-test.sh` → **PASS** (`fork-test-output-PASS-all34.txt`).
- A non-owner upgrade reverts. After the owner upgrades, the owner, peers, localEid and collectionOf are unchanged.
- A non-owner `ownerMintSnapshot` reverts with `OwnableUnauthorizedAccount`.
- These also revert: id 0, id 4405, a length mismatch, already-existing Base id 215, and re-minting an ID minted in batch 1.
- **All 34 real batches (4,080 tokens) minted.** Every token's ownerOf matches the CSV, and every tokenURI equals PREFIX+id.
- Gas: 11.78M–12.62M execution gas per 120-token batch, about **101.8k per token**, 415.5M in total. With intrinsic and calldata gas (7.8 KB per tx) the largest batch is about 12.8M, under the 16M cap.

## What MC signs, in order

| # | Chain | Tx | Count | Est. cost |
|---|---|---|---|---|
| 0 | Base | **Fund 0xb19F with ≥0.005 ETH** (≈0.0074 total) | 1 transfer | — |
| 1 | Abstract | `vault.setPeer(eid, 0x0)` for 30184, 30101, 30102, 30110, 30312, 30416 → `1-pause-abstract-locks.sh` | 6 | ~258k gas each at 0.045 gwei ≈ 0.00007 ETH total |
| 2 | (no tx) | Re-snapshot after the pause (below), then GO/NO-GO | — | — |
| 3 | Base | Deploy new impl + `upgradeToAndCall(newImpl, "")` → `3-upgrade-minter.sh` (uses repo `script/UpgradeMinterPush.s.sol`) | 2 | ~4.5M + 41k gas ≈ 0.00003 ETH |
| 4 | Base | `ownerMintSnapshot` batches 1→34 → `4-send-batches.sh` (dry-run + estimate before each, stops on failure, resumable) | 34 | ~419M gas at 0.006 gwei ≈ **0.0025 ETH** + L1 fee ~2.5e10 wei/tx |
| 5 | (no tx) | `node verify-base.mjs <block>` → must print `ok 4080 bad 0` | — | — |

Totals: **42 signed txs** (6 Abstract, 36 Base) plus the funding transfer. About 0.0026 ETH on Base at the current 0.006 gwei; the 0.005 ETH top-up gives roughly 3x headroom.
Raw calldata per batch is in `batches/batch-NN.calldata`, sent `to = 0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f`, value 0. The arrays are in `batches/batch-NN.json`.
If deployed from nonce 181, the impl address is predicted to be `0xC76ef1467dB9C8dd0c924dBfb4Db0b276d65f8e0`. Any other tx sent first changes it, so the script reads the real impl address back.

### Step 2: re-snapshot after the pause (required)
```
cd notes/migrate-base
node snapshot.mjs safe                 # use a block AFTER the last setPeer tx; prints the pinned block
python3 build-recipients.py <block>    # exits non-zero on any anomaly
python3 make-batches.py <block> 120
./run-fork-test.sh                     # optional re-proof on a fork, ~17 min
```
**GO only if** all of these hold:
- (a) All 7 Abstract vault peers read 0.
- (b) The new snapshot block is after the pause.
- (c) `build-recipients.py` exits 0.
- (d) The vault count did not change between the pause and the snapshot. If it did, those IDs are excluded automatically; just confirm it.
- (e) The Base owner has ≥0.004 ETH.
- (f) After step 3, the proxy impl slot equals the new impl.

## Notes / risks
- **Pause side effect:** with peers cleared, any twin→Abstract return still in flight cannot deliver, so that holder's twin is burned and the original stays in the vault. Abstract shuts down tomorrow anyway. Separately, the Base/BNB/Ape/RH/ETH minters still accept "return to Abstract" pushes, which would burn twins into a dead chain. Follow-up, not needed for this mint: `setPeer(30324, 0)` on each twin minter once pending Abstract→twin deliveries are done, plus `lockPaused`/`returnPaused` = true in `docs/dvn.json`.
- **AGW signer export is unverified** (accepted by MC). The 7702-delegated recipients were proven only for the current delegates. The dry run in step 4 re-checks each batch against live state.
- Base is the home chain, but 307 vault-backed twins stay on RH/ETH/Ape/Arb/BNB.
- Repo hygiene: only `src/upgradeable/NftTwinMinterUpgradeable.sol` changed, and it is not committed. Everything else is under `notes/migrate-base/`.


## MetaMask signing page (`sign-migration.html`)
- This is one self-contained file. Open it in Chrome with MetaMask on 0xb19F.
- It covers all 42 txs: Phase 1 (6 × setPeer on Abstract), Phase 2 (deploy + upgradeToAndCall on Base), and Phase 3 (34 batches on Base).
- Phases 2 and 3 stay **locked** until the page is regenerated with `--unlock`. Even when unlocked, Phase 2 waits until all 6 peers read 0 on-chain, and Phase 3 waits until the proxy impl slot equals the new impl.
- Progress is saved in localStorage. Phase 3 is keyed by snapshot block, and every batch is re-checked on-chain before it is sent.
- **Unlock after the re-snapshot:**
  ```
  node snapshot.mjs safe && python3 build-recipients.py <B> && python3 make-batches.py <B> 120
  python3 make-signing-page.py --unlock      # re-embeds batches + bytecode, sets phase23Unlocked=true
  python3 test-signing-page.py               # payload + JS checks
  ```
- file:// note: MetaMask does not inject into file:// pages unless "Allow access to file URLs" is on for the extension. The other option is to serve the folder with `python3 -m http.server 8000` and open http://localhost:8000/sign-migration.html.
