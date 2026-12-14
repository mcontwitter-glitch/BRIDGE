#!/usr/bin/env python3
# Validate the mint page: inline ethers bundle intact, embedded batches == fork-tested batches/ files, to/ids == recipients CSV, JS parses.
import json, os, re, subprocess, sys, tempfile, hashlib, csv, glob
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.abspath(os.path.join(here, '..', '..'))
cast = os.path.expanduser('~/.foundry/bin/cast')
p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, 'sign-big-mint.html')
h = open(p).read()
CLOSE = '<' + '/script>'
assert h.count(CLOSE) == 2 and ('<' + chr(92) + '/script>') not in h
VEN = os.path.join(root, 'notes', 'vendor')
bsha = open(os.path.join(VEN, 'ethers-6.13.4.umd.min.js.sha256')).read().split()[0]
bun = open(os.path.join(VEN, 'ethers-6.13.4.umd.min.js')).read()
assert bsha.startswith('fd66c046') and bsha.endswith('bc61') and hashlib.sha256(bun.encode()).hexdigest() == bsha
assert ('<script>' + bun + chr(10) + CLOSE) in h and h.index('<script>' + bun) < h.rindex('<script>')
js = h[h.rindex('<script>') + 8:h.rindex(CLOSE)]
D = json.loads(re.search(r'const D = (\{.*?\});\n', js).group(1))
assert D['owner'] == '0xb19F00e095B1387061d73751C772bbA848D196b1' and D['proxy'] == '0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f'
assert D['twin'] == '0x831c2C40A2C450c2C7e4266e1BD4Ed21BcF00BC5'
sel = subprocess.check_output([cast, 'sig', 'ownerMintBigNeighbors(address[],uint256[])']).decode().strip(); assert D['selector'] == sel
B = D['snapshotBlock']; assert B == json.load(open(os.path.join(here, 'batches/source.json')))['snapshotBlock']
rec = {int(r['tokenId']): r['mintTo'].lower() for r in csv.DictReader(open(os.path.join(here, f'recipients-{B}.csv')))}
assert len(D['batches']) == 4 and D['totalTokens'] == 404
seen = []
for b in D['batches']:
    cd = open(os.path.join(here, 'batches/batch-%02d.calldata' % b['n'])).read().strip()
    assert b['data'] == cd, f"batch {b['n']} != fork-tested calldata file"
    assert subprocess.check_output([cast, 'keccak', cd]).decode().strip() == b['keccak']
    j = json.load(open(os.path.join(here, 'batches/batch-%02d.json' % b['n'])))
    assert [a.lower() for a in b['to']] == [a.lower() for a in j['to']] and b['ids'] == j['ids'] and len(b['ids']) == 101
    for i, a in zip(b['ids'], b['to']): assert rec[i] == a.lower(), (i, a)
    seen += b['ids']
assert seen == list(range(404))
allto = {i: a.lower() for b in D['batches'] for i, a in zip(b['ids'], b['to'])}
assert allto[80] == '0xca89ae48a5c61d13e78236daa4ac29ee588ea475' and allto[224] == '0xb50767dc494c1140f9eeead7b9221b2a2d1bba18'
assert 'ownerPrepareBigNeighbors' not in js and 'upgradeToAndCall' not in js and 'ownerMintSnapshot' not in js
assert 'cdn.jsdelivr' not in js and 'unpkg' not in js
for bad in ('BRIDGE_OWNER_PK', 'CLOUDFLARE_API_TOKEN', 'PRIVATE_KEY', 'privateKey'): assert bad not in h.replace(bun, ''), bad
with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(js); tmp = f.name
subprocess.check_call(['node', '--check', tmp])
print('OK', p, 'snapshot', B, 'tokens', len(seen), '#80->', allto[80], '#224->', allto[224])
for b in D['batches']: print('  batch', b['n'], b['firstId'], '-', b['lastId'], b['keccak'])
