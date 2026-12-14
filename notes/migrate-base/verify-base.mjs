// Post-mint check: every snapshot tokenId on the Base twin is owned by its mintTo and has the right URI. Read-only.
// usage: node verify-base.mjs <snapshotBlock>
import fs from 'node:fs';
const B = process.argv[2];
const TW = '0x1Ec054906b4A45DeBa936Aa88492D725cb06508e', MC3 = '0xcA11bde05977b3631167028862bE2a173976CA11';
const PREFIX = 'ipfs://QmeY3guj7YMSDLbByqhU7ESDCXSsXenJtUAaxKKtkerChd/';
const urls = ['https://mainnet.base.org', 'https://base-rpc.publicnode.com']; let rr = 0;
async function rpc(m, p) { for (let i = 0; i < 8; i++) { try { const r = await fetch(urls[(rr++) % urls.length], { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: m, params: p }) }); const j = await r.json(); if (j.error) throw 0; return j.result; } catch { await new Promise(s => setTimeout(s, 500 * (i + 1))); } } throw new Error('rpc'); }
const pad = h => h.replace(/^0x/, '').padStart(64, '0');
function enc(calls) { const n = calls.length; const el = calls.map(c => { const d = c.slice(2); const len = d.length / 2; return pad(TW) + pad('1') + pad('60') + pad(len.toString(16)) + d.padEnd(Math.ceil(len / 32) * 64, '0'); }); let off = n * 32, o = ''; for (const e of el) { o += pad(off.toString(16)); off += e.length / 2; } return '0x82ad56cb' + pad('20') + pad(n.toString(16)) + o + el.join(''); }
function dec(ret) { const h = ret.slice(2); const num = i => parseInt(h.slice(i * 2, i * 2 + 64), 16); const a = num(0), n = num(a), b = a + 32, out = []; for (let k = 0; k < n; k++) { const eo = b + num(b + 32 * k); const ok = num(eo) === 1; const bo = eo + num(eo + 32); const bl = num(bo); out.push({ ok, data: h.slice((bo + 32) * 2, (bo + 32 + bl) * 2) }); } return out; }
const rows = fs.readFileSync('recipients-' + B + '.csv', 'utf8').trim().split('\n').slice(1).map(l => l.split(','));
const hdr = fs.readFileSync('recipients-' + B + '.csv', 'utf8').split('\n')[0].split(',');
const iId = hdr.indexOf('tokenId'), iTo = hdr.indexOf('mintTo');
let bad = 0, ok = 0;
for (let s = 0; s < rows.length; s += 150) {
  const ch = rows.slice(s, s + 150);
  const own = dec(await rpc('eth_call', [{ to: MC3, data: enc(ch.map(r => '0x6352211e' + pad((+r[iId]).toString(16)))) }, 'latest']));
  const uri = dec(await rpc('eth_call', [{ to: MC3, data: enc(ch.map(r => '0xc87b56dd' + pad((+r[iId]).toString(16)))) }, 'latest']));
  ch.forEach((r, k) => {
    const o = own[k].ok ? '0x' + own[k].data.slice(24, 64) : null;
    let u = null; if (uri[k].ok) { const h = uri[k].data; const len = parseInt(h.slice(64, 128), 16); u = Buffer.from(h.slice(128, 128 + len * 2), 'hex').toString(); }
    if (o !== r[iTo].toLowerCase() || u !== PREFIX + r[iId]) { bad++; if (bad <= 20) console.log('MISMATCH', r[iId], o, r[iTo], u); } else ok++;
  });
}
console.log('ok', ok, 'bad', bad);
