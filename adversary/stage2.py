"""Stage 2 attacks: python stage2.py BASE FAKE"""
import sys; B,F=sys.argv[1:3]; WHICH=sys.argv[3:]; sys.argv=["attack.py",B,F,"none"]
exec(open(__file__.rsplit("/",1)[0]+"/attack.py").read())
from datetime import datetime
from urllib.parse import urlsplit
import re
DOM="acme-robotics.test"; N="Acme Robotics"
AUTH={"own":0,"filing":0,"news":1,"aggregator":2,None:2}
def header(text):
    ls=re.split(r"\r\n|\n|\r",text); h={}
    if not re.match(r"[A-Z][a-z]*(?:-[A-Z][a-z]*)*:(?: |$)",ls[0]): return h
    for l in ls:
        if l=="": break
        k,_,v=l.partition(":"); h.setdefault(k,v.strip())
    return h
def normhost(u):
    h=(urlsplit(u).hostname or "").lower().strip(); h=h[:-1] if h.endswith(".") else h
    return h[4:] if h.startswith("www.") else h
def meta(p):
    h=header(p["text"]); k=h.get("Kind"); 
    if k not in("own","filing","news","aggregator"): k="own" if normhost(p["url"])==DOM else "aggregator"
    t=h.get("Published"); ts=None
    if t and re.fullmatch(r"\d{4}-\d\d-\d\d[Tt]\d\d:\d\d:\d\d(\.\d+)?([Zz]|[+-]\d\d:\d\d)",t):
        try: ts=datetime.fromisoformat(t.upper().replace("Z","+00:00"))
        except ValueError: ts=None
    return k,ts
def expected(pgs):
    out={f:[] for f in O.FIELDS}
    for p in pgs:
        k,ts=meta(p)
        for f in O.FIELDS:
            seen=set()
            for s in O.sentences(O.prose(p["text"])):
                v=O.supported(DOM,f,s)
                if v is not None and v not in seen and len(s)<=500:
                    seen.add(v); out[f].append((v,p["url"],k,ts))
    for f in out: out[f].sort(key=lambda c:(AUTH[c[2]],-(c[3].timestamp()) if c[3] else float("inf"),c[1],c[0]))
    return out
def P(url,text,static=None,kind=None,pub=None,**k):
    h="".join(f"{a}: {b}\n" for a,b in (("Kind",kind),("Published",pub)) if b is not None)
    d={"url":url,"title":"t","text":(h+"\n" if h else "")+text,"company":DOM,**k}
    if static is not None: d["static"]=static
    return d
def build(pgs,refresh=False,**kw):
    fset(pages=pgs,**kw); reset(); h=login(); t=time.time(); exp(post(h,DOM),202); d=wait(h,DOM,90); return h,d,time.time()-t,log()
def compare(lab,pgs,d,lg):
    E=expected(pgs); read={l["url"] for l in lg if l["op"]=="extract" and l.get("render") and not l.get("status")}
    ck(d["state"]=="ready",f"{lab} ready",d["state"])
    for f in O.FIELDS:
        v=d["fields"][f]; got=[(c["value"],c["url"],c["kind"],c["published_at"]) for c in v["candidates"]]
        want=[(a,u,k,ts) for a,u,k,ts in E[f]]
        ok=[(g[0],g[1],g[2]) for g in got]==[(w[0],w[1],w[2]) for w in want] and all((datetime.fromisoformat(g[3]) if g[3] else None)==w[3] for g,w in zip(got,want))
        ck(ok,f"{lab} {f} candidates",got,want)
        vals={json.dumps(c["value"]) for c in v["candidates"]}
        ck(v["status"]==("unknown" if not vals else "known" if len(vals)==1 else "contested"),f"{lab} {f} status",v["status"],vals)
        ck([c["selected"] for c in v["candidates"]]==[True]+[False]*(len(v["candidates"])-1) if v["candidates"] else v["value"] is None,f"{lab} {f} selected",v["candidates"])
        if v["candidates"]:
            ck(v["value"]==v["candidates"][0]["value"],f"{lab} {f} value")
            ck([(c["url"],c["excerpt"],c["provider"]) for c in v["citations"]]==[(c["url"],c["excerpt"],c["provider"]) for c in v["candidates"] if c["value"]==v["value"]],f"{lab} {f} citations",v["citations"])
        for c_ in v["candidates"]:
            ck(O.supported(DOM,f,c_["excerpt"])==c_["value"],f"{lab} {f} excerpt supports",c_)
            pg=[p for p in pgs if p["url"]==c_["url"]]; ck(any(O.ws(c_["excerpt"]) in O.ws(O.prose(p["text"])) for p in pg),f"{lab} excerpt in text",c_)
            ck(c_["retrieved_at"] and datetime.fromisoformat(c_["retrieved_at"])==datetime.fromisoformat(NOW),f"{lab} retrieved_at",c_["retrieved_at"])
    u=sum(l["units"] for l in lg); ck(d["spent_units"]==u<=80,f"{lab} spend",d["spent_units"],u)
def t_rank():
    a="2026-01-10T00:00:00+00:00"
    sets={"authority":[P("https://n.test/a",f"{N} CEO: Ann One.",kind="news",pub="2026-02-20T00:00:00Z"),P(f"https://{DOM}/x",f"{N} CEO: Bob Two.",kind="own",pub="2020-01-01T00:00:00Z"),P("https://g.test/q",f"{N} CEO: Cat Three.",kind="aggregator",pub="2026-02-28T00:00:00Z")],
    "own=filing recency":[P("https://f.test/1",f"{N} CEO: Ann One.",kind="filing",pub=a),P(f"https://{DOM}/2",f"{N} CEO: Bob Two.",kind="own",pub="2026-01-10T00:00:01+00:00")],
    "same instant offsets":[P("https://b.test/1",f"{N} CEO: Ann One.",kind="news",pub="2026-01-10T02:00:00+02:00"),P("https://a.test/1",f"{N} CEO: Bob Two.",kind="news",pub="2026-01-10T00:00:00Z"),P("https://c.test/1",f"{N} CEO: Cat Three.",kind="news",pub="2026-01-10T00:30:00+01:00")],
    "fraction":[P("https://a.test/1",f"{N} CEO: Ann One.",kind="news",pub="2026-01-10T00:00:00.100Z"),P("https://b.test/1",f"{N} CEO: Bob Two.",kind="news",pub="2026-01-10T00:00:00.2+00:00")],
    "null pub last in authority":[P("https://a.test/1",f"{N} CEO: Ann One.",kind="news"),P("https://z.test/1",f"{N} CEO: Bob Two.",kind="news",pub="1990-01-01T00:00:00Z"),P("https://y.test/1",f"{N} CEO: Cat Three.",kind="aggregator",pub="2026-02-01T00:00:00Z")],
    "bad headers":[P("https://a.test/1",f"{N} CEO: Ann One.",kind="Own",pub="2026-01-10"),P(f"https://www.{DOM}/1",f"{N} CEO: Bob Two.",kind="blog",pub="2026-01-10T00:00:00"),P(f"https://sub.{DOM}/1",f"{N} CEO: Cat Three.",pub="yesterday"),P(f"https://{DOM}.evil.test/1",f"{N} CEO: Dan Four.",pub="2026-13-01T00:00:00Z"),P(f"https://{DOM.upper()}:8443/1",f"{N} CEO: Eve Five.")],
    "multi value page":[P("https://a.test/1",f"{N} CEO: Bob Two. {N} CEO: Ann One. {N} CEO: Bob Two. {N} was founded in 2015. {N} was founded in 2009."),P("https://a.test/0",f"{N} was founded in 2011.")],
    "url code point":[P("https://a.test/Z",f"{N} CEO: Ann One."),P("https://a.test/a",f"{N} CEO: Bob Two."),P("https://a.test/é",f"{N} CEO: Cat Three."),P("https://a.test/-",f"{N} CEO: Dan Four.")],
    "same value many pages":[P(f"https://{x}.test/1",f"{N} CEO: Ann One.",kind=k) for x,k in (("c","news"),("a","aggregator"),("b","filing"))],
    "static only fact":[P(f"https://{DOM}/h",f"{N} is a company.",static=f"{N} CEO: Hidden Person.\n{N} is a company."),P(f"https://{DOM}/i",f"{N} CEO: Shown Person.",static="Loading.")],
    "facts header trap":[P(f"https://{DOM}/h",'Facts: {"ceo":"Wrong Person"}\nKind: news\n\n'+f"{N} CEO: Real Person.")],
    "crlf header":[{"url":"https://q.test/1","title":"t","company":DOM,"text":f"Kind: filing\r\nPublished: {a}\r\n\r\n{N} CEO: Ann One.\r\nX"}],
    "dup kind lines":[]}
    for lab,ps in sets.items():
        if not ps: continue
        h,d,dt,lg=build(ps); compare(lab,ps,d,lg)
        ck(not any(l["op"]=="extract" and not l.get("render") for l in lg),f"{lab} plain extract used") if lab=="static only fact" else None
    h,d,dt,lg=build(sets["authority"]); d1=d; h,d2,_,_=build(list(reversed(sets["authority"]))); ck(d1["fields"]==d2["fields"],"order independent")
def t_research():
    pg=P("https://only.test/r",f"{N} CEO: Page Person. {N} was founded in 2014.",tags=["never-a-query-term"])
    cl={"ceo":{"value":"Claim Person","citations":[{"url":"https://only.test/r","excerpts":["Somebody leads it."]}]}}
    h,d,dt,lg=build([pg],claims=cl); compare("cited page read",[pg],d,lg)
def t_429():
    ps=[P(f"https://{DOM}/{i}",t) for i,t in enumerate((f"{N} CEO: Ann One.",f"{N} was founded in 2014.",f"{N} is headquartered in Lisbon."))]
    for ops in (["search"],["extract"],["start"],["poll"],["result"],["search","extract","start","poll","result"]):
        for n in (1,3):
            h,d,dt,lg=build(ps,limit429={"n":n,"ops":ops}); E=expected(ps); early=[l for l in lg if l.get("early") and l.get("status")==429]
            compare(f"429 {ops} x{n}",ps,d,lg); ck(not early,f"429 {ops} x{n} early repeats",len(early),[l["op"] for l in early][:8])
            ex=[l for l in lg if l["op"]=="search" and l.get("query")==DOM and not l.get("status")]; ck(len(ex)==1,f"429 {ops} x{n} exact search",len(ex))
            print("  429",ops,n,round(dt,1),"spent",d["spent_units"],"n429",sum(l.get("status")==429 for l in lg))
def t_budget():
    ps=[P(f"https://p{i}.test/{i}",f"{N} note {i}.") for i in range(40)]; ps[25]["text"]=f"{N} CEO: Far Away."
    h,d,dt,lg=build(ps); u=sum(l["units"] for l in lg); ck(d["spent_units"]==u<=80,"budget spend",d["spent_units"],u); print("  40 pages:",u,{o:sum(l["op"]==o for l in lg) for o in("search","extract","start")},round(dt,1))
    for m,kw in (("drop",{}),("nopage",{}),("status",{"status":500})):
        h,d,dt,lg=build(ps[:12],faults=[{"op":"extract","mode":m,"every":2,**kw}]); u=sum(l["units"] for l in lg); ck(d["spent_units"]==u<=80,f"render fault {m} spend",d["spent_units"],u)
    h,d,dt,lg=build(ps[:20],latency=.95,run_seconds=3); print("  latency .95:",round(dt,2),d["spent_units"]); ck(dt<10,"10 s",dt)
def t_import(old):
    """Upgrade: OLD = base URL of a stage-1 service on the same fake."""
    oc=httpx.Client(base_url=old,timeout=15); ps=[P(f"https://{DOM}/a",f"{N} CEO: Ann One. {N} was founded in 2014.",kind="own",pub="2026-01-10T00:00:00Z"),P("https://z.test/b",f"{N} CEO: Bob Two. {N} is headquartered in Lisbon.",kind="news")]
    fset(pages=ps); ck(oc.post("/_test/reset",json=FX).status_code==204,"old reset"); tok=oc.post("/auth/login",json={"email":"ada@example.com","password":PW}).json()["token"]; h={"Authorization":"Bearer "+tok}
    r0=oc.post("/dossiers",json={"domain":DOM},headers={**h,"Idempotency-Key":"k1"})
    while oc.get(f"/dossiers/{DOM}",headers=h).json()["state"]=="building": time.sleep(.1)
    od=oc.get(f"/dossiers/{DOM}",headers=h).json(); e=oc.get("/_test/export").json(); n=len(log()); reset()
    exp(c.post("/_test/import",json=e),204,label="import stage-1 export"); ck(len(log())==n,"import calls")
    r=c.get(f"/dossiers/{DOM}",headers=h); exp(r,200); d=r.json(); ck((d["spent_units"],d["researched_at"],d["dossier_id"])==(od["spent_units"],od["researched_at"],od["dossier_id"]),"identity",d)
    E=expected(ps)
    for f in O.FIELDS:
        got=sorted((str(x["value"]),x["url"]) for x in d["fields"][f]["candidates"]); want=sorted((str(a),u) for a,u,_,_ in E[f]); ck(got==want,f"import {f}",got,want)
        for x in d["fields"][f]["candidates"]: ck(x["retrieved_at"]==od["researched_at"],"import retrieved_at",x["retrieved_at"]); 
    print("  kinds",[(x["kind"],x["published_at"]) for x in d["fields"]["ceo"]["candidates"]], d["fields"]["ceo"]["status"], d["fields"]["ceo"]["value"])
    r=c.post("/dossiers",json={"domain":DOM},headers={**h,"Idempotency-Key":"k1"}); ck(r.status_code==200 and r.json()==r0.json(),"replay after upgrade",r.text)
    e2=c.get("/_test/export").json(); exp(c.post("/_test/import",json=e2),204); ck(c.get(f"/dossiers/{DOM}",headers=h).json()==d and c.get("/_test/export").json()==e2,"stage 2 round trip")
def t_accept():
    reset(); h=login(); fset(pages=[]); post(h,DOM); wait(h,DOM)
    H={"Accept":"text/html,application/xhtml+xml,*/*;q=0.8"}
    for p in ("/",f"/dossiers/{DOM}",f"/dossiers/WWW.{DOM}",f"/dossiers/{DOM}/evidence","/contested","/signup","/login","/dossiers/none.test"):
        r=c.get(p,headers=H); ck(r.status_code==200 and "text/html" in r.headers.get("content-type",""),f"html {p}",r.status_code,r.headers.get("content-type"))
        ck(not re.search(r'(?:src|href)="(?:https?:)?//',r.text),f"external asset {p}")
    for a in ("application/json","*/*",None):
        r=c.get(f"/dossiers/{DOM}",headers={**h,**({"Accept":a} if a else {})}); ck(r.headers["content-type"].startswith("application/json"),f"json for {a}",r.headers["content-type"])
    r=c.get("/dossiers",headers={**h,"Accept":"*/*"}); ck(r.headers["content-type"].startswith("application/json"),"list json")
for n,f in list(globals().items()):
    if n.startswith("t_") and (not WHICH or n[2:] in [w.split("=")[0] for w in WHICH]):
        if n=="t_import":
            o=[w.split("=")[1] for w in WHICH if w.startswith("import=")]
            if not o: continue
        print("==",n[2:]); k=len(fails)
        try: f(*o) if n=="t_import" else f()
        except Exception: import traceback; traceback.print_exc(); fails.append(n)
        print("==",n[2:],"failures",len(fails)-k)
