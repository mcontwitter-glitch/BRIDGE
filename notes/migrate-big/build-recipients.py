# Apply MC's recipient rules to a Big Neighbors raw snapshot. usage: python3 build-recipients.py <block>
# Rules (MC, Dec 14 2026): the 8 deployer wallets -> 0xCa89AE48a5C61D13E78236DAA4Ac29EE588ea475 (no remap, AGW or not);
#   Abstract Global Wallet -> its single k1 signer; plain EOA -> itself.
# MC-approved per-token overrides: OVERRIDES=<csv> (default overrides.csv if present), columns tokenId,expectAbstractOwner,mintTo,reason.
#   An override whose expectAbstractOwner no longer matches the snapshot is an anomaly (holder changed -> re-decide).
# Exits non-zero on any anomaly (missing ids, ids > 403, AGW with !=1 signer, non-AGW contract holder, vault-held id).
import csv,json,collections,sys,os,re
os.chdir(os.path.dirname(os.path.abspath(__file__)))
B=int(sys.argv[1])
V='0xe81ddab112137112b8feeb853e22bc4c38f999e5'
AGW_IMPL='0xaa3633b417483f932969edaef7cc4f1068f6faa9'
C='0xca89ae48a5c61d13e78236daa4ac29ee588ea475'
D=set('''0x4dc48067ed183701c4e20d52e2fe7dbcef526c8c 0x36a11bf84c52f61900ca06d66d9629343baf1ed2 0xb55f74b75c7279a0ad017f6a4d373b1c792af589 0x9cb1bb4975b1235d17994cade56cfeae2b770b02 0x39cd8518433db43fb905395a86cf8a3eb3e26aa0 0xdf026127e29684580ef2f28bd61b6dc2fee075f9 0xa9488c2107ddaeaaca777f49e5f42b64b8d2d95c 0xa7163c783ecd38e1af5be6cd189321f9e1582703'''.split())
MIN_ID,MAX_ID=0,403
d=json.load(open(f'raw-{B}.json'))
own={int(k):v.lower() for k,v in d['owners'].items() if MIN_ID<=int(k)<=MAX_ID}
bad=[]
if len(own)!=MAX_ID-MIN_ID+1 or d['failedInRange']: bad.append(('missing ids',d['failedInRange']))
if d['beyondRangeExisting']: bad.append(('ids beyond 403 exist',d['beyondRangeExisting']))
if d['totalSupply']!=404: bad.append(('totalSupply',d['totalSupply']))
rows=[]
for i in sorted(own):
  o=own[i]; r=d['info'][o]
  if o==V: bad.append(('vault-held id',i))
  if r['codeLen']==0: t='EOA'; k1=''
  elif r.get('impl')==AGW_IMPL:
    t='AGW'; ks=r.get('k1',[])
    if len(ks)!=1: bad.append(('AGW k1 count',o,ks)); k1=''
    else: k1=ks[0].lower()
  else: t='OTHER_CONTRACT'; k1=''
  if o in D: g='DEPLOYER_8'; to=C
  else:
    g='holder'; to = o if t=='EOA' else k1
    if t=='OTHER_CONTRACT': bad.append(('unexpected contract holder',i,o,r))
  if not re.fullmatch(r'0x[0-9a-f]{40}',to or '') or int(to,16)==0: bad.append(('bad mintTo',i,o,to))
  rows.append(dict(tokenId=i,abstractOwner=o,ownerType=t,k1Signer=k1,group=g,mintTo=to,override=''))
ovf=os.environ.get('OVERRIDES') or ('overrides.csv' if os.path.exists('overrides.csv') else '')
if ovf:
  byid={r['tokenId']:r for r in rows}
  for x in csv.DictReader(open(ovf)):
    i=int(x['tokenId']); to=x['mintTo'].strip().lower(); r=byid.get(i)
    if r is None: bad.append(('override id not in snapshot',i)); continue
    if r['abstractOwner']!=x['expectAbstractOwner'].strip().lower(): bad.append(('override holder changed',i,r['abstractOwner'],x['expectAbstractOwner']))
    if not re.fullmatch(r'0x[0-9a-f]{40}',to): bad.append(('override bad addr',i,to))
    r['override']=f"{r['mintTo']}->{to}: {x.get('reason','')}"; r['mintTo']=to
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
cnt=collections.Counter(r['abstractOwner'] for r in rows)
def bucket(g,t): return 'deployer8' if g=='DEPLOYER_8' else ('agw_to_signer' if t=='AGW' else 'eoa_as_is')
B_tok=collections.Counter(bucket(r['group'],r['ownerType']) for r in rows)
B_hold=collections.Counter(bucket(h['group'],h['ownerType']) for h in hold.values())
signers=collections.defaultdict(set)
for r in rows:
  if r['ownerType']=='AGW' and r['group']=='holder': signers[r['k1Signer']].add(r['abstractOwner'])
meta=dict(chain='Abstract (2741)',contract='0x70023ca63910847a5b945d82c98f2ec5877aa26e',collection='Big Neighbors ($BIG)',block=B,blockHash=d.get('blockHash'),
 blockTimestampUnix=d['ts'],latestBlockAtRun=d['latest'],totalSupply=d['totalSupply'],tokensToMint=len(rows),holders=len(hold),
 bucketsTokens=dict(B_tok),bucketsHolders=dict(B_hold),
 deployer8=dict(mintTo='0xCa89AE48a5C61D13E78236DAA4Ac29EE588ea475',tokens=B_tok['deployer8'],perWallet=dict(collections.Counter(r['abstractOwner'] for r in rows if r['group']=='DEPLOYER_8'))),
 tokensToConsolidationAddressTotal=recips[C],uniqueMintRecipients=len(recips),
 agwSignersSharedByMultipleAGWs={k:sorted(v) for k,v in signers.items() if len(v)>1},
 overrides=[dict(tokenId=r['tokenId'],override=r['override']) for r in rows if r['override']],
 anomalies=[str(b) for b in bad])
json.dump(meta,open(f'snapshot-meta-{B}.json','w'),indent=1)
print(json.dumps({k:meta[k] for k in ('block','tokensToMint','overrides','holders','bucketsTokens','bucketsHolders','tokensToConsolidationAddressTotal','uniqueMintRecipients','anomalies')}))
sys.exit(1 if bad else 0)
