"""Synthetic plan ranking (own generated corpora; no sample data). Decides with oracle.py."""
import random, sys, re
sys.path.insert(0, __file__.rsplit("/",1)[0]); import oracle as O
FACT={"legal_name":"{p} is {n}, Inc.","hq_city":"{n} is {p} Lisbon.","ceo":"Dana Ruiz is {p} of {n}.","founded_year":"{n} was {p} in 2014.","headcount_range":"{n} {p} 120 in total.","funding_total":"{n} {p} $12M in total."}
FILL="the market product team customers release office partner report quarter event design software platform announced opened shipped supports industry growth update launch conference award".split()
def company(R,n_pages):
    dom=f"{R.choice(['nova','apex','orbit','delta'])}-{R.choice(['labs','works','soft','grid'])}.test"; n=dom.split(".")[0].replace("-"," ").title()
    P=[]
    for i in range(n_pages):
        P.append([f"{n} "+" ".join(R.choice(FILL) for _ in range(12))+"." for _ in range(R.randint(2,6))])
    facts=[f for f in O.FIELDS if R.random()<.9]
    for f in facts:
        for _ in range(R.choice([1,1,2])):
            P[R.randrange(n_pages)].insert(R.randint(0,2),FACT[f].format(n=n,p=R.choice(O.PH[f])))
    return dom,n,[{"u":i,"title":f"{n} "+R.choice(FILL),"text":" ".join(p)} for i,p in enumerate(P)]
W=lambda s:set(re.findall(r"[a-z]+",s.lower()))
def search(pages,q,dom,n,model):
    stop=W(dom)|W(n)|{"the","in","of","is","company"}; qs=W(q)-stop
    def key(p):
        if model=="fixed": return (0,p["u"])
        t=p["title"] if model=="title" else p["text"][:200] if model=="snippet" else p["title"]+" "+p["text"]
        return (-len(qs&W(t)),p["u"])
    return sorted(pages,key=key)[:10]
BASE=["{d}","{n} legal name registered company","{n} headquarters headquartered in city","{n} CEO chief executive officer","{n} founded year established","{n} employees headcount staff","{n} funding raised investment","{d} company about"]
DEEPQ=["{n} company profile","{n} {d} company facts and history","{n} headquarters chief executive founded"]
EXTRA={"legal_name":["{n} registered name legal entity","{n} name of record registered as"],"hq_city":["{n} head office based in","{n} registered office registered seat"],"ceo":["{n} chief executive","{n} leadership CEO"],"founded_year":["{n} founding incorporated","{n} established history"],"headcount_range":["{n} employs people","{n} workforce team size"],"funding_total":["{n} invested investment","{n} raised round investors"]}
CACHE={}
def known(dom,texts):
    out=set()
    for t in texts:
        if (dom,t) not in CACHE: CACHE[dom,t]=known1(dom,[t])
        out|=CACHE[dom,t]
    return out
def known1(dom,texts):
    k=set()
    for t in texts:
        for s in O.sentences(t):
            for f in O.FIELDS:
                if f not in k and O.supported(dom,f,s) is not None: k.add(f)
    return k
def run(plan,dom,n,pages,model,research=25):
    sp=research; seen=[]; read={}
    def lite(q):
        nonlocal sp
        if sp+1>80: return
        sp+=1
        for p in search(pages,q.format(d=dom,n=n),dom,n,model):
            if p["u"] not in seen: seen.append(p["u"])
    def extract():
        nonlocal sp
        for u in seen:
            if u not in read and sp+1<=80: sp+=1; read[u]=pages[u]["text"]
    def deep(q):
        nonlocal sp
        if sp+15>80: return
        sp+=15
        for p in search(pages,q.format(d=dom,n=n),dom,n,model): read[p["u"]]=p["text"]
    if plan=="deep3":
        for q in ("{d}","{n} legal name headquarters CEO","{n} founded employees funding raised"): deep(q)
    elif plan=="lite1": lite("{d}"); extract()
    else:
        for q in BASE: lite(q)
        if plan.startswith("wide"):
            for f in O.FIELDS:
                for q in EXTRA[f]: lite(q)
        extract()
        if plan in ("extra","extra+deep"):
            for rnd in (0,1):
                miss=[f for f in O.FIELDS if f not in known(dom,read.values())]
                for f in miss: lite(EXTRA[f][rnd].format(d=dom,n=n))
                extract()
        if plan in("current","extra+deep","wide+deep"):
            for q in DEEPQ:
                if len(known(dom,read.values()))<6: deep(q)
    return known(dom,read.values()),sp
if __name__=="__main__":
    for model in("full","snippet","title","fixed"):
        for np in (12,30):
            R=random.Random(7); cs=[company(R,np) for _ in range(40)]
            print(f"-- model {model} pages {np}")
            for pl in("current","extra","extra+deep","wide","wide+deep","base","deep3","lite1"):
                tot=got=sp=0
                for dom,n,pages in cs:
                    ev=known(dom,[p["text"] for p in pages]); k,s=run(pl,dom,n,pages,model); tot+=len(ev); got+=len(k&ev); sp+=s
                print(f"   {pl:11s} found {got}/{tot}  mean units {sp/len(cs):.1f}")
