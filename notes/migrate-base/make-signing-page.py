#!/usr/bin/env python3
"""Generate sign-migration.html (MetaMask signing page) from the prepared migration data.
usage: python3 make-signing-page.py [--unlock] [--snapshot-block N] [--publish]
  --publish         also copy the generated page to docs/lf-migrate.html (hosted at https://bridge.bigfoot404.biz/lf-migrate.html);
                    run test-signing-page.py, then commit ONLY docs/lf-migrate.html and push
  --unlock          sets phase23Unlocked=true (ONLY after the post-pause re-snapshot + make-batches.py)
  --snapshot-block  label shown on the page / localStorage namespace (default: newest recipients-*.csv)
Reads: batches/batch-NN.calldata (+ .json), 1-pause-abstract-locks.sh eids, forge creation bytecode."""
import json, os, re, subprocess, sys, glob, hashlib
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
root = os.path.abspath(os.path.join(here, '..', '..'))
cast = os.path.expanduser('~/.foundry/bin/cast'); forge = os.path.expanduser('~/.foundry/bin/forge')
unlock = '--unlock' in sys.argv
snap = None
if '--snapshot-block' in sys.argv: snap = int(sys.argv[sys.argv.index('--snapshot-block') + 1])
elif os.path.exists('batches/source.json'): snap = json.load(open('batches/source.json'))['snapshotBlock']
else: snap = max(int(m.group(1)) for m in (re.fullmatch(r'recipients-(\d+)\.csv', os.path.basename(f)) for f in glob.glob('recipients-*.csv')) if m)
HEX = re.compile(r'^0x[0-9a-fA-F]*$')
# Phase 1: eids exactly as in 1-pause-abstract-locks.sh
sh = open('1-pause-abstract-locks.sh').read()
eids = [int(x) for x in re.search(r'for E in ([0-9 ]+); do\s+cast send', sh).group(1).split()]
Z = '0x' + '0' * 64
p1 = []
for e in eids:
    cd = subprocess.check_output([cast, 'calldata', 'setPeer(uint32,bytes32)', str(e), Z]).decode().strip()
    p1.append({'eid': e, 'data': cd})
# Phase 2: creation bytecode of the fork-tested impl
subprocess.check_call([forge, 'build', '--skip', 'script', '--skip', 'test'], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
bc = subprocess.check_output([forge, 'inspect', 'src/upgradeable/NftTwinMinterUpgradeable.sol:NftTwinMinterUpgradeable', 'bytecode'], cwd=root, stderr=subprocess.DEVNULL).decode().strip()
assert HEX.match(bc) and len(bc) > 1000
src_hash = hashlib.sha256(open(os.path.join(root, 'src/upgradeable/NftTwinMinterUpgradeable.sol'), 'rb').read()).hexdigest()
# Ethereum gate (MC Dec 14): clear the Abstract peer on the Ethereum minter so the 20 undelivered ETH locks can't also land on Ethereum
ETH_MINTER = '0xDd3E6cc04168bCFC1ACaE5e70748618C5b38092B'
eth_cd = subprocess.check_output([cast, 'calldata', 'setPeer(uint32,bytes32)', '30324', Z]).decode().strip()
assert eth_cd == '0x3400288b' + '%064x' % 30324 + '0' * 64
ETH_GATE = {'minter': ETH_MINTER, 'eid': 30324, 'data': eth_cd, 'chainId': 1}
# Phase 3: batches
batches = []
for f in sorted(glob.glob('batches/batch-*.calldata')):
    n = int(re.search(r'batch-(\d+)', f).group(1))
    cd = open(f).read().strip(); meta = json.load(open(f.replace('.calldata', '.json')))
    batches.append({'n': n, 'count': meta['count'], 'firstId': meta['ids'][0], 'lastId': meta['ids'][-1], 'data': cd})
sel = subprocess.check_output([cast, 'sig', 'ownerMintSnapshot(address[],uint256[])']).decode().strip()
for b in batches: assert b['data'].startswith(sel), b['n']
data = {
    'snapshotBlock': snap, 'phase23Unlocked': unlock,
    'owner': '0xb19F00e095B1387061d73751C772bbA848D196b1',
    'vault': '0xe81DdAB112137112B8FeeB853e22BC4c38F999e5',
    'proxy': '0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f',
    'twin': '0x1Ec054906b4A45DeBa936Aa88492D725cb06508e',
    'oldImpl': '0xe81ddab112137112b8feeb853e22bc4c38f999e5',
    'phase1': p1, 'implBytecode': bc, 'implSourceSha256': src_hash,
    'upgradeSelector': subprocess.check_output([cast, 'sig', 'upgradeToAndCall(address,bytes)']).decode().strip(),
    'ethGate': ETH_GATE,
    'batches': batches, 'totalTokens': sum(b['count'] for b in batches),
}
tpl = open('sign-migration.template.html').read()
blob = json.dumps(data, separators=(',', ':')).replace('</', '<\\/')
out = tpl.replace('/*__MIGRATION_DATA__*/null', blob)
assert out != tpl
open('sign-migration.html', 'w').write(out)
print(f"wrote sign-migration.html: snapshot {snap}, unlocked={unlock}, phase1={len(p1)}, impl {len(bc)//2-1} B, batches={len(batches)}, tokens={data['totalTokens']}, txs={len(p1)+2+1+len(batches)} (incl. Ethereum gate)")

if '--publish' in sys.argv:
    import shutil
    shutil.copyfile('sign-migration.html', os.path.join(root, 'docs', 'lf-migrate.html'))
    print('published copy -> docs/lf-migrate.html (commit + push to deploy)')
