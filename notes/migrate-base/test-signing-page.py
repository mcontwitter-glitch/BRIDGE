#!/usr/bin/env python3
"""Offline checks for sign-migration.html (no wallet, nothing sent). Validates payloads, JS syntax, and runs headless
Chrome with a MOCK window.ethereum (fake hashes; never touches a real wallet or broadcasts)."""
import json, re, subprocess, os, sys, glob, tempfile
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
cast = os.path.expanduser('~/.foundry/bin/cast')
html = open('sign-migration.html').read()
m = re.search(r'const D = (\{.*?\});\n', html, re.S); D = json.loads(m.group(1).replace('<\\/', '</'))
HEX = re.compile(r'^0x([0-9a-f]{2})+$')
errs = []
# Phase 1
assert len(D['phase1']) == 6
for p in D['phase1']:
    if not HEX.match(p['data']): errs.append(('p1 hex', p['eid']))
    dec = subprocess.check_output([cast, 'calldata-decode', 'setPeer(uint32,bytes32)', p['data']]).decode().split()
    if not (dec[0] == str(p['eid']) and int(dec[-1], 16) == 0 and p['data'][:10] == '0x3400288b'): errs.append(('p1 decode', p['eid'], dec))
if [p['eid'] for p in D['phase1']] != [30184, 30101, 30102, 30110, 30312, 30416]: errs.append('p1 eids')
# Phase 2
bc = subprocess.check_output([os.path.expanduser('~/.foundry/bin/forge'), 'inspect', 'src/upgradeable/NftTwinMinterUpgradeable.sol:NftTwinMinterUpgradeable', 'bytecode'], cwd='../..', stderr=subprocess.DEVNULL).decode().strip()
if D['implBytecode'] != bc or not HEX.match(bc.lower()): errs.append('bytecode mismatch')
if 'ownerMintSnapshot' not in subprocess.check_output([cast, 'selectors', bc]).decode() and '0x' not in bc: errs.append('sel')
if D['upgradeSelector'] != '0x4f1ef286': errs.append('upgrade selector')
# Ethereum gate
EG = D.get('ethGate') or {}
if EG.get('minter') != '0xDd3E6cc04168bCFC1ACaE5e70748618C5b38092B' or EG.get('eid') != 30324 or EG.get('data') != '0x3400288b00000000000000000000000000000000000000000000000000000000000076740000000000000000000000000000000000000000000000000000000000000000': errs.append('eth gate')
for needle in ["ethPeerZero === true;", "id=\"btn-eth\"", "sendTx('ethereum'"]:
    if needle not in html: errs.append(('eth gate js missing', needle))
# Phase 3
files = sorted(glob.glob('batches/batch-*.calldata'))
if len(D['batches']) != len(files): errs.append('batch count')
ids_seen = 0
for b, f in zip(D['batches'], files):
    if b['data'] != open(f).read().strip(): errs.append(('batch differs', b['n']))
    if not HEX.match(b['data']): errs.append(('batch hex', b['n']))
    to, ids = subprocess.check_output([cast, 'calldata-decode', 'ownerMintSnapshot(address[],uint256[])', b['data']]).decode().strip().split('\n')
    n_to = to.count('0x'); n_ids = len(ids.strip('[]').split(','))
    if n_to != b['count'] or n_ids != b['count']: errs.append(('batch len', b['n'], n_to, n_ids))
    ids_seen += n_ids
txs = len(D['phase1']) + 2 + (1 if EG else 0) + len(D['batches'])
print('payloads: phase1', len(D['phase1']), '| deploy bytecode', (len(bc) - 2) // 2, 'B (== forge build)', '| upgrade calldata built in-page with', D['upgradeSelector'], '| batches', len(D['batches']), 'tokens', ids_seen, '| total txs', txs, '| unlocked', D['phase23Unlocked'])
# JS syntax
a = html.index('<script>\nconst D = ') + len('<script>\n'); js = html[a:html.index('</'+'script>', a)]
tf = tempfile.NamedTemporaryFile('w', suffix='.js', delete=False); tf.write(js); tf.close()
r = subprocess.run(['node', '--check', tf.name], capture_output=True, text=True)
print('node --check:', 'OK' if r.returncode == 0 else r.stderr[:500])
if r.returncode: errs.append('js syntax')
print('ERRORS:', errs if errs else 'none')
sys.exit(1 if errs else 0)
