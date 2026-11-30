// Independent oracle: page kind/publication, candidates of a set of page texts, selection rule, status. From stage-2.md only.
'use strict';
const A=require('../stage-1/oracle.js');
function header(text){ const L=text.split(/\r\n|\n|\r/), h={}; if(!/^\p{Lu}\p{Ll}+(-\p{Lu}\p{Ll}+)*:( |$)/u.test(L[0])) return h;
  for(const l of L){ if(l==='') return h; const m=/^([^:]+):(.*)$/u.exec(l); if(m&&!(m[1] in h)) h[m[1]]=m[2].trim(); } return h; }
const KINDS=['own','filing','news','aggregator'];
const RFC=/^(\d{4})-(\d\d)-(\d\d)[Tt](\d\d):(\d\d):(\d\d)(\.\d+)?([Zz]|[+-]\d\d:\d\d)$/;
function instant(s){ const m=RFC.exec(s); if(!m) return null; const [,y,mo,d,h,mi,se,fr,z]=m;
  const dim=new Date(Date.UTC(+y,+mo,0)).getUTCDate(); if(+mo<1||+mo>12||+d<1||+d>dim||+h>23||+mi>59||+se>59) return null;
  let off=0; if(!/^[Zz]$/.test(z)){ const hh=+z.slice(1,3),mm=+z.slice(4); if(hh>23||mm>59) return null; off=(z[0]==='-'?-1:1)*(hh*60+mm); }
  return BigInt(Date.UTC(+y,+mo-1,+d,+h,+mi,+se)-off*60000)*1000000n+BigInt(((fr||'.0').slice(1)+'000000000').slice(0,9)); }
function kindOf(domain,url,h){ if(KINDS.includes(h.Kind)) return h.Kind; let host=''; try{host=new URL(url).hostname;}catch(e){} return A.normaliseDomain(host)===domain?'own':'aggregator'; }
const cpCmp=(a,b)=>{const x=Array.from(a),y=Array.from(b);for(let i=0;i<Math.min(x.length,y.length);i++){const d=x[i].codePointAt(0)-y[i].codePointAt(0);if(d)return d<0?-1:1;}return x.length-y.length;};
const AUTH={own:3,filing:3,news:2,aggregator:1,null:1}, PROV=['nimble','tavily','kernel','browserbase'];
function cmp(a,b){ const ka=AUTH[a.kind],kb=AUTH[b.kind]; if(ka!==kb) return kb-ka;
  const ta=a.published_at===null?null:instant(a.published_at),tb=b.published_at===null?null:instant(b.published_at);
  if((ta===null)!==(tb===null)) return ta===null?1:-1; if(ta!==null&&ta!==tb) return ta>tb?-1:1;
  const u=cpCmp(a.url,b.url); if(u) return u; const p=PROV.indexOf(a.provider)-PROV.indexOf(b.provider); if(p) return p;
  if(typeof a.value==='number') return a.value-b.value; return cpCmp(a.value.trim(),b.value.trim()); }
function fields(domain,pages){ const out={}; for(const f of A.FIELDS){ const c=[];
  for(const p of pages){ const h=header(p.text), sup=A.pageSupports(domain,p.text)[f]; for(const k of Object.keys(sup)) c.push({value:(f==='founded_year'||f==='funding_total')?Number(k):k,url:p.url,kind:kindOf(domain,p.url,h),published_at:h.Published!==undefined&&instant(h.Published)!==null?h.Published:null,provider:'nimble'}); }
  c.sort(cmp); const vals=new Set(c.map(x=>JSON.stringify(typeof x.value==='string'?x.value.trim():x.value)));
  out[f]={status:!c.length?'unknown':vals.size>1?'contested':'known',value:c.length?c[0].value:null,candidates:c}; } return out; }
module.exports={fields,cmp,instant,header,kindOf};
if(require.main===module){ const q=JSON.parse(require('fs').readFileSync(0,'utf8')); console.log(JSON.stringify(q.op==='fields'?fields(q.domain,q.pages):q.lists.map(l=>l.slice().sort(cmp)))); }
