import fs from 'node:fs';
const rec=JSON.parse(fs.readFileSync('/tmp/recips.json')).recips;
const urls=['https://mainnet.base.org','https://base-rpc.publicnode.com','https://base.llamarpc.com'];let rr=0;
async function code(a){for(let i=0;i<8;i++){try{const r=await fetch(urls[(rr++)%urls.length],{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:1,method:'eth_getCode',params:[a,'latest']})});const j=await r.json();if(j.error)throw 0;return j.result;}catch{await new Promise(s=>setTimeout(s,500*(i+1)));}}throw new Error('fail '+a);}
const out={};for(let s=0;s<rec.length;s+=10){await Promise.all(rec.slice(s,s+10).map(async a=>{out[a]=await code(a);}));}
const withCode=Object.entries(out).filter(([a,c])=>c!=='0x');
console.log('checked',Object.keys(out).length,'withCode',withCode.map(([a,c])=>a+':'+c.slice(0,60)));