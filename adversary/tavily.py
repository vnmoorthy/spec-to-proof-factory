import sys; B,F=sys.argv[1:3]; sys.argv=["attack.py",B,F,"none"]
exec(open(__file__.rsplit("/",1)[0]+"/attack.py").read())
dom="acme-robotics.test"; ps=pages(dom,4)
T=lambda m,**k:[{"op":o,"mode":m,**k} for o in("tavily_search","tavily_extract")]
N=lambda m,ops=("search","extract","start"),**k:[{"op":o,"mode":m,**k} for o in ops]
for lab,f in [("both",[]),("nimble all 500",N("status",status=500)),("nimble all 429",N("status",status=429)),("nimble drop",N("drop")),("nimble search500",N("status",("search",),status=500)),("nimble extract500",N("status",("extract",),status=500)),("nimble extract nopage",N("nopage",("extract",))),("nimble search drop",N("drop",("search",))),
  ("tavily 429",T("status",status=429)),("tavily 500",T("status",status=500)),("tavily 432",T("status",status=432)),("tavily 401",T("status",status=401)),("tavily drop",T("drop")),("tavily badjson",T("badjson")),("tavily nopage + nimble ext 500",T("nopage")+N("status",("extract",),status=500)),("both all 500",[{"op":"*","mode":"status","status":500}]),("both all drop",[{"op":"*","mode":"drop"}]),("nimble500 tavily drop every2",N("status",status=500)+T("drop",every=2)),("every2 503",[{"op":"*","mode":"status","status":503,"every":2}]),("tavily search hang 3s",T("hang",seconds=3)),("tavily ext 404",[{"op":"tavily_extract","mode":"status","status":404}]+N("status",("extract",),status=500))]:
    n0=len(fails); fset(pages=ps,faults=f); reset(); h=login(); t=time.time(); post(h,dom); d=wait(h,dom,90); dt=time.time()-t; lg=log(); u=sum(l["units"] for l in lg); u2=u+sum((1 if l["op"]=="extract" else 2) for l in lg if l["op"] in("extract","tavily_extract") and l.get("status") in(404,410))
    ck(d["spent_units"] in(u,u2) and d["spent_units"]<=80,f"spend {lab}",d["spent_units"],u,u2,[(l["op"],l["units"],l.get("fault")) for l in lg])
    ex=[l for l in lg if l["op"] in("search","tavily_search") and l.get("query")==dom and not l.get("status") and l.get("fault") not in("drop","badjson")]
    ck(len(ex)==1 or "both all" in lab or lab.startswith("nimble500 tav"),f"exact {lab}",[(l["op"],l.get("query"),l.get("status"),l.get("fault")) for l in lg if "search" in l["op"]])
    served={p["url"]:{"nimble" if l["op"] in("extract",) else "tavily" for l in lg if (l["op"]=="extract" and l["url"]==p["url"] and not l.get("status") and l.get("fault") not in("drop","badjson","nopage")) or (l["op"]=="tavily_extract" and p["url"] in l["urls"] and not l.get("status") and l.get("fault") not in("drop","badjson","nopage"))} for p in ps}
    for l in lg:
        if l["op"] in("search","tavily_search") and l["depth"]=="deep" and not l.get("status") and l.get("fault") not in("drop","badjson"):
            for p in ps: served[p["url"]].add("nimble" if l["op"]=="search" else "tavily")
    provs=set()
    for fl,v in d["fields"].items():
        for ct in v["citations"]: provs.add(ct["provider"]); ck(ct["provider"] in served.get(ct["url"],()),f"provider {lab}",ct,served.get(ct["url"]))
    print(lab.ljust(32),d["state"],d["spent_units"],u,"known",sum(v["value"] is not None for v in d["fields"].values()),provs,round(dt,1),{o:sum(l["op"]==o for l in lg) for o in("search","extract","start","tavily_search","tavily_extract")},"FAIL" if len(fails)>n0 else "")
