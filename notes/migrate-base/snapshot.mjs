// Read-only fresh snapshot of LIL FOOTS on Abstract. No keys, no txs.
// usage: node snapshot.mjs [blockNumber|finalized|latest]
import fs from 'node:fs';
const RPCS = ['https://api.mainnet.abs.xyz', 'https://abstract.drpc.org'];
const NFT = '0x22Fc5BB9810Ef92db35acCea463693331bcD0A8A';
const VAULT = '0xe81DdAB112137112B8FeeB853e22BC4c38F999e5'.toLowerCase();
const MC3 = '0xcA11bde05977b3631167028862bE2a173976CA11';
const IMPL_SLOT = '0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc';
const AGW_IMPL = '0xaa3633b417483f932969edaef7cc4f1068f6faa9';
const K1 = '0x85867cdf';
const OUT = new URL('.', import.meta.url).pathname;
let rr = 0;
async function rpc(method, params, tries = 8) {
  let last;
  for (let i = 0; i < tries; i++) {
    const url = RPCS[(rr++) % RPCS.length];
    try {
      const r = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params }) });
      const j = await r.json();
      if (j.error) throw new Error(url + ' ' + JSON.stringify(j.error));
      return j.result;
    } catch (e) { last = e; await new Promise(s => setTimeout(s, 400 * (i + 1))); }
  }
  throw last;
}
const pad = (h) => h.replace(/^0x/, '').padStart(64, '0');
const hexn = (n) => '0x' + n.toString(16);
function encAggregate3(calls) { // calls: [{target, data}] allowFailure=true
  const n = calls.length; let head = pad('20') + pad(n.toString(16));
  const elems = calls.map(c => { const d = c.data.replace(/^0x/, ''); const len = d.length / 2; const padded = d.padEnd(Math.ceil(len / 32) * 64, '0');
    return pad(c.target) + pad('1') + pad('60') + pad(len.toString(16)) + padded; });
  let off = n * 32; let offs = '';
  for (const e of elems) { offs += pad(off.toString(16)); off += e.length / 2; }
  return '0x82ad56cb' + head + offs + elems.join('');
}
function decAggregate3(ret) {
  const h = ret.replace(/^0x/, ''); const w = (i) => h.slice(i * 2, i * 2 + 64); const num = (i) => parseInt(w(i), 16);
  const arr = num(0); const n = num(arr); const base = arr + 32; const out = [];
  for (let k = 0; k < n; k++) { const eo = base + num(base + 32 * k); const ok = num(eo) === 1; const bo = eo + num(eo + 32); const bl = num(bo); out.push({ ok, data: '0x' + h.slice((bo + 32) * 2, (bo + 32 + bl) * 2) }); }
  return out;
}
const arg = process.argv[2] || 'safe';
let blk;
if (/^\d+$/.test(arg)) blk = await rpc('eth_getBlockByNumber', [hexn(+arg), false]);
else blk = await rpc('eth_getBlockByNumber', [arg, false]);
const latest = await rpc('eth_getBlockByNumber', ['latest', false]);
const B = blk.number; const bn = parseInt(B, 16); const ts = parseInt(blk.timestamp, 16);
console.error('pinned', bn, new Date(ts * 1000).toISOString(), 'latest', parseInt(latest.number, 16));
const ts_call = await rpc('eth_call', [{ to: NFT, data: '0x18160ddd' }, B]);
const totalSupply = parseInt(ts_call, 16);
const owners = {}; const failed = [];
const ids = []; for (let i = 0; i <= 4600; i++) ids.push(i);
for (let s = 0; s < ids.length; s += 250) {
  const chunk = ids.slice(s, s + 250);
  const data = encAggregate3(chunk.map(id => ({ target: NFT, data: '0x6352211e' + pad(id.toString(16)) })));
  const res = decAggregate3(await rpc('eth_call', [{ to: MC3, data }, B]));
  res.forEach((r, k) => { const id = chunk[k]; if (r.ok && r.data.length >= 66) owners[id] = '0x' + r.data.slice(26, 66); else failed.push(id); });
}
const existing = Object.keys(owners).map(Number).sort((a, b) => a - b);
const holders = [...new Set(existing.map(i => owners[i]))].filter(a => a !== VAULT);
const info = {};
for (const a of holders) {
  const code = await rpc('eth_getCode', [a, B]);
  const rec = { codeLen: (code.length - 2) / 2 };
  if (rec.codeLen > 0) {
    rec.impl = '0x' + (await rpc('eth_getStorageAt', [a, IMPL_SLOT, B])).slice(-40);
    try {
      const r = await rpc('eth_call', [{ to: a, data: K1 }, B], 3);
      const h = r.slice(2); const off = parseInt(h.slice(0, 64), 16) * 2; const n = parseInt(h.slice(off, off + 64), 16);
      rec.k1 = []; for (let k = 0; k < n; k++) rec.k1.push('0x' + h.slice(off + 64 + k * 64 + 24, off + 128 + k * 64));
    } catch (e) { rec.k1Err = String(e).slice(0, 200); }
  }
  info[a] = rec;
}
fs.writeFileSync(OUT + 'raw-' + bn + '.json', JSON.stringify({ block: bn, ts, latest: parseInt(latest.number, 16), totalSupply, owners, failed: failed.filter(i => i >= 1 && i <= 4404), info }, null, 1));
console.log(JSON.stringify({ block: bn, ts, totalSupply, existing: existing.length, holders: holders.length }));
