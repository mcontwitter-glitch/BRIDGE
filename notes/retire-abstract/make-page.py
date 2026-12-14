#!/usr/bin/env python3
"""Generate docs/retire-abstract.html: per-chain setPeer(30324, 0x0) on LIL FOOTS twin minters (MetaMask, 0xb19F)."""
import json, os, subprocess
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
cast = os.path.expanduser('~/.foundry/bin/cast')
Z = '0x' + '0' * 64
cd = subprocess.check_output([cast, 'calldata', 'setPeer(uint32,bytes32)', '30324', Z]).decode().strip()
assert cd == '0x3400288b' + '%064x' % 30324 + '0' * 64
M = '0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f'
steps = [
  dict(key='eth', name='Ethereum', chainId=1, hex='0x1', rpc='https://ethereum-rpc.publicnode.com', explorer='https://etherscan.io', symbol='ETH', minter='0xDd3E6cc04168bCFC1ACaE5e70748618C5b38092B'),
  dict(key='bnb', name='BNB Chain', chainId=56, hex='0x38', rpc='https://bsc-dataseed.bnbchain.org', explorer='https://bscscan.com', symbol='BNB', minter=M),
  dict(key='ape', name='ApeChain', chainId=33139, hex='0x8173', rpc='https://rpc.apechain.com/http', explorer='https://apescan.io', symbol='APE', minter=M),
  dict(key='rh', name='Robinhood Chain', chainId=4663, hex='0x1237', rpc='https://rpc.mainnet.chain.robinhood.com', explorer='https://robinhoodchain.blockscout.com', symbol='ETH', minter=M),
]
for s in steps:
  assert s['hex'] == hex(s['chainId'])
  s['data'] = cd
data = dict(owner='0xb19F00e095B1387061d73751C772bbA848D196b1', abstractEid=30324, steps=steps)
tpl = open('retire-abstract.template.html').read()
out = tpl.replace('/*__DATA__*/null', json.dumps(data, separators=(',', ':')))
assert out != tpl
open('retire-abstract.html', 'w').write(out)
import shutil; shutil.copyfile('retire-abstract.html', os.path.join(here, '..', '..', 'docs', 'retire-abstract.html'))
print('wrote retire-abstract.html + docs/retire-abstract.html;', len(steps), 'steps; calldata', cd)
