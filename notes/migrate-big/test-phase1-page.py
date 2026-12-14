#!/usr/bin/env python3
# Validate sign-big-phase1.html: embedded data matches a fresh forge build, calldata decodes, JS parses (node --check).
import json, os, re, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.abspath(os.path.join(here, '..', '..'))
cast = os.path.expanduser('~/.foundry/bin/cast')
p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, 'sign-big-phase1.html')
h = open(p).read()
CLOSE = '<' + '/script>'
assert h.count(CLOSE) == 2 and ('<' + chr(92) + '/script>') not in h, 'expected inline ethers + page script'
import hashlib
VEN = os.path.join(root, 'notes', 'vendor')
bsha = open(os.path.join(VEN, 'ethers-6.13.4.umd.min.js.sha256')).read().split()[0]
bun = open(os.path.join(VEN, 'ethers-6.13.4.umd.min.js')).read()
assert hashlib.sha256(bun.encode()).hexdigest() == bsha and ('<script>' + bun + chr(10) + CLOSE) in h, 'inline ethers 6.13.4 bundle missing/altered'
assert h.index('<script>' + bun) < h.rindex('<script>'), 'ethers must load before the page script'
js = h[h.rindex('<script>') + 8:h.rindex(CLOSE)]
m = re.search(r'const D = (\{.*?\});\n', js); D = json.loads(m.group(1))
assert D['implBytecode'] == open(os.path.join(here, 'impl-bytecode-tested.hex')).read().strip(), 'bytecode != fork-tested bytes'
assert subprocess.check_output([cast, 'keccak', D['implBytecode']]).decode().strip() == D['implBytecodeKeccak']
assert D['owner'] == '0xb19F00e095B1387061d73751C772bbA848D196b1' and D['proxy'] == '0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f'
assert D['origin'].lower() == '0x70023ca63910847a5b945d82c98f2ec5877aa26e'
assert D['prepareData'] == subprocess.check_output([cast, 'sig', 'ownerPrepareBigNeighbors()']).decode().strip()
dec = subprocess.check_output([cast, 'calldata-decode', 'setNameAndSymbol(string,string)', D['setNameData']]).decode().split('\n')
assert dec[0].strip('"') == 'Big Neighbors' and dec[1].strip('"') == '$BIG', dec
assert 'ownerMintBigNeighbors' not in js and 'ownerMintSnapshot' not in js, 'mint step must not be on Phase 1'
assert 'ethers@6.13.4' in h and 'cdn.jsdelivr.net' in h and 'unpkg.com' in h
with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(js); tmp = f.name
subprocess.check_call(['node', '--check', tmp])
print('OK', p, 'impl bytes', len(D['implBytecode']) // 2 - 1, 'oldImpl', D['oldImpl'])
