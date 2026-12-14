# Build ownerMintBigNeighbors batches from recipients CSV. usage: python3 make-batches.py <block> [batchSize=101]
# 404 tokens / 101 = 4 batches (~99k exec gas/token on Base per the LIL FOOTS fork test -> ~10M gas/batch).
import csv,json,os,subprocess,sys
B=sys.argv[1]; N=int(sys.argv[2]) if len(sys.argv)>2 else 101
here=os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
rows=sorted(csv.DictReader(open(f'recipients-{B}.csv')),key=lambda r:int(r['tokenId']))
assert len(rows)==404 and [int(r['tokenId']) for r in rows]==list(range(404))
assert all(r['mintTo'].startswith('0x') and len(r['mintTo'])==42 for r in rows)
os.makedirs('batches',exist_ok=True)
for f in os.listdir('batches'): os.remove('batches/'+f)
cast=os.path.expanduser('~/.foundry/bin/cast')
idx=[]
for k in range(0,len(rows),N):
  ch=rows[k:k+N]; to=[r['mintTo'] for r in ch]; ids=[int(r['tokenId']) for r in ch]
  n=k//N+1
  cd=subprocess.check_output([cast,'calldata','ownerMintBigNeighbors(address[],uint256[])','['+','.join(to)+']','['+','.join(map(str,ids))+']']).decode().strip()
  json.dump({'batch':n,'count':len(ids),'firstId':ids[0],'lastId':ids[-1],'to':to,'ids':ids},open(f'batches/batch-{n:02d}.json','w'))
  open(f'batches/batch-{n:02d}.calldata','w').write(cd+'\n')
  idx.append({'batch':n,'count':len(ids),'firstId':ids[0],'lastId':ids[-1],'calldataBytes':(len(cd)-2)//2})
json.dump(idx,open('batches/index.json','w'),indent=1)
json.dump({'snapshotBlock':int(B),'batchSize':N,'tokens':len(rows)},open('batches/source.json','w'))
print(len(idx),'batches', sum(i['count'] for i in idx),'tokens', max(i['calldataBytes'] for i in idx),'max calldata bytes')
