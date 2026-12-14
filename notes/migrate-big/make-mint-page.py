#!/usr/bin/env python3
"""Generate the Big Neighbors Phase 2 MINT signing page from notes/migrate-big/batches/ (fork-tested late snapshot).
usage: python3 make-mint-page.py [--publish]   (--publish copies to docs/big-mint.html -> https://bridge.bigfoot404.biz/big-mint.html)"""
import json, os, subprocess, sys, glob, re, shutil
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
root = os.path.abspath(os.path.join(here, '..', '..'))
cast = os.path.expanduser('~/.foundry/bin/cast')
def sh(*a): return subprocess.check_output(list(a), stderr=subprocess.DEVNULL).decode().strip()
src = json.load(open('batches/source.json')); B = src['snapshotBlock']
sel = sh(cast, 'sig', 'ownerMintBigNeighbors(address[],uint256[])')
batches = []
for f in sorted(glob.glob('batches/batch-*.json')):
    j = json.load(open(f)); n = j['batch']
    cd = open(f.replace('.json', '.calldata')).read().strip()
    re_enc = sh(cast, 'calldata', 'ownerMintBigNeighbors(address[],uint256[])', '[' + ','.join(j['to']) + ']', '[' + ','.join(map(str, j['ids'])) + ']')
    assert cd == re_enc and cd.startswith(sel), f'batch {n} calldata != re-encoding'
    batches.append({'n': n, 'count': j['count'], 'firstId': j['ids'][0], 'lastId': j['ids'][-1],
                    'to': [sh(cast, 'to-check-sum-address', a) for a in j['to']], 'ids': j['ids'], 'data': cd, 'keccak': sh(cast, 'keccak', cd)})
ids = [i for b in batches for i in b['ids']]
assert ids == list(range(404)) and len(batches) == 4 and all(b['count'] == 101 for b in batches)
data = {'owner': '0xb19F00e095B1387061d73751C772bbA848D196b1', 'proxy': '0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f',
        'twin': '0x831c2C40A2C450c2C7e4266e1BD4Ed21BcF00BC5', 'origin': '0x70023CA63910847a5b945D82c98F2EC5877aA26E',
        'snapshotBlock': B, 'selector': sel, 'totalTokens': len(ids), 'batches': batches}
tpl = open('sign-big-mint.template.html').read()
out = tpl.replace('/*__MINT_DATA__*/null', json.dumps(data, separators=(',', ':')).replace('</', '<\\/')).replace('__CLOSE_SCRIPT__', '<' + '/script>')
assert '/*__MINT_DATA__*/' not in out and '__CLOSE_SCRIPT__' not in out
sys.path.insert(0, os.path.join(root, 'notes', 'vendor')); import inline_ethers
out = inline_ethers.inline(out)
open('sign-big-mint.html', 'w').write(out)
json.dump({'snapshotBlock': B, 'selector': sel, 'batches': [{k: b[k] for k in ('n', 'count', 'firstId', 'lastId', 'keccak')} for b in batches]}, open(f'mint-batches-{B}.json', 'w'), indent=1)
print(f'wrote sign-big-mint.html: snapshot {B}, {len(batches)} batches, {len(ids)} tokens, {len(out.encode())} bytes')
for b in batches: print(' batch', b['n'], b['firstId'], '-', b['lastId'], b['keccak'])
if '--publish' in sys.argv:
    shutil.copyfile('sign-big-mint.html', os.path.join(root, 'docs', 'big-mint.html')); print('published copy -> docs/big-mint.html')
