"""Adversary's own reading of Appendix A (independent of product code)."""
import re
CAP = r"(?<![^\W_])(?:%s)(?![^\W_])"
def al(c): return c.isalpha() or c.isdigit()
PH = {"legal_name":["legal name","registered name","registered as","registered company","legal entity","name of record"],
"hq_city":["headquartered in","headquarters in","head office in","based in","registered office in","registered seat in"],
"ceo":["chief executive officer","chief executive","CEO"],
"founded_year":["founded","founding","established","incorporated"],
"headcount_range":["employs","employees","staff","people","headcount","workforce"],
"funding_total":["raised","funding","invested","investment"]}
NEG = ["in talks to","plans to","planning to","wants to","expects to","hopes to","aims to","seeking","could","would","might","reportedly","rumoured","former","formerly","will become","not"]
SUF = ["Inc.","Corp.","LLC","LLP","L.P.","Ltd","Limited","Pty Ltd","plc","PLC","GmbH","AG","KG","SE","AS","A/S","ASA","AB","Oy","Oyj","B.V.","N.V.","S.A.","S.A.S.","S.L.","S.r.l.","S.p.A.","s.r.o.","a.s.","K.K."]
FIELDS = list(PH)
def bound(s,a,b): return (a==0 or not al(s[a-1])) and (b==len(s) or not al(s[b]))
def find(s, phrase):
    if phrase.lower() not in s.lower(): return []
    out=[]; p=phrase.lower(); n=len(p)
    for i in range(len(s)-n+1):
        if s[i:i+n].lower()==p and bound(s,i,i+n): out.append((i,i+n))
    return out
def ws(s): return re.sub(r"\s+"," ",s)
def split_line(line):
    res=[]; st=0; i=0
    while i<len(line):
        if line[i] in ".!?":
            j=i+1
            while j<len(line) and line[j] in '"”’)': j+=1
            if j<len(line) and line[j].isspace():
                legal = line[i]=="." and any(line[:i+1].endswith(x) and (len(line[:i+1])==len(x) or not al(line[i-len(x)])) for x in SUF if x.endswith("."))
                if not legal:
                    res.append(line[st:j].strip()); st=j; i=j; continue
        i+=1
    res.append(line[st:].strip())
    return [x for x in res if x]
def sentences(prose): return [ws(s) for l in re.split(r"\r\n|\n|\r",prose) for s in split_line(l)]
def prose(text):
    ls=re.split(r"\r\n|\n|\r",text)
    if not re.match(r"[A-Z][a-z]*(?:-[A-Z][a-z]*)*:(?: |$)",ls[0]): return text
    for i,l in enumerate(ls):
        if l=="": return "\n".join(ls[i+1:])
    return ""
def capword(w): return len(w)>1 and w[0].isupper() and all(c.islower() for c in w[1:])
def upword(w): return len(w)>1 and all(c.isupper() for c in w)
def tokens(s):
    out=[]; i=0
    while i<len(s):
        if al(s[i]):
            j=i
            while j<len(s) and al(s[j]): j+=1
            out.append((i,j)); i=j
        else: i+=1
    return out
def runs(s, joins, pred=capword):
    out=[]; cur=None
    for a,b in tokens(s):
        if not pred(s[a:b]): cur=None; continue
        if cur and s[cur[-1][1]:a] in joins: cur.append((a,b))
        else: cur=[(a,b)]; out.append(cur)
    return out
NUM=r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
def numbers(s):
    out=[]
    for m in re.finditer(r"[0-9]+(?:[.,][0-9]+)*", s):
        a,b=m.span()
        if not bound(s,a,b): continue
        if re.fullmatch(NUM,m.group()): out.append((a,b,m.group()))
    return out
SC={"k":10**3,"thousand":10**3,"m":10**6,"mn":10**6,"million":10**6,"bn":10**9,"billion":10**9}
from fractions import Fraction
def amounts(s):
    out=[]
    for m in re.finditer(r"(?=((?:US\$|\$|USD) ?)([0-9]+(?:[.,][0-9]+)*))", s, re.I):
        a=m.start(); e=m.end(2); n=m.group(2)
        if a and al(s[a-1]): continue
        if not re.fullmatch(NUM,n): continue
        for r in (r" (?:thousand|million|billion)",r"mn|bn|k|m",r""):
            k=re.compile(r,re.I).match(s,e)
            if k and (k.end()==len(s) or not al(s[k.end()])):
                sc=k.group().strip().lower(); out.append((a,k.end(),Fraction(n.replace(",",""))*SC.get(sc,1))); break
    for m in re.finditer(r"(?<![0-9])(?<![0-9][.,])([0-9]+(?:[.,][0-9]+)*)(?: (thousand|million|billion))? (?:US dollars|dollars)", s, re.I):
        a,b=m.span()
        if not bound(s,a,b) or not re.fullmatch(NUM,m.group(1)): continue
        out.append((a,b,Fraction(m.group(1).replace(",",""))*SC.get((m.group(2) or "").lower(),1)))
    return out
def bucket(n):
    for lo,hi in ((1,10),(11,50),(51,200),(201,500),(501,1000),(1001,5000),(5001,10000)):
        if lo<=n<=hi: return f"{lo}-{hi}"
    return "10001+"
def values(domain, field, s):
    name=domain.split(".")[0].replace("-"," ")
    if field=="legal_name":
        out=[]
        for a,b in find(s,name)+find(s,domain):
            pos=b; best=None
            while True:
                cands=[]
                for x in SUF:
                    for sep in (" ",", "):
                        e=pos+len(sep)+len(x)
                        if s[pos:e]==sep+x and (e==len(s) or not al(s[e])): cands.append(e)
                if cands: best=min(cands); break
                m=None
                if pos<len(s) and s[pos]==" ":
                    t=[(i,j) for i,j in tokens(s) if i==pos+1]
                    if t and (capword(s[t[0][0]:t[0][1]]) or upword(s[t[0][0]:t[0][1]])): m=t[0][1]
                if m is None: break
                pos=m
            if best: out.append(s[a:best])
        return out
    if field=="hq_city":
        out=[]; R=runs(s,(" ","-"))
        for p in PH[field]:
            for a,b in find(s,p):
                if s[b:b+1]!=" ": continue
                for r in R:
                    if r[0][0]==b+1: out.append(s[r[0][0]:r[-1][1]])
        return out
    if field=="ceo":
        t=list(s)
        for p in [name]+PH[field]:
            for a,b in find(s,p):
                for i in range(a,b): t[i]="\x00"
        t="".join(t)
        return [t[r[0][0]:r[-1][1]] for r in runs(t,(" ",)) if len(r) in (2,3)]
    am=amounts(s)
    if field=="funding_total": return [int(v) for _,_,v in am if v.denominator==1]
    free=[(a,b,n) for a,b,n in numbers(s) if not any(x<=a and b<=y for x,y,_ in am)]
    if field=="founded_year": return [int(n) for a,b,n in free if re.fullmatch(r"\d{4}",n) and 1800<=int(n)<=2099]
    return [bucket(int(n.replace(",",""))) for a,b,n in free if "." not in n and int(n.replace(",",""))>=1]
def supported(domain, field, excerpt):
    e=ws(excerpt)
    if len(sentences(e))!=1: return None
    e=e.strip()
    name=domain.split(".")[0].replace("-"," ")
    if not (find(e,name) or find(e,domain)): return None
    if not any(find(e,p) for p in PH[field]) or any(find(e,n) for n in NEG): return None
    v=set(values(domain,field,e))
    return v.pop() if len(v)==1 else None
