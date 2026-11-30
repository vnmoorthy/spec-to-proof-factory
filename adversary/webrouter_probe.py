import os, json, time, urllib.request, web_router
from web_router import WebRouter
os.environ.update(NIMBLE_API_KEY="k", NIMBLE_BASE_URL="http://127.0.0.1:9555", TAVILY_API_KEY="k")
B="http://127.0.0.1:9555"
def ctl(p,b=None):
    return json.load(urllib.request.urlopen(urllib.request.Request(B+p,data=json.dumps(b).encode() if b is not None else None)))
pages=[{"url":"https://a-b.test/about","title":"t","text":"Date: x\n\nA B was founded in 2014.","company":"a-b.test"},
 {"url":"https://a-b.test/login","title":"t","text":"A B was founded in 2014. "*100,"company":"a-b.test"},
 {"url":"https://a-b.test/x","title":"t","text":"A B staff. Please log in to continue. Checking your browser before accessing. Sign in to continue","company":"a-b.test"}]
def r(**k): return WebRouter("nimble",provider_config={"nimble":{"max_retries":0,"timeout":3,**k},"tavily":{"api_base_url":B,"timeout":3}})
def t(label,fn):
    ctl("/_fake/clear",{}) if False else None
    s=time.time()
    try:
        x=fn(); print(label,"OK",round(time.time()-s,2),repr(x)[:330])
    except Exception as e:
        print(label,"EXC",round(time.time()-s,2),type(e).__module__+"."+type(e).__name__,"kind",getattr(e,"kind",None),"status",getattr(e,"status_code",None),"orig",type(getattr(e,"original",None)).__name__, str(e)[:150])
    log=ctl("/_fake/log"); print("   calls:",[(l["op"],l.get("depth"),l["units"],l.get("fault")) for l in log])
def F(*f): ctl("/_fake/clear",{}); ctl("/_fake/set",{"pages":pages,"faults":list(f),"claims":{"ceo":{"value":"Dana Ruiz","path":"ceo","citations":[{"url":"https://a-b.test/about","excerpts":["Dana Ruiz is CEO of A B.","second"]}]}}})
R=r()
for d in("lite","fast","deep"):
    F(); t("nimble "+d,lambda:[(x.url,x.content) for x in R.search("a-b.test",search_depth=d,max_results=10,data_apis=False).results])
F(); t("extract",lambda:R.extract(pages[0]["url"],format="markdown",data_apis=False).documents)
F(); t("extract /login",lambda:R.extract(pages[1]["url"],format="markdown",data_apis=False).documents[0].url)
F(); t("extract wall",lambda:R.extract(pages[2]["url"],format="markdown",data_apis=False).documents[0].url)
F(); t("extract missing",lambda:R.extract("https://zz.test/",format="markdown",data_apis=False))
F({"op":"extract","mode":"page404"}); t("extract page404",lambda:R.extract(pages[0]["url"],data_apis=False))
for st in (400,401,404,408,429,500,503):
    F({"op":"extract","mode":"status","status":st}); t(f"extract http {st}",lambda:R.extract(pages[0]["url"],data_apis=False))
F({"op":"search","mode":"status","status":500}); t("search 500",lambda:R.search("a-b.test"))
F({"op":"search","mode":"status","status":429}); t("search 429 default retries",lambda:WebRouter("nimble").search("a-b.test"))
F({"op":"search","mode":"drop"}); t("search drop",lambda:R.search("a-b.test"))
F({"op":"search","mode":"drop"}); t("search drop default retries",lambda:WebRouter("nimble").search("a-b.test"))
F({"op":"search","mode":"hang","seconds":6}); t("search hang",lambda:R.search("a-b.test"))
F({"op":"search","mode":"badjson"}); t("search badjson",lambda:R.search("a-b.test"))
F({"op":"extract","mode":"badjson"}); t("extract badjson",lambda:R.extract(pages[0]["url"],data_apis=False))
sch={"type":"object","properties":{"ceo":{"type":["string","null"]}}}
F(); t("research",lambda:R.research("a-b.test ceo",output_schema=sch,timeout=30))
F(); t("research raw",lambda:json.dumps(R.research("a-b.test ceo",output_schema=sch,timeout=30).raw[1]["output"]))
F({"op":"start","mode":"status","status":500}); t("research start500",lambda:R.research("a-b.test ceo",output_schema=sch))
F({"op":"poll","mode":"status","status":500,"times":1}); t("research poll500",lambda:R.research("a-b.test ceo",output_schema=sch))
F({"op":"result","mode":"status","status":500,"times":1}); t("research result500",lambda:R.research("a-b.test ceo",output_schema=sch))
def job():
    j=R.submit_research("a-b.test ceo",output_schema=sch); n=0
    while not j.progress.is_terminal: time.sleep(.2); j.status(); n+=1
    return n,j.progress.state,j.progress.response
F(); t("job manual poll",job)
for d in("lite","fast","deep"):
    F(); t("tavily "+d,lambda:[(x.url,x.content[:40]) for x in R.search("a-b.test",provider="tavily",search_depth=d,data_apis=False).results])
for st in (400,401,403,429,432,404,422,500,503):
    F({"op":"tavily_search","mode":"status","status":st}); t(f"tavily http {st}",lambda:R.search("a-b.test",provider="tavily"))
F({"op":"tavily_search","mode":"hang","seconds":6}); t("tavily hang",lambda:R.search("a-b.test",provider="tavily"))
F({"op":"tavily_search","mode":"drop"}); t("tavily drop",lambda:R.search("a-b.test",provider="tavily"))
F(); t("tavily extract 2",lambda:R.extract([pages[0]["url"],"https://zz.test/"],provider="tavily",data_apis=False))
F(); t("tavily extract none",lambda:R.extract(["https://zz.test/"],provider="tavily",data_apis=False))
