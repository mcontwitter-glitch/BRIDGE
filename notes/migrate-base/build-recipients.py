# Apply MC's recipient rules to a raw snapshot. usage: python3 build-recipients.py <block>
# Rules: 8 deployer wallets -> 0xCa89AE48a5C61D13E78236DAA4Ac29EE588ea475 (no remap); AGW -> its single k1 signer; EOA -> itself.
# Vault-held ids excluded. Exits non-zero on any anomaly (AGW with !=1 k1 signer, unknown contract holder, missing ids).
import csv,json,collections,sys,os,re
os.chdir(os.path.dirname(os.path.abspath(__file__)))
B=int(sys.argv[1])
V='0xe81ddab112137112b8feeb853e22bc4c38f999e5'
AGW_IMPL='0xaa3633b417483f932969edaef7cc4f1068f6faa9'
C='0xca89ae48a5c61d13e78236daa4ac29ee588ea475'
D=set('''0x4dc48067ed183701c4e20d52e2fe7dbcef526c8c 0x36a11bf84c52f61900ca06d66d9629343baf1ed2 0xb55f74b75c7279a0ad017f6a4d373b1c792af589 0x9cb1bb4975b1235d17994cade56cfeae2b770b02 0x39cd8518433db43fb905395a86cf8a3eb3e26aa0 0xdf026127e29684580ef2f28bd61b6dc2fee075f9 0xa9488c2107ddaeaaca777f49e5f42b64b8d2d95c 0xa7163c783ecd38e1af5be6cd189321f9e1582703'''.split())
d=json.load(open(f'raw-{B}.json'))
own={int(k):v.lower() for k,v in d['owners'].items() if 1<=int(k)<=4404}
old={int(r['tokenId']):r['owner'].lower() for r in csv.DictReader(open('../snapshot/abstract-holders-87137799.csv'))}
bad=[]
if len(own)!=4404 or d['failed']: bad.append(('missing ids',d['failed']))
rows=[]
for i in sorted(own):
  o=own[i]
  if o==V: continue
  r=d['info'][o]
  if r['codeLen']==0: t='EOA'; k1=''
  elif r.get('impl')==AGW_IMPL:
    t='AGW'; ks=r.get('k1',[])
    if len(ks)!=1: bad.append(('AGW k1 count',o,ks)); k1=''
    else: k1=ks[0]
  else: t='OTHER_CONTRACT'; k1=''; bad.append(('unexpected contract',o,r))
  if o in D: g='DEPLOYER_8'; to=C
  else: g='holder'; to = o if t=='EOA' else k1
  ch='same' if old.get(i)==o else ('was_vault' if old.get(i)==V else 'new_owner')
  rows.append(dict(tokenId=i,abstractOwner=o,ownerType=t,k1Signer=k1,group=g,mintTo=to,sinceOct8=ch))
# MC-approved extras: vault-held ids whose bridge delivery never completed, minted on Base to an explicit address.
xf=f'extra-recipients-{B}.csv'
if os.path.exists(xf):
  have={r['tokenId'] for r in rows}
  for x in csv.DictReader(open(xf)):
    i=int(x['tokenId']); to=x['mintTo'].lower()
    if i in have: bad.append(('extra id already in list',i))
    if own.get(i)!=V: bad.append(('extra id not vault-held',i,own.get(i)))
    if not re.fullmatch(r'0x[0-9a-f]{40}',to): bad.append(('extra bad addr',i,to))
    rows.append(dict(tokenId=i,abstractOwner=V,ownerType='VAULT_LOCKED',k1Signer='',group='EXTRA_MC',mintTo=to,sinceOct8='extra'))
  rows.sort(key=lambda r:r['tokenId'])
with open(f'recipients-{B}.csv','w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
recips=collections.Counter(r['mintTo'] for r in rows)
srcs=collections.defaultdict(set)
for r in rows: srcs[r['mintTo']].add(r['abstractOwner']+':'+r['ownerType'])
with open(f'recipients-by-wallet-{B}.csv','w') as f:
  f.write('mintTo,tokenCount,sources\n')
  for a,n in recips.most_common(): f.write(f"{a},{n},{'|'.join(sorted(srcs[a]))}\n")
hold={}
for r in rows: hold.setdefault(r['abstractOwner'],r)
with open(f'agw-signers-{B}.csv','w') as f:
  f.write('agwAccount,k1Signer,tokenCount,group\n')
  cnt=collections.Counter(r['abstractOwner'] for r in rows)
  for a,n in cnt.most_common():
    if hold[a]['ownerType']=='AGW': f.write(f"{a},{hold[a]['k1Signer']},{n},{hold[a]['group']}\n")
dep=[r for r in rows if r['group']=='DEPLOYER_8']
with open(f'deployer8-tokens-{B}.csv','w') as f:
  f.write('tokenId,abstractOwner,ownerType,mintTo\n')
  for r in dep: f.write(f"{r['tokenId']},{r['abstractOwner']},{r['ownerType']},{C}\n")
vault_now=sorted(i for i in own if own[i]==V); vault_old=sorted(i for i in old if old[i]==V)
signers=collections.defaultdict(set)
for r in rows:
  if r['ownerType']=='AGW' and r['group']=='holder': signers[r['k1Signer']].add(r['abstractOwner'])
hol=[r for r in rows if r['group']=='holder']
meta=dict(chain='Abstract (2741)',contract='0x22Fc5BB9810Ef92db35acCea463693331bcD0A8A',block=B,blockTimestampUnix=d['ts'],latestBlockAtRun=d['latest'],
 totalSupply=d['totalSupply'],ownerOfFailures=d['failed'],vaultAddress=V,vaultCount=len(vault_now),vaultCountOct8=len(vault_old),
 vaultIdsAddedSinceOct8=len(set(vault_now)-set(vault_old)),vaultIdsLeftSinceOct8=sorted(set(vault_old)-set(vault_now)),
 tokensToMint=len(rows),holdersExVault=len(hold),holderTypes=dict(collections.Counter(h['ownerType'] for h in hold.values())),
 tokensByHolderType=dict(collections.Counter(r['ownerType'] for r in rows)),
 deployer8Group=dict(mintTo='0xCa89AE48a5C61D13E78236DAA4Ac29EE588ea475',tokens=len(dep),perWallet=dict(collections.Counter(r['abstractOwner'] for r in dep)),note='Per MC Dec 14: consolidated, no k1 remap'),
 consolidationAddressOwnHoldings=sum(1 for r in rows if r['abstractOwner']==C),
 tokensToConsolidationAddressTotal=recips[C],
 otherHolders=dict(tokens=len(hol),holders=dict(collections.Counter(hold[a]['ownerType'] for a in {r['abstractOwner'] for r in hol})),tokensByType=dict(collections.Counter(r['ownerType'] for r in hol))),
 agwSignersSharedByMultipleAGWs={k:sorted(v) for k,v in signers.items() if len(v)>1},
 uniqueMintRecipients=len(recips),tokensChangedOwnerSinceOct8=dict(collections.Counter(r['sinceOct8'] for r in rows)),
 extraRecipients=[dict(tokenId=r['tokenId'],mintTo=r['mintTo']) for r in rows if r['group']=='EXTRA_MC'],
 anomalies=[str(b) for b in bad],
 method='Multicall3 aggregate3 ownerOf(0..4600) at pinned block, 250/batch, api.mainnet.abs.xyz + abstract.drpc.org; eth_getCode, EIP-1967 slot, k1ListOwners() at same block (snapshot.mjs)')
old_meta=f'snapshot-meta-{B}.json'
if os.path.exists(old_meta):
  om=json.load(open(old_meta))
  for k in ('blockTag','blockTimestampNY','vaultLocksByDestEid','idsToMintAlreadyOnBaseTwin','vaultIdsWithoutActiveLock'):
    if k in om: meta[k]=om[k]
json.dump(meta,open(old_meta,'w'),indent=1)
print(json.dumps({k:meta[k] for k in ('tokensToMint','holderTypes','tokensByHolderType','tokensToConsolidationAddressTotal','consolidationAddressOwnHoldings','uniqueMintRecipients','anomalies')}))
print('deployer8',meta['deployer8Group']['tokens'],'other',meta['otherHolders'])
sys.exit(1 if bad else 0)
