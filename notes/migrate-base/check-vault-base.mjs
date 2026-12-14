import fs from 'node:fs';
const blockArg = +process.argv[2];
const d = JSON.parse(fs.readFileSync('raw-' + blockArg + '.json'));
const NFT='0x22Fc5BB9810Ef92db35acCea463693331bcD0A8A', V='0xe81ddab112137112b8feeb853e22bc4c38f999e5', MC3='0xcA11bde05977b3631167028862bE2a173976CA11';
const TW='0x1Ec054906b4A45DeBa936Aa88492D725cb06508e';
const CH={abs:['https://api.mainnet.abs.xyz','https://abstract.drpc.org'], base:['https://mainnet.base.org','https://base.llamarpc.com','https://base-rpc.publicnode.com']};
let rr=0;
async function rpc(ch,method,params,tries=8){let last;for(let i=0;i<tries;i++){const url=CH[ch][(rr++)%CH[ch].length];try{const r=await fetch(url,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:1,method,params})});const j=await r.json();if(j.error)throw new Error(JSON.stringify(j.error));return j.result;}catch(e){last=e;await new Promise(s=>setTimeout(s,400*(i+1)));}}throw last;}
const pad=h=>h.replace(/^0x/,'').padStart(64,'0');
function enc(calls){const n=calls.length;const elems=calls.map(c=>{const dd=c.data.replace(/^0x/,'');const len=dd.length/2;return pad(c.target)+pad('1')+pad('60')+pad(len.toString(16))+dd.padEnd(Math.ceil(len/32)*64,'0');});let off=n*32,offs='';for(const e of elems){offs+=pad(off.toString(16));off+=e.length/2;}return '0x82ad56cb'+pad('20')+pad(n.toString(16))+offs+elems.join('');}
function dec(ret){const h=ret.slice(2);const num=i=>parseInt(h.slice(i*2,i*2+64),16);const arr=num(0),n=num(arr),base=arr+32,out=[];for(let k=0;k<n;k++){const eo=base+num(base+32*k);const ok=num(eo)===1;const bo=eo+num(eo+32);const bl=num(bo);out.push({ok,data:'0x'+h.slice((bo+32)*2,(bo+32+bl)*2)});}return out;}
async function mc(ch,calls,block,size=200){const out=[];for(let s=0;s<calls.length;s+=size){const c=calls.slice(s,s+size);out.push(...dec(await rpc(ch,'eth_call',[{to:MC3,data:enc(c)},block])));}return out;}
const own=Object.fromEntries(Object.entries(d.owners).filter(([k])=>+k>=1&&+k<=4404).map(([k,v])=>[+k,v.toLowerCase()]));
const vaultIds=Object.keys(own).map(Number).filter(i=>own[i]===V);
const B='0x'+d.block.toString(16);
// activeLockId(address,uint256) selector
const sel=process.env.SEL_ACTIVE, selLocks=process.env.SEL_LOCKS;
const al=await mc('abs',vaultIds.map(i=>({target:V,data:sel+pad(NFT)+pad(i.toString(16))})),B);
const vault={};
const lockIds=al.map(r=>r.ok?r.data.slice(0,66):null);
const lr=await mc('abs',vaultIds.filter((_,k)=>lockIds[k]&&!/^0x0+$/.test(lockIds[k])).map((i)=>({target:V,data:selLocks+lockIds[vaultIds.indexOf(i)].slice(2)})),B,50);
let j=0;vaultIds.forEach((i,k)=>{const lid=lockIds[k];if(!lid||/^0x0+$/.test(lid)){vault[i]={lockId:null};return;}const r=lr[j++];const h=r.data.slice(2);const w=x=>h.slice(x*64,x*64+64);vault[i]={lockId:lid,owner:'0x'+w(2).slice(24),destEid:parseInt(w(3),16),active:parseInt(w(5),16)===1};});
// Base: ownerOf for all 4404 ids on twin, latest
const bo=await mc('base',Array.from({length:4404},(_,k)=>({target:TW,data:'0x6352211e'+pad((k+1).toString(16))})),'latest',300);
const baseOwner={};bo.forEach((r,k)=>{if(r.ok&&r.data.length>=66)baseOwner[k+1]='0x'+r.data.slice(26,66);});
fs.writeFileSync('vault-and-base-'+d.block+'.json',JSON.stringify({vault,baseOwner},null,1));
console.log('vaultIds',vaultIds.length,'baseExisting',Object.keys(baseOwner).length);
