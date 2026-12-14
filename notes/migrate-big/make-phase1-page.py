#!/usr/bin/env python3
"""Generate the Big Neighbors Phase 1 MetaMask signing page (upgrade minter, create twin, set name). No mint step.
usage: python3 make-phase1-page.py [--publish]   (--publish copies to docs/big-phase1.html -> https://bridge.bigfoot404.biz/big-phase1.html)"""
import json, os, subprocess, sys, hashlib, shutil
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
root = os.path.abspath(os.path.join(here, '..', '..'))
cast = os.path.expanduser('~/.foundry/bin/cast'); forge = os.path.expanduser('~/.foundry/bin/forge')
def sh(*a, cwd=None): return subprocess.check_output(list(a), cwd=cwd, stderr=subprocess.DEVNULL).decode().strip()
subprocess.check_call([forge, 'build', '--skip', 'script', '--skip', 'test'], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ART = 'out/NftTwinMinterUpgradeable.sol/NftTwinMinterUpgradeable.json'
art = json.load(open(os.path.join(root, ART)))
bc = art['bytecode']['object']
tested = open('impl-bytecode-tested.hex').read().strip()
assert bc == tested, 'src-only build differs from the bytecode the fork test deployed: rerun run-fork-test.sh'
meta = art.get('metadata') or {}
solc = (meta.get('compiler') or {}).get('version', '0.8.24')
settings = meta.get('settings') or {}
solc_lbl = f"{solc} (via_ir, optimizer 200 runs, evm {settings.get('evmVersion', 'paris')})"
src_hash = hashlib.sha256(open(os.path.join(root, 'src/upgradeable/NftTwinMinterUpgradeable.sol'), 'rb').read()).hexdigest()
abi_sigs = {x['name'] for x in art['abi'] if x.get('type') == 'function'}
assert {'ownerPrepareBigNeighbors', 'ownerMintBigNeighbors', 'ownerMintSnapshot', 'upgradeToAndCall'} <= abi_sigs
PROXY = '0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f'
OLD_IMPL = sh(cast, 'storage', PROXY, '0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc', '-r', 'https://mainnet.base.org')
OLD_IMPL = sh(cast, 'to-check-sum-address', '0x' + OLD_IMPL[-40:])
data = {
  'owner': '0xb19F00e095B1387061d73751C772bbA848D196b1', 'proxy': PROXY, 'oldImpl': OLD_IMPL,
  'origin': '0x70023CA63910847a5b945D82c98F2EC5877aA26E',
  'implBytecode': bc, 'implBytecodeKeccak': sh(cast, 'keccak', bc), 'implSourceSha256': src_hash,
  'artifact': ART + ' from forge build --skip script --skip test (= impl-bytecode-tested.hex)', 'solc': solc_lbl,
  'upgradeSelector': sh(cast, 'sig', 'upgradeToAndCall(address,bytes)'),
  'prepareData': sh(cast, 'calldata', 'ownerPrepareBigNeighbors()'),
  'setNameData': sh(cast, 'calldata', 'setNameAndSymbol(string,string)', 'Big Neighbors', '$BIG'),
}
tpl = open('sign-big-phase1.template.html').read()
out = tpl.replace('/*__PHASE1_DATA__*/null', json.dumps(data, separators=(',', ':')).replace('</', '<\\/'))
assert out != tpl
sys.path.insert(0, os.path.join(root, 'notes', 'vendor')); import inline_ethers
out = inline_ethers.inline(out)  # ethers 6.13.4 inline: no CDN needed (MetaMask mobile)
open('sign-big-phase1.html', 'w').write(out)
json.dump({k: v for k, v in data.items() if k != 'implBytecode'}, open('phase1-args.json', 'w'), indent=1)
print(f"wrote sign-big-phase1.html: impl {len(bc)//2-1} B, keccak {data['implBytecodeKeccak']}, oldImpl {OLD_IMPL}, solc {solc_lbl}")
if '--publish' in sys.argv:
  shutil.copyfile('sign-big-phase1.html', os.path.join(root, 'docs', 'big-phase1.html')); print('published copy -> docs/big-phase1.html')
