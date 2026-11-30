import sys; B,F,OLD=sys.argv[1:4]; sys.argv=["stage2.py",B,F,"none"]
exec(open(__file__.rsplit("/",1)[0]+"/stage2.py").read())
oc=httpx.Client(base_url=OLD,timeout=15)
def ostart(pgs,**kw):
    fset(pages=pgs,**kw); oc.post("/_test/reset",json=FX); tok=oc.post("/auth/login",json={"email":"ada@example.com","password":PW}).json()["token"]; h={"Authorization":"Bearer "+tok}
    oc.post("/dossiers",json={"domain":DOM},headers={**h,"Idempotency-Key":"k1"}); return h
def owait(h):
    while True:
        d=oc.get(f"/dossiers/{DOM}",headers=h).json()
        if d["state"]!="building": return d
        time.sleep(.05)
def refresh(h,k): oc.post(f"/dossiers/{DOM}/refresh",headers={**h,"Idempotency-Key":k})
def imp(lab,e,h,want,od):
    reset(); exp(c.post("/_test/import",json=e),204,label=lab+" import"); d=c.get(f"/dossiers/{DOM}",headers=h).json()
    ck(d["state"]==od["state"] and d["researched_at"]==od["researched_at"] and d["spent_units"]==od["spent_units"],lab+" identity",d["state"],d["researched_at"],d["spent_units"],od["state"],od["spent_units"])
    for f in O.FIELDS:
        got=sorted((str(x["value"]),x["url"]) for x in d["fields"][f]["candidates"]); w=sorted((str(a),u) for a,u in want.get(f,[])); ck(got==w,f"{lab} {f}",got,"want",w)
    print("  done",lab); return d
A=P(f"https://{DOM}/a",f"{N} CEO: Ann One."); Bp=P("https://b.test/b",f"{N} CEO: Bob Two."); C=P("https://c.test/c",f"{N} note.")
# 1 export mid refresh that already gathered a new page
h=ostart([A]); od=owait(h); fset(pages=[A,Bp],run_seconds=6); refresh(h,"r"); time.sleep(2.0); e=oc.get("/_test/export").json(); imp("mid-refresh",e,h,{"ceo":[("Ann One",A["url"])]},od); owait(h)
# 2 unknown dossier then mid refresh
h=ostart([C]); od=owait(h); fset(pages=[A,Bp],run_seconds=6); refresh(h,"r"); time.sleep(2.0); e=oc.get("/_test/export").json(); imp("unknown mid-refresh",e,h,{},od); owait(h)
# 3 two ready builds, second loses a page; and second gains
h=ostart([A,Bp]); owait(h); fset(pages=[A]); refresh(h,"r"); od=owait(h); imp("second ready loses page",oc.get("/_test/export").json(),h,{"ceo":[("Ann One",A["url"])]},od)
h=ostart([A]); owait(h); fset(pages=[A,Bp]); refresh(h,"r"); od=owait(h); imp("second ready gains page",oc.get("/_test/export").json(),h,{"ceo":[("Ann One",A["url"]),("Bob Two",Bp["url"])]},od)
# 4 ready then empty ready (all unknown)
h=ostart([A]); owait(h); fset(pages=[]); refresh(h,"r"); od=owait(h); imp("ready then empty ready",oc.get("/_test/export").json(),h,{},od)
# 5 ready then failed refresh
h=ostart([A]); owait(h); fset(pages=[],faults=[{"op":"*","mode":"status","status":500}]); refresh(h,"r"); od=owait(h); imp("ready then failed",oc.get("/_test/export").json(),h,{"ceo":[("Ann One",A["url"])]},od)
# 6 never built (mid first build)
h=ostart([A],run_seconds=6); time.sleep(2); e=oc.get("/_test/export").json(); od={"state":"failed","researched_at":None,"spent_units":0}; imp("mid first build",e,h,{},od); owait(h)
# 7 research claims
cl={"ceo":{"value":"Cat Three","citations":[{"url":"https://cl.test/x","excerpts":["Cat Three is the CEO of Acme Robotics."]}]}}
h=ostart([A],claims=cl); od=owait(h); imp("claim text served",oc.get("/_test/export").json(),h,{"ceo":[("Ann One",A["url"]),("Cat Three","https://cl.test/x")]},od)
# 8 multi value page + other dossiers sharing urls
M=P("https://m.test/m",f"{N} CEO: Ann One. {N} CEO: Bob Two.\n{N} was founded in 2009.")
h=ostart([M]); od=owait(h); oc.post("/dossiers",json={"domain":"other.test"},headers={**h,"Idempotency-Key":"o"}); time.sleep(3); imp("multi",oc.get("/_test/export").json(),h,{"ceo":[("Ann One",M["url"]),("Bob Two",M["url"])],"founded_year":[(2009,M["url"])]},od)
print("UPGRADE FAIL",len(fails))
