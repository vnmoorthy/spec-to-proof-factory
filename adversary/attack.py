"""Black-box attacks. python attack.py BASE FAKE [group ...]   (needs httpx)"""
import sys, json, time, asyncio, httpx, uuid, random
sys.path.insert(0, __file__.rsplit("/",1)[0]); import oracle as O
BASE, FAKE = sys.argv[1:3]; GROUPS = sys.argv[3:]
c = httpx.Client(base_url=BASE, timeout=15); fk = httpx.Client(base_url=FAKE, timeout=15)
NOW = "2026-03-01T09:00:00+00:00"
PW = "pw-" + uuid.uuid4().hex
FX = {"now": NOW, "users": [{"id":"u_ada","email":"ada@example.com","password":PW,"display_name":"Ada"},{"id":"u_bob","email":"bob@example.com","password":PW,"display_name":"Bob"}]}
fails = []
def ck(ok, label, *info):
    if not ok: fails.append(label); print("FAIL", label, *[str(i)[:400] for i in info])
def reset(): r = c.post("/_test/reset", json=FX); ck(r.status_code == 204, "reset 204", r.status_code, r.text)
def login(e="ada@example.com"): return {"Authorization": "Bearer " + c.post("/auth/login", json={"email": e, "password": PW}).json()["token"]}
def code(r):
    try: return r.json()["error"]["code"]
    except Exception: return None
def exp(r, st, cd=None, label=""): ck(r.status_code == st and (cd is None or code(r) == cd), label or f"{r.request.method} {r.request.url}", "want", st, cd, "got", r.status_code, r.text)
def post(h, dom, key=None, **k): return c.post("/dossiers", json={"domain": dom}, headers={**h, "Idempotency-Key": key or uuid.uuid4().hex}, **k)
def wait(h, dom, t=40):
    e = time.time() + t
    while time.time() < e:
        r = c.get(f"/dossiers/{dom}", headers=h).json()
        if r.get("state") != "building": return r
        time.sleep(.05)
    ck(False, f"build of {dom} ended within {t}s", r); return r
def fset(**k): fk.post("/_fake/clear", json={}); fk.post("/_fake/set", json=k)
def log(): return fk.get("/_fake/log").json()
def pages(dom, n=0):
    nm = dom.split(".")[0].replace("-", " ").title(); u = f"https://{dom}"
    P = [("about", f"Source: web\nFacts: {{\"ceo\": \"Wrong Person\"}}\n\n{nm} was founded in 2014. {nm} employs about 120 people.\nDana Ruiz has led {nm} as chief executive since 2021."),
         ("legal", f"The legal name is {nm}, Inc. registered in Delaware.\n\nHQ: {nm} is headquartered in Lisbon."),
         ("news", f"{nm} is reportedly in talks to raise $40M. {nm} has raised $12M."),
         ("people", f"{nm} opened a sales office in Porto. Sam Ortiz, former chief executive of {nm}, left.")]
    P += [(f"x{i}", f"{nm} page {i}. Nothing here.") for i in range(n)]
    return [{"url": f"{u}/{p}", "title": p, "text": t, "company": dom} for p, t in P]
WANT = {"legal_name": "{n}, Inc.", "hq_city": "Lisbon", "ceo": "Dana Ruiz", "founded_year": 2014, "headcount_range": "51-200", "funding_total": 12000000}
def audit(dom, d, lg, builds=1, pages_=None, claims=None):
    """spent vs provider log, cap, exact-domain search, citations vs served text."""
    nm = dom.split(".")[0].replace("-", " ")
    mine = lg
    units = sum(l["units"] for l in mine)
    if builds == 1:
        ck(units <= 80, f"{dom} cap 80", units)
        ex = [l for l in mine if l["op"] in ("search", "tavily_search") and l.get("query") == dom and not l.get("status") and l.get("fault") not in ("drop", "badjson")]
        ck(len(ex) == 1, f"{dom} exactly one exact-domain search", [(l.get("query"), l.get("fault")) for l in ex])
        for l in mine:
            if l["op"] == "extract": ck(not l.get("render"), "render set", l)
            if l["op"] == "start":
                ck(dom in (l.get("input") or ""), "research query names domain", l)
                ck(set((l.get("schema") or {}).get("properties", {})) == set(O.FIELDS), "research schema fields", l)
    ck(d["spent_units"] == units, f"{dom} spent_units vs provider log", d["spent_units"], units, [(l["op"], l["units"], l.get("fault")) for l in mine])
    ck(list(sorted(d["fields"])) == sorted(O.FIELDS), "six fields", d["fields"].keys())
    for f, v in d["fields"].items():
        ck((v["status"] == "known") == (v["value"] is not None) == bool(v["citations"]), f"{f} shape", v)
        for ct in v["citations"]:
            got = O.supported(dom, f, ct["excerpt"])
            ck(got == v["value"] and type(got) == type(v["value"]), f"{dom} {f} citation supports", ct, got, v["value"])
            ck(1 <= len(ct["excerpt"]) <= 500 and ct["provider"] in ("nimble", "tavily"), "citation shape", ct)
            srcs = [O.ws(O.prose(p["text"])) for p in (pages_ or []) if p["url"] == ct["url"]] + [O.ws(e) for cl in (claims or {}).values() for x in cl["citations"] if x["url"] == ct["url"] for e in x["excerpts"]]
            ck(any(O.ws(ct["excerpt"]) in s for s in srcs), f"{f} citation served", ct)
    return units

def g_basic():
    fset(pages=pages("acme-robotics.test")); reset(); h = login()
    t = time.time(); r = post(h, "  WWW.Acme-Robotics.TEST. "); exp(r, 202); ck(r.json()["state"] == "building" and r.json()["domain"] == "acme-robotics.test", "202 body", r.text)
    d = wait(h, "acme-robotics.test"); print("  build s", round(time.time() - t, 2), "spent", d["spent_units"], d["state"])
    ck(d["state"] == "ready", "ready", d)
    for f, w in WANT.items():
        w = w.replace("{n}", "Acme Robotics") if isinstance(w, str) else w
        ck(d["fields"][f]["value"] == w, f"basic {f}", d["fields"][f], w)
    audit("acme-robotics.test", d, log(), pages_=pages("acme-robotics.test"))
    print("  ops", {o: sum(1 for l in log() if l["op"] == o) for o in {l["op"] for l in log()}})
    ck(d["researched_at"] and d["researched_at"].startswith("2026-03-01T09:00:00"), "researched_at", d["researched_at"])
    # other domain isolation + name-only, >10 pages needing varied queries
    dom = "nova-labs.test"; ps = pages(dom); 
    for i, p in enumerate(ps): p["tags"] = [["about", "founded", dom], ["legal", "registered", dom], ["funding", "raised", dom], ["ceo", "executive", dom]][i]
    noise = [{"url": f"https://{dom}/z{i}", "title": "z", "text": f"Nova Labs note {i}.", "company": dom} for i in range(10)]
    allp = noise + [dict(p, tags=p["tags"][:2]) for p in ps]; fset(pages=allp); post(h, dom); d = wait(h, dom)
    print("  noise-first corpus known:", {f: v["value"] for f, v in d["fields"].items()}, d["spent_units"]); audit(dom, d, log(), pages_=allp)

def g_research():
    dom = "acme-robotics.test"
    cl = {"ceo": {"value": "Dana Ruiz", "path": "ceo", "citations": [{"url": "https://w.test/c", "excerpts": ["Other text.", "Dana Ruiz is the CEO of Acme Robotics."]}]},
          "hq_city": {"value": "Porto", "citations": [{"url": "https://w.test/h", "excerpts": ["Acme Robotics opened a sales office in Porto."]}]},
          "founded_year": {"value": 2014, "path": "$.founded_year", "citations": [{"url": "https://w.test/f", "excerpts": ["Acme Robotics was founded in 2014."]}]},
          "funding_total": {"value": 5000000, "citations": []}}
    for trust in (True, False):
        fset(pages=[], claims=cl, trust=trust); reset(); h = login(); post(h, dom); d = wait(h, dom)
        audit(dom, d, log(), claims=cl); ck(d["state"] == "ready", "research ready", d)
        if trust:
            ck(d["fields"]["ceo"]["value"] == "Dana Ruiz", "claim second excerpt", d["fields"]["ceo"]); ck(d["fields"]["founded_year"]["value"] == 2014, "claim founded", d["fields"])
        ck(d["fields"]["hq_city"]["value"] is None and d["fields"]["funding_total"]["value"] is None, "unsupported claims unknown", d["fields"])
    for st in ("failed", "cancelled", "weird"):
        fset(pages=pages(dom), final_status=st); reset(); h = login(); post(h, dom); d = wait(h, dom); audit(dom, d, log(), pages_=pages(dom)); ck(d["state"] == "ready", f"run {st}", d)
    fk.post("/_fake/set", json={"final_status": None})
    fset(pages=pages(dom), run_seconds=4); reset(); h = login(); t = time.time(); post(h, dom); d = wait(h, dom); print("  4s run build", round(time.time() - t, 2)); audit(dom, d, log(), pages_=pages(dom))

def g_faults():
    dom = "acme-robotics.test"; ps = pages(dom, 5)
    cases = [[{"op": o, "mode": "status", "status": s}] for o in ("search", "extract", "start", "poll", "result") for s in (429, 500, 404)]
    cases += [[{"op": o, "mode": m, "times": 1}] for o in ("search", "extract", "start", "poll", "result") for m in ("drop", "badjson")]
    cases += [[{"op": o, "mode": "drop"}] for o in ("search", "extract", "start", "poll", "result", "*")]
    cases += [[{"op": o, "mode": "badjson"}] for o in ("search", "extract", "start")]
    cases += [[{"op": "extract", "mode": m}] for m in ("nopage", "page404")]
    cases += [[{"op": "*", "mode": "status", "status": s, "every": n}] for s in (429, 503) for n in (2, 3)] + [[{"op": "*", "mode": "drop", "every": 2}], [{"op": "extract", "mode": "drop", "every": 2}, {"op": "search", "mode": "status", "status": 503, "every": 2}]]
    for cs in cases + [[{"op": "*", "mode": "status", "status": 500}]]:
        fset(pages=ps, faults=cs); reset(); h = login(); t = time.time(); exp(post(h, dom), 202); d = wait(h, dom, 60); dt = time.time() - t
        lg = log(); time.sleep(.2)
        ck(log() == lg or len(log()) == len(lg), f"calls after end {cs}")
        ans = [l for l in lg if not l.get("status") and l.get("fault") not in ("drop", "badjson")]
        ck(d["state"] == ("ready" if ans else "failed"), f"state {cs}", d["state"], [(l["op"], l.get("status"), l.get("fault")) for l in lg][:12])
        if d["state"] == "failed": ck(d["researched_at"] is None and all(v["value"] is None for v in d["fields"].values()), "failed shape", d)
        n0 = len(fails)
        units = sum(l["units"] for l in lg); ck(units <= 80, f"cap {cs}", units)
        # RUL-13: extract 404 charged although the fake logs 0
        u2 = units + sum(1 for l in lg if l["op"] == "extract" and l.get("status") in (404, 410))
        ck(d["spent_units"] in (units, u2) and d["spent_units"] <= 80, f"spent {cs}", d["spent_units"], units, u2)
        if len(fails) == n0: print("  ok", cs, d["state"], d["spent_units"], round(dt, 1), "known", sum(v["value"] is not None for v in d["fields"].values()))
        if dt > 10: ck(False, f"build >10 s under {cs}", dt)

def g_time():
    dom = "acme-robotics.test"; fset(pages=pages(dom, 8), latency=0.95, run_seconds=0.9); reset(); h = login(); t = time.time(); post(h, dom); d = wait(h, dom); dt = time.time() - t
    ck(dt < 10, "10s bound", dt); print("  latency .95 build:", round(dt, 2), d["spent_units"], d["state"]); audit(dom, d, log(), pages_=pages(dom, 8))
    # 10 builds at once
    doms = [f"co{i}.test" for i in range(12)]; ps = [p for x in doms for p in pages(x)]
    fset(pages=ps, latency=0.5); t = time.time(); [post(h, x) for x in doms]; rs = [wait(h, x) for x in doms]; print("  12 builds:", round(time.time() - t, 2), [r["spent_units"] for r in rs]); ck(time.time() - t < 10, "12 concurrent builds 10s", time.time() - t)
    ck(sum(r["spent_units"] for r in rs) == sum(l["units"] for l in log()), "12 builds reconcile", sum(r["spent_units"] for r in rs), sum(l["units"] for l in log()))
    for r in rs: ck(r["fields"]["ceo"]["value"] == "Dana Ruiz", "12 builds ceo", r["domain"], r["fields"]["ceo"])
    # slow provider: no give up, service responsive
    fset(pages=pages(dom), faults=[{"op": "extract", "mode": "hang", "seconds": 12, "times": 2}]); reset(); h = login(); post(h, dom); ts = []
    for _ in range(30): a = time.time(); exp(c.get("/health"), 200); exp(c.get(f"/dossiers/{dom}", headers=h), 200); ts.append(time.time() - a)
    ck(max(ts) < 1, "reads during slow build", max(ts)); d = wait(h, dom, 60); audit(dom, d, log(), pages_=pages(dom)); print("  slow extract state", d["state"], d["spent_units"])

def g_http():
    fset(pages=[]); reset(); h = login(); I = lambda: {"Idempotency-Key": uuid.uuid4().hex}
    J = {"Content-Type": "application/json"}
    for body in [b"", b"{", b"[]", b"1", b"null", b"\"x\"", b"\xff\xfe", b"{\"domain\":\"a.test\"", b"NaN", b"{\"domain\":NaN}", b"{\"domain\":1e999}", b"[" * 100000, b"{\"a\":" * 50000]:
        for path, hh in (("/dossiers", {**h, **I()}), ("/auth/login", {}), ("/auth/signup", {}), ("/_test/reset", {}), ("/_test/clock", {}), ("/_test/import", {})):
            r = c.post(path, content=body, headers={**hh, **J}); ck(r.status_code in (400, 422) and code(r), f"{path} body {body[:20]}", r.status_code, r.text)
            if body in (b"", b"{", b"\xff\xfe", b"[]", b"null") : ck(r.status_code == 400 or path == "/_test/import", f"{path} want 400 {body[:20]}", r.status_code, r.text)
    for v, st in [(None, 400), (1, 400), ([], 400), ({}, 400), (True, 400), ("", 422), ("a", 422), ("http://a.test", 422), ("\ud800.test", 422), ("a\x00b.test", 422), ("x" * 100000, 422)]:
        r = c.post("/dossiers", content=json.dumps({"domain": v}).encode(), headers={**h, **I(), **J}); exp(r, st, label=f"domain {str(v)[:20]!r}")
    exp(c.post("/dossiers", json={}, headers={**h, **I()}), 422, "validation_failed")
    # precedence
    exp(c.post("/dossiers", content=b"{", headers=J), 401, "unauthenticated"); exp(c.post("/dossiers", json={"domain": "a.test"}, headers=h), 400, "missing_idempotency_key")
    exp(c.post("/dossiers", json={"domain": "a.test"}, headers={**h, "Idempotency-Key": ""}), 400, "missing_idempotency_key")
    exp(c.post("/dossiers", json={"domain": "a.test"}, headers={**h, "Idempotency-Key": "k" * 256}), 422, "validation_failed"); exp(c.post("/dossiers", json={"domain": "a.test"}, headers={**h, "Idempotency-Key": "k" * 255}), 202)
    exp(c.post("/dossiers/zzz.test/refresh", headers={**h, **I()}), 404, "not_found"); exp(c.post("/dossiers/zzz/refresh", headers={**h, **I()}), 422, "validation_failed"); exp(c.post("/dossiers/zzz.test/refresh", headers=h), 400, "missing_idempotency_key"); exp(c.post("/dossiers/zzz.test/refresh"), 401, "unauthenticated")
    exp(c.get("/dossiers/zzz.test", headers=h), 404, "not_found"); exp(c.get("/dossiers/zzz", headers=h), 422); exp(c.get("/dossiers/a.test"), 401); exp(c.get("/dossiers"), 401)
    for p in ("%20A.TEST.%20", "www.a.test", "A.test"): exp(c.get("/dossiers/" + p, headers=h), 200)
    for p in ("a.test%2Fb", "%00", "%ff.test", "..%2f", "a%20b.test", "https:%2F%2Fa.test"): r = c.get("/dossiers/" + p, headers=h); ck(r.status_code in (404, 422) and code(r), "path " + p, r.status_code, r.text)
    for a in ("Bearer", "Bearer  x", "bearer x", "Basic abc", "Bearer \xe9".encode("latin1"), "Bearer a b", "x"): exp(c.get("/dossiers", headers={"Authorization": a}), 401, "unauthenticated", f"auth {a!r}")
    for q, st in [("limit=0", 422), ("limit=201", 422), ("limit=1", 200), ("limit=200", 200), ("limit=+4", 422), ("limit=%2B4", 422), ("limit=4.0", 422), ("limit=1e1", 422), ("limit=", 422), ("limit=abc", 422), ("limit=-1", 422), ("limit=%D9%A3", 422), ("limit=%EF%BC%91", 422), ("limit=1_0", 422), ("limit=%201", 422), ("offset=-1", 422), ("offset=" + "9" * 30, 200), ("offset=" + "9" * 5000, None), ("offset=x", 422), ("offset=%C2%B2", 422), ("offset=0", 200), ("q=", 200), ("q=%ff", 200), ("q=%00", 200), ("zz=1&limit=5", 200)]:
        r = c.get("/dossiers?" + q, headers=h); ck(r.status_code == st if st else r.status_code < 500, f"query {q[:40]}", r.status_code, r.text)
    for m, p in [("PUT", "/dossiers"), ("DELETE", "/dossiers/a.test"), ("GET", "/nope"), ("GET", "/auth/login"), ("POST", "/health"), ("GET", "/_test/reset"), ("PATCH", "/")]:
        r = c.request(m, p, headers=h); ck(400 <= r.status_code < 500 and code(r), f"{m} {p}", r.status_code, r.text[:100], r.headers.get("content-type"))
    r = c.get("/dossiers", headers=h); ck(r.headers["content-type"].replace(" ", "").lower() == "application/json;charset=utf-8", "content type", r.headers["content-type"])
    # signup
    S = lambda **k: c.post("/auth/signup", content=json.dumps(k).encode(), headers=J); ok = dict(email="n@e.co", password="12345678", display_name="N")
    r = S(**ok); exp(r, 201); ck(set(r.json()) >= {"user_id", "display_name", "token"}, "signup body", r.text); exp(S(**ok), 409, "email_taken"); exp(S(**{**ok, "email": "ada@example.com"}), 409)
    for k, v, st in [("password", "1234567", 422), ("password", 12345678, 400), ("password", None, 400), ("email", "x", 422), ("email", "@x", 422), ("email", "x@", 422), ("email", 5, 400), ("display_name", "", 422), ("display_name", "x" * 101, 422), ("display_name", [], 400)]: exp(S(**{**ok, "email": "q@q.co", k: v}), st, label=f"signup {k}={v!r}")
    for k in ok: exp(S(**{a: b for a, b in {**ok, 'email': 'w@w.co'}.items() if a != k}), 422, label=f"signup missing {k}")
    exp(S(email="u1@u.co", password="é" * 8, display_name="x" * 100), 201); exp(S(email="u2@u.co", password="\ud800" * 8, display_name="\ud800"), 201, label="surrogate signup"); r = c.post("/auth/login", content=json.dumps({"email": "u2@u.co", "password": "\ud800" * 8}).encode(), headers=J); exp(r, 200, label="surrogate login")
    exp(S(email="u3@u.co", password="a" * 200000, display_name="x"), 201, label="long pw"); exp(S(email="u4@u.co", password="a\x00b12345", display_name="x"), 201, label="nul pw"); exp(c.post("/auth/login", json={"email": "u4@u.co", "password": "a\x00c12345"}), 401, label="nul pw trunc")
    exp(c.post("/auth/login", json={"email": "ada@example.com", "password": "wrong"}), 401); exp(c.post("/auth/login", json={"email": "zz", "password": "x"}), 401); exp(c.post("/auth/login", json={"email": "zz"}), 422); exp(c.post("/auth/login", json={"email": 1, "password": "x"}), 400)
    ck(c.post("/auth/login", json={"email": "ada@example.com", "password": PW}).json()["user_id"] == "u_ada", "seed user_id")
    # clock
    C = lambda b: c.post("/_test/clock", content=json.dumps(b).encode(), headers=J)
    for b, st in [({}, 422), ({"now": 1}, 400), ({"now": None}, 400), ({"now": "x"}, 422), ({"now": "2026-03-02T00:00:00"}, 422), ({"now": "2026-03-01T08:59:59+00:00"}, 422), ({"now": "2026-02-30T00:00:00Z"}, 422), ({"now": "2026-03-01T10:00:00+01:00"}, 204), ({"now": "2026-03-01T09:00:00.5Z"}, 204), ({"now": "2026-03-01T09:00:00.4Z"}, 422), ({"now": "20260302T000000Z"}, 422), ({"now": "2026-03-02"}, 422), ({"now": "2026-03-02T00:00:00+00"}, 422), ({"now": "2026-03-02T00:00:00+0000"}, 422), ({"now": "2026-W10-1T00:00:00Z"}, 422), ({"now": "2026-03-02t00:00:00z"}, None), ({"now": "9999-12-31T23:59:59-23:59"}, None)]:
        r = C(b); ck(r.status_code == st if st else r.status_code in (204, 422), f"clock {b}", r.status_code, r.text)
    reset()
    for fx, st in [({"users": []}, 422), ({"now": NOW, "users": FX["users"] + [dict(FX["users"][0], id="z")]}, 422), ({"now": 1, "users": []}, 400), ({"now": "x", "users": []}, 422), ({"now": NOW, "users": {}}, 400), ({"now": NOW, "users": [1]}, None), ({"now": NOW, "users": [{"id": "a"}]}, None), ({"now": NOW, "users": [dict(FX["users"][0]), dict(FX["users"][1], id="u_ada")]}, None), ({"now": NOW}, None)]:
        h = login(); r = c.post("/_test/reset", json=fx); ck(r.status_code == st if st else r.status_code in (204, 400, 422), f"reset {str(fx)[:60]}", r.status_code, r.text)
        if r.status_code != 204: exp(c.get("/dossiers", headers=h), 200, label=f"state kept after bad reset {str(fx)[:40]}")
        else: reset()

def g_idem():
    dom = "acme-robotics.test"; fset(pages=pages(dom)); reset(); a = login(); b = login("bob@example.com"); k = "key1"
    r1 = post(a, dom, k); exp(r1, 202); r2 = post(a, dom, k); exp(r2, 200); ck(r1.json() == r2.json(), "replay body", r1.text, r2.text)
    exp(c.post("/dossiers", json={"domain": dom, "x": 1}, headers={**a, "Idempotency-Key": k}), 200); exp(post(a, "Acme-Robotics.test", k), 409, "idempotency_key_reuse")
    for bad in ({"domain": 5}, {}, {"domain": None}, {"domain": "bad"}): exp(c.post("/dossiers", json=bad, headers={**a, "Idempotency-Key": k}), 409, "idempotency_key_reuse", f"claimed key then {bad}")
    exp(c.post("/dossiers", content=b"{", headers={**a, "Idempotency-Key": k, "Content-Type": "application/json"}), 400); exp(c.post("/dossiers", json=[], headers={**a, "Idempotency-Key": k}), 400)
    rb = post(b, dom, k); exp(rb, 200); wait(a, dom); r3 = post(a, dom, k); ck(r3.status_code == 200 and r3.json() == r1.json(), "replay after ready", r3.text)
    n = len(log()); exp(c.post(f"/dossiers/{dom}/refresh", headers={**a, "Idempotency-Key": k}), 202, label="same key other path"); wait(a, dom); ck(len(log()) > n, "refresh calls"); m = len(log())
    r = c.post(f"/dossiers/{dom}/refresh", headers={**a, "Idempotency-Key": k}, content=b"\xff garbage"); exp(r, 200, label="refresh replay"); ck(r.json()["state"] == "building", "refresh replay body", r.text); time.sleep(.5); ck(len(log()) == m, "replay made calls")
    exp(c.post("/dossiers/ACME-robotics.test/refresh", headers={**a, "Idempotency-Key": k}), 202, label="path case is different request"); wait(a, dom)
    exp(c.post("/dossiers/acme%2Drobotics.test/refresh", headers={**a, "Idempotency-Key": k}), None or 202 if False else c.post("/dossiers/acme%2Drobotics.test/refresh", headers={**a, "Idempotency-Key": k}).status_code); wait(a, dom)
    exp(post(a, "bad", "f1"), 422); exp(post(a, "other.test", "f1"), 202, label="key reusable after 4xx"); exp(c.post("/dossiers/nodos.test/refresh", headers={**a, "Idempotency-Key": "f2"}), 404); post(a, "nodos.test", "f3"); exp(c.post("/dossiers/nodos.test/refresh", headers={**a, "Idempotency-Key": "f2"}), 202, label="refresh key reusable after 404")
    wait(a, "other.test"); wait(a, "nodos.test")
    async def burst():
        async with httpx.AsyncClient(base_url=BASE, timeout=15, limits=httpx.Limits(max_connections=60)) as ac:
            async def many(fs):
                t = time.time(); rs = await asyncio.gather(*[f() for f in fs]); dt = time.time() - t; ck(dt < 5, "burst <5s", dt); ck(all(r.status_code < 500 for r in rs), "burst 5xx", [r.status_code for r in rs]); return rs
            rs = await many([lambda: ac.post("/dossiers", json={"domain": "burst1.test"}, headers={**a, "Idempotency-Key": "bk"})] * 50)
            ck(sorted(r.status_code for r in rs) == [200] * 49 + [202] and len({r.text for r in rs}) == 1, "50 same key", [r.status_code for r in rs], {r.text for r in rs})
            rs = await many([(lambda i=i: ac.post("/dossiers", json={"domain": ["burst2.test", "Burst2.test."][i % 2]}, headers={**[a, b][i % 2], "Idempotency-Key": f"d{i}"})) for i in range(50)])
            ck([r.status_code for r in rs].count(202) == 1 and len({r.json()["dossier_id"] for r in rs}) == 1, "50 diff keys", [r.status_code for r in rs])
            while (await ac.get("/dossiers/burst2.test", headers=a)).json()["state"] == "building": await asyncio.sleep(.1)
            n = len([l for l in log() if l.get("query") == "burst2.test"]); ck(n == 1, "one build burst2", n)
            rs = await many([(lambda i=i: ac.post("/dossiers/burst2.test/refresh", headers={**a, "Idempotency-Key": f"r{i}"})) for i in range(50)]); ck(all(r.status_code == 202 for r in rs), "50 refresh", [r.status_code for r in rs])
            while (await ac.get("/dossiers/burst2.test", headers=a)).json()["state"] == "building": await asyncio.sleep(.1)
            n = len([l for l in log() if l.get("query") == "burst2.test"]); ck(n == 2, "one refresh build", n)
            rs = await many([(lambda i=i: ac.post("/dossiers", json={"domain": f"k{i%2}.test"}, headers={**a, "Idempotency-Key": "samekey"})) for i in range(50)])
            ck({r.status_code for r in rs} <= {200, 202, 409} and [r.status_code for r in rs].count(202) == 1, "same key two bodies", [r.status_code for r in rs])
            rs = await many([(lambda i=i: ac.post("/auth/signup", json={"email": "race@x.co", "password": PW, "display_name": "R"})) for i in range(20)]); ck([r.status_code for r in rs].count(201) == 1, "signup race", [r.status_code for r in rs])
            rs = await many([(lambda i=i: ac.post("/auth/login", json={"email": "ada@example.com", "password": PW})) for i in range(50)]); ck(all(r.status_code == 200 for r in rs), "50 logins", [r.status_code for r in rs])
    asyncio.run(burst())

def g_state():
    dom = "acme-robotics.test"; fset(pages=pages(dom)); reset(); h = login(); r0 = post(h, dom, "e1"); d1 = wait(h, dom)
    tok = c.post("/auth/signup", json={"email": "s@s.co", "password": PW, "display_name": "Ş😀"}).json()["token"]
    e1 = c.get("/_test/export"); exp(e1, 200); e1 = e1.json(); ck(e1.get("track") == "dossier" and e1.get("format_version") == 1 and isinstance(e1.get("state"), dict), "export shape"); ck(PW not in json.dumps(e1), "plaintext password in export")
    n = len(log()); reset(); exp(c.get("/dossiers", headers={"Authorization": "Bearer " + tok}), 401, label="token gone after reset"); exp(c.get("/dossiers", headers=h), 401, label="old token after reset")
    for _ in range(2): exp(c.post("/_test/import", json=e1), 204)
    ck(c.get(f"/dossiers/{dom}", headers=h).json() == d1, "import equal", c.get(f"/dossiers/{dom}", headers=h).text); e2 = c.get("/_test/export").json(); ck(e2 == e1, "export idempotent", [k for k in e1["state"] if e1["state"][k] != e2["state"].get(k)])
    r = post(h, dom, "e1"); ck(r.status_code == 200 and r.json() == r0.json(), "idem after import", r.text); exp(c.get("/dossiers", headers={"Authorization": "Bearer " + tok}), 200); exp(c.post("/auth/login", json={"email": "s@s.co", "password": PW}), 200); ck(len(log()) == n, "import made calls")
    e1 = c.get("/_test/export").json()
    for bad in ({}, {**e1, "track": "x"}, {**e1, "format_version": 2}, {**e1, "format_version": "1"}, {**e1, "format_version": True}, {**e1, "format_version": 1.0}, {**e1, "state": {}}, {**e1, "state": None}, {**e1, "state": []}, {"track": "dossier", "format_version": 1}):
        r = c.post("/_test/import", json=bad); ck(r.status_code == 422 or (bad.get("format_version") == 1.0 and r.status_code == 204) or (r.status_code == 400 and not isinstance(bad.get("state", {}), dict)), f"bad import {str(bad)[:60]}", r.status_code, r.text)
        ck(c.get("/_test/export").json() == e1, f"bad import changed state {str(bad)[:60]}")
    for s in e1["state"]:
        for v in (None, 5, "x", [], {}, [1], {"a": 1}):
            if v == e1["state"][s]: continue
            r = c.post("/_test/import", json={**e1, "state": {**e1["state"], s: v}}); ck(r.status_code in (422, 204), f"mutated import {s}={v}", r.status_code, r.text)
            if r.status_code == 204:
                for p in ("/dossiers", f"/dossiers/{dom}", "/_test/export"): ck(c.get(p, headers=h).status_code < 500, f"5xx after mutated import {s}={v} {p}")
                rr = post(h, "m.test"); ck(rr.status_code < 500, f"5xx post after mutated {s}={v}", rr.text); 
            c.post("/_test/import", json=e1)
    # import does not change clock
    c.post("/_test/clock", json={"now": "2026-04-01T00:00:00Z"}); exp(c.post("/_test/import", json=e1), 204); exp(c.post("/_test/clock", json={"now": "2026-03-15T00:00:00Z"}), 422, label="import changed clock")
    # export during build: never built
    fset(pages=pages("slow.test") + pages(dom), faults=[{"op": "*", "mode": "hang", "seconds": 2}]); reset(); h = login(); post(h, "slow.test", "s1"); time.sleep(.5); e = c.get("/_test/export").json(); before = len(log())
    exp(c.post("/_test/import", json=e), 204); x = c.get("/dossiers/slow.test", headers=h).json(); ck(x["state"] == "failed" and x["researched_at"] is None and all(v["status"] == "unknown" for v in x["fields"].values()), "import mid first build", x); time.sleep(8); y = c.get("/dossiers/slow.test", headers=h).json(); ck(y == x, "stale build wrote after import", y)
    late = [l for l in log()[before:] if l["units"] > 0]; print("  calls started after import:", len(late), [l["op"] for l in late])
    r = post(h, "slow.test", "s1"); exp(r, 200); ck(r.json()["state"] == "building", "idem original body after import", r.text)
    # refresh a failed imported one
    exp(c.post("/dossiers/slow.test/refresh", headers={**h, "Idempotency-Key": "zz"}), 202); z = wait(h, "slow.test", 60); ck(z["state"] == "ready", "refresh after import", z["state"])
    # reset mid build then same domain
    fset(pages=pages(dom), faults=[{"op": "extract", "mode": "hang", "seconds": 2, "times": 3}]); reset(); h = login(); post(h, dom); time.sleep(.7); fset(pages=[]); reset(); h = login(); exp(c.get(f"/dossiers/{dom}", headers=h), 404); post(h, dom); d = wait(h, dom); time.sleep(3); d2 = c.get(f"/dossiers/{dom}", headers=h).json(); ck(d == d2 and all(v["value"] is None for v in d2["fields"].values()), "stale build leaked into reset state", d2)
    # refresh: fields stay while building; failed refresh leaves fields, spend counts
    fset(pages=pages(dom)); reset(); h = login(); post(h, dom); d = wait(h, dom); s0 = d["spent_units"]; c.post("/_test/clock", json={"now": "2026-03-02T00:00:00+02:00"})
    fset(pages=[], faults=[{"op": "*", "mode": "hang", "seconds": 1}]); c.post(f"/dossiers/{dom}/refresh", headers={**h, "Idempotency-Key": "r1"}); x = c.get(f"/dossiers/{dom}", headers=h).json(); ck(x["state"] == "building" and x["fields"] == d["fields"] and x["researched_at"] == d["researched_at"], "fields during refresh", x)
    e = c.get("/_test/export").json(); d3 = wait(h, dom, 60); ck(d3["state"] == "ready" and all(v["value"] is None for v in d3["fields"].values()), "refresh replaced", d3["fields"]["ceo"]); ck(d3["spent_units"] > s0, "spend accumulates"); ck(d3["researched_at"] != d["researched_at"], "researched_at moves", d3["researched_at"])
    c.post("/_test/import", json=e); x = c.get(f"/dossiers/{dom}", headers=h).json(); ck(x["state"] == "ready" and x["fields"] == d["fields"] and x["spent_units"] == s0, "export mid refresh", x["state"], x["spent_units"], s0)
    fset(pages=[], faults=[{"op": "*", "mode": "status", "status": 500}]); c.post(f"/dossiers/{dom}/refresh", headers={**h, "Idempotency-Key": "r2"}); x = wait(h, dom, 30); ck(x["state"] == "failed" and x["fields"] == d["fields"] and x["spent_units"] == s0 and x["researched_at"] == d["researched_at"], "failed refresh", x["state"], x["spent_units"])
    # listing
    reset(); h = login(); fset(pages=[])
    for x in ("b.test", "a.test", "a-a.test", "a1.test", "ab.test"): post(h, x)
    for x in ("b.test", "a.test", "a-a.test", "a1.test", "ab.test"): wait(h, x)
    l = c.get("/dossiers", headers=h).json(); ck([i["domain"] for i in l["dossiers"]] == sorted(["b.test", "a.test", "a-a.test", "a1.test", "ab.test"]), "order", l); ck(set(l["dossiers"][0]) == {"dossier_id", "domain", "state", "legal_name", "researched_at", "spent_units"}, "item keys", l["dossiers"][0])
    l = c.get("/dossiers?limit=2&offset=3", headers=h).json(); ck(len(l["dossiers"]) == 2 and l["has_more"] is False, "page", l); l = c.get("/dossiers?limit=4", headers=h).json(); ck(l["has_more"] is True, "has_more", l); ck(len(c.get("/dossiers?q=A.TEST", headers=h).json()["dossiers"]) == 2, "q ci", c.get("/dossiers?q=A.TEST", headers=h).text)
for n, f in list(globals().items()):
    if n.startswith("g_") and (not GROUPS or n[2:] in GROUPS):
        print("==", n[2:]); k = len(fails)
        try: f()
        except Exception as e:
            import traceback; traceback.print_exc(); fails.append(n + " crashed")
        print("==", n[2:], "failures", len(fails) - k)
print("TOTAL FAIL", len(fails))
