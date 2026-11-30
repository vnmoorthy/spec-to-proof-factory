// Independent Appendix A oracle (verifier). Written from the requirement text only.
// Modes: `node oracle.js` reads JSONL {op, ...} on stdin, writes JSONL results.
'use strict';
const FIELDS = ['legal_name','hq_city','ceo','founded_year','headcount_range','funding_total'];
const PH = {
  legal_name: ['legal name','registered name','registered as','registered company','legal entity','name of record'],
  hq_city: ['headquartered in','headquarters in','head office in','based in','registered office in','registered seat in'],
  ceo: ['chief executive officer','chief executive','CEO'],
  founded_year: ['founded','founding','established','incorporated'],
  headcount_range: ['employs','employees','staff','people','headcount','workforce'],
  funding_total: ['raised','funding','invested','investment'],
};
const NEG = ['in talks to','plans to','planning to','wants to','expects to','hopes to','aims to','seeking','could','would','might','reportedly','rumoured','former','formerly','will become','not'];
const SUF = ['Inc.','Corp.','LLC','LLP','L.P.','Ltd','Limited','Pty Ltd','plc','PLC','GmbH','AG','KG','SE','AS','A/S','ASA','AB','Oy','Oyj','B.V.','N.V.','S.A.','S.A.S.','S.L.','S.r.l.','S.p.A.','s.r.o.','a.s.','K.K.'];
const RANGES = [[1,10],[11,50],[51,200],[201,500],[501,1000],[1001,5000],[5001,10000]];
const isAln = c => c !== undefined && c !== '' && /^[\p{L}\p{Nd}]$/u.test(c);
const cp = s => Array.from(s);               // code points
const before = (a,i) => i>0 ? a[i-1] : '';
// all whole-word case-insensitive occurrences (overlaps allowed): [start,end)
function occ(a, phrase){
  const p = cp(phrase).map(c=>c.toLowerCase()), out=[];
  for(let i=0;i+p.length<=a.length;i++){
    let k=0; while(k<p.length && a[i+k].toLowerCase()===p[k]) k++;
    if(k===p.length && !isAln(before(a,i)) && !isAln(a[i+p.length])) out.push([i,i+p.length]);
  }
  return out;
}
const collapse = s => s.replace(/\s+/gu,' ');
function sufEndAt(a, i){ // does a '.' at i end a whole-word legal suffix?
  for(const s of SUF){ if(!s.endsWith('.')) continue; const p=cp(s), st=i-p.length+1;
    if(st<0) continue; if(p.every((c,k)=>a[st+k]===c) && !isAln(before(a,st)) && !isAln(a[i+1])) return true; }
  return false;
}
function splitLine(line){
  const a=cp(line), out=[]; let st=0;
  for(let i=0;i<a.length;i++){
    if(!'.!?'.includes(a[i])) continue;
    if(a[i]==='.' && sufEndAt(a,i)) continue;
    let j=i+1; while(j<a.length && '"”’)'.includes(a[j])) j++;
    if(j<a.length && /\s/u.test(a[j])){ out.push(a.slice(st,j).join('')); st=j; i=j-1; }
  }
  out.push(a.slice(st).join(''));
  return out.map(s=>s.trim()).filter(s=>s!=='');
}
const sentences = prose => prose.split(/\r\n|\n|\r/).flatMap(splitLine);
function prose(text){
  const lines=text.split(/\r\n|\n|\r/);
  if(!/^\p{Lu}\p{Ll}+(-\p{Lu}\p{Ll}+)*:( |$)/u.test(lines[0])) return text;
  const i=lines.indexOf('');
  return i<0 ? '' : lines.slice(i+1).join('\n');
}
function numbers(a){ // maximal digit tokens joined by , or . ; returns {s,e,text,ok}
  const out=[]; let i=0; const D=c=>c!==undefined&&/^[0-9]$/.test(c);
  while(i<a.length){ if(!D(a[i])){i++;continue;}
    let j=i; for(;;){ while(D(a[j])) j++; if((a[j]===','||a[j]==='.')&&D(a[j+1])) j++; else break; }
    const t=a.slice(i,j).join('');
    out.push({s:i,e:j,text:t,form:/^(\d{1,3}(,\d{3})+|\d+)(\.\d+)?$/.test(t),adj:isAln(before(a,i))||isAln(a[j])}); i=j; }
  return out;
}
function dec(t){ const [w,f='']=t.replace(/,/g,'').split('.'); return [BigInt(w+f), f.length]; }
const SC={'':1n,k:1000n,thousand:1000n,m:1000000n,mn:1000000n,million:1000000n,bn:1000000000n,billion:1000000000n};
function amounts(a){
  const low=a.map(c=>c.toLowerCase()).join('').normalize?a.map(c=>{const l=c.toLowerCase();return cp(l).length===1?l:c;}):a;
  const at=(i,w)=>{const p=cp(w);return p.every((c,k)=>low[i+k]===c);};
  const out=[];
  for(const n of numbers(a)){ if(!n.form) continue;
    // form 1
    for(const pre of ['us$','usd','$']) for(const sp of [1,0]){
      const st=n.s-sp-pre.length; if(st<0) continue;
      if(sp&&a[n.s-1]!==' ') continue;
      if(!at(st,pre)) continue;
      if(isAln(before(a,st))) continue;
      let best=null;
      for(const sc of ['','k','m','mn','bn',' thousand',' million',' billion'])
        if(at(n.e,sc) && !isAln(a[n.e+sc.length]) && (!best||sc.length>best.length||best===null)) { if(best===null||sc.length>best.length) best=sc; }
      if(best!==null) out.push({s:st,e:n.e+best.length,n,scale:SC[best.trim()]});
    }
    // form 2
    if(!isAln(before(a,n.s))) for(const sc of ['',' thousand',' million',' billion']) for(const d of [' dollars',' us dollars']){
      const w=sc+d; if(at(n.e,w)&&!isAln(a[n.e+w.length])) out.push({s:n.s,e:n.e+w.length,n,scale:SC[sc.trim()]});
    }
  }
  return out.map(x=>{const [v,f]=dec(x.n.text); const t=v*x.scale, p=10n**BigInt(f); x.value=t%p===0n?t/p:null; return x;});
}
function capWords(a){ const out=[]; const U=c=>c!==undefined&&/^\p{Lu}$/u.test(c),L=c=>c!==undefined&&/^\p{Ll}$/u.test(c);
  for(let i=0;i<a.length;i++) if(U(a[i])&&!isAln(before(a,i))){ let j=i+1; while(L(a[j])) j++; if(j>i+1&&!isAln(a[j])) out.push([i,j]); }
  return out; }
function runs(a,joins){ const w=capWords(a), out=[]; let cur=null;
  for(const [s,e] of w){ if(cur&&s===cur.e+1&&joins.includes(a[cur.e])) {cur.e=e;cur.n++;} else {cur={s,e,n:1};out.push(cur);} }
  return out; }
const nameOf = d => d.split('.')[0].replace(/-/g,' ');
function values(domain, field, a){
  const str=(s,e)=>a.slice(s,e).join('');
  if(field==='legal_name'){
    const out=[]; const starts=[...occ(a,nameOf(domain)),...occ(a,domain)];
    const best=new Map();
    for(const [s,e] of starts){
      // BFS over word counts
      const cand=[]; let p=e;
      for(;;){
        for(const q of a[p]===','?[p,p+1]:[p]) if(a[q]===' ') for(const x of SUF){ const c=cp(x);
          if(c.every((ch,k)=>a[q+1+k]===ch)&&!isAln(a[q+1+c.length])) cand.push(q+1+c.length); }
        if(a[p]!==' ') break;
        let j=p+1; const rest=a.slice(j).join(''); const m=/^(\p{Lu}\p{Ll}+|\p{Lu}{2,})/u.exec(rest);
        if(!m) break; const len=cp(m[0]).length; if(isAln(a[j+len])) break; p=j+len;
      }
      for(const end of cand) if(!best.has(s)||best.get(s)>end) best.set(s,end);
    }
    for(const [s,e] of best) out.push(str(s,e));
    return out;
  }
  if(field==='hq_city'){
    const rs=runs(a,[' ','-']); const out=[];
    for(const ph of PH.hq_city) for(const [,e] of occ(a,ph)) if(a[e]===' ') for(const r of rs) if(r.s===e+1) out.push(str(r.s,r.e));
    return out;
  }
  if(field==='ceo'){
    const b=a.slice(); for(const ph of [nameOf(domain),...PH.ceo]) for(const [s,e] of occ(a,ph)) for(let i=s;i<e;i++) b[i]='\u0001';
    return runs(b,[' ']).filter(r=>r.n===2||r.n===3).map(r=>str(r.s,r.e));
  }
  const am=amounts(a);
  if(field==='funding_total') return am.filter(x=>x.value!==null).map(x=>Number(x.value));
  const ns=numbers(a).filter(n=>n.form&&!n.adj&&!am.some(x=>n.s<x.e&&n.e>x.s));
  if(field==='founded_year') return ns.filter(n=>/^\d{4}$/.test(n.text)&&+n.text>=1800&&+n.text<=2099).map(n=>+n.text);
  return ns.filter(n=>!n.text.includes('.')).map(n=>BigInt(n.text.replace(/,/g,''))).filter(v=>v>=1n)
    .map(v=>{for(const [l,h] of RANGES) if(v>=BigInt(l)&&v<=BigInt(h)) return `${l}-${h}`; return '10001+';});
}
function supported(domain, field, excerpt){
  const t=collapse(excerpt); const ss=splitLine(t);
  if(ss.length!==1) return null;
  const a=cp(ss[0]);
  if(!occ(a,domain).length&&!occ(a,nameOf(domain)).length) return null;
  if(!PH[field].some(p=>occ(a,p).length)) return null;
  if(NEG.some(p=>occ(a,p).length)) return null;
  const vs=values(domain,field,a); if(!vs.length) return null;
  return vs.every(v=>v===vs[0])?vs[0]:null;
}
function normaliseDomain(raw){
  let d=raw.trim().toLowerCase(); if(d.endsWith('.')) d=d.slice(0,-1); if(d.startsWith('www.')) d=d.slice(4);
  const L=d.split('.'); if(L.length<2||d.length>253) return null;
  return L.every(x=>/^[a-z0-9-]{1,63}$/.test(x)&&!x.startsWith('-')&&!x.endsWith('-'))?d:null;
}
// {field: Map(value -> [sentence])} over one page text
function pageSupports(domain,text){ const out={}; for(const f of FIELDS) out[f]={};
  for(const s of sentences(prose(text)).map(collapse)){ if(cp(s).length>500) continue;
    for(const f of FIELDS){ const v=supported(domain,f,s); if(v!==null) (out[f][String(v)]??=[]).push(s); } }
  return out; }
module.exports={FIELDS,PH,NEG,SUF,sentences,prose,collapse,supported,normaliseDomain,pageSupports,nameOf};
if(require.main===module){
  const rl=require('readline').createInterface({input:process.stdin});
  rl.on('line',l=>{ const q=JSON.parse(l); let r;
    if(q.op==='sup') r=supported(q.domain,q.field,q.excerpt);
    else if(q.op==='sent') r=sentences(prose(q.text)).map(collapse);
    else if(q.op==='norm') r=normaliseDomain(q.raw);
    else if(q.op==='page') r=pageSupports(q.domain,q.text);
    process.stdout.write(JSON.stringify({r})+'\n'); });
}
