# Big Neighbors ($BIG): Abstract → Base migration (GB-50)

Origin: Abstract 2741 `0x70023ca63910847a5b945d82c98f2ec5877aa26e` (thirdweb DropERC721 v4, 404 tokens, IDs 0-403,
tokenURI `ipfs://QmQGD4bFtazGHDscNG67VzP2cgu32HDDJtFSTvzAtW6na9/<id>`, admin `0x4a1F4EE6…95b3` = MC).
Home after migration: Base 8453, twin created by the existing minter proxy `0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f` (owner `0xb19F…96b1`).
MC decisions (Dec 14 2026): full move to Base; 8 deployer wallets → `0xCa89AE48a5C61D13E78236DAA4Ac29EE588ea475`; snapshot LATE, no transfer freeze.

## Contract change (append-only, constants only, no new storage)
`src/upgradeable/NftTwinMinterUpgradeable.sol`
- `ownerPrepareBigNeighbors() onlyOwner nonReentrant returns (address)`: `_collectionFor(BIG_ORIGIN)` (same create path as a first lock; admin = owner, MINTER_ROLE = proxy). Idempotent.
- `ownerMintBigNeighbors(address[] to, uint256[] ids) onlyOwner nonReentrant`: IDs 0..403 (ID 0 allowed), URI = BIG prefix + id, creates the twin if missing.
- LIL FOOTS `ownerMintSnapshot` untouched (still rejects 0 / >4404).

## Phase 1 (MC signs, Base): https://bridge.bigfoot404.biz/big-phase1.html
1a deploy impl (creation bytecode = `impl-bytecode-tested.hex`, from `forge build --skip script --skip test`, solc 0.8.24 via_ir 200 runs, evm paris)
1b `upgradeToAndCall(newImpl, 0x)` on the proxy
1c `ownerPrepareBigNeighbors()` (selector 0x73eb7908) → twin (predicted `0x831c2C40A2C450c2C7e4266e1BD4Ed21BcF00BC5` while the proxy nonce is 2)
1d `setNameAndSymbol("Big Neighbors", "$BIG")` on the twin
Regenerate: `bash run-fork-test.sh && python3 make-phase1-page.py --publish && python3 test-phase1-page.py`.
Note: via_ir bytecode differs per compilation unit, so the fork test CREATEs the exact page bytes (BN_IMPL_BYTECODE).

## Late snapshot → mint (right before minting)
`bash run-late-snapshot.sh [abstractBlock]` = snapshot.mjs → build-recipients.py → make-batches.py (4 × 101) → check-base-recipients.sh → run-fork-test.sh (mints all 404 on a Base fork, checks owner + URI).
Per-token overrides: `overrides.csv` (tokenId,expectAbstractOwner,mintTo,reason), MC-approved only.
The mint signing page is generated after the late snapshot (not built yet).

## Open item found in the dry run (block 90318227)
Token #80: AGW `0xb48b2776…9e73` → k1 signer `0x730aa9d9…8433`. On Base that EOA has an EIP-7702 delegation to
`0x9ae5ebfd…3d57` (only `destination()`/`initialize(address)`, forwards ETH to `0x70a3df69…c219`: sweeper pattern).
`_safeMint` reverts (ERC721InvalidReceiver), which would block its whole batch. Needs an MC decision (overrides.csv).
4 other recipients have 7702 delegations on Base but accept ERC721 (fork test passes).
