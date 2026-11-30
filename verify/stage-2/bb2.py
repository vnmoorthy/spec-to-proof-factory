#!/usr/bin/env python3
"""Stage 2 black-box: candidates against the JS oracle, upgrade import, negotiation, 429. usage: bb2.py BASE FAKE [substring]"""
import sys, os, json, random, subprocess
D = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(D, "../stage-1/blackbox.py")).read().split("res = []\nfor f in T:")
exec(src[0]); T.clear()
def oracle(q): return json.loads(subprocess.run(["node", D + "/select_oracle.js"], input=json.dumps(q), capture_output=True, text=True, check=True).stdout)
F = ["legal_name", "hq_city", "ceo", "founded_year", "headcount_range", "funding_total"]
def check(d, pages):
    o = oracle({"op": "fields", "domain": A, "pages": pages}); bad = []
    for f in F:
        x = d["fields"][f]; w = o[f]
        if x["status"] != w["status"] or x["value"] != w["value"]: bad.append((f, x["status"], x["value"], w["status"], w["value"])); continue
        g = [(c["value"], c["url"], c["kind"]) for c in x["candidates"]]; e = [(c["value"], c["url"], c["kind"]) for c in w["candidates"]]
        if g != e: bad.append((f, "order/candidates", g, e)); continue
        assert [c["selected"] for c in x["candidates"]] == [i == 0 for i in range(len(g))], f
        for c, k in zip(x["candidates"], w["candidates"]):
            assert set(c) == {"value", "url", "excerpt", "provider", "kind", "published_at", "retrieved_at", "selected"}, c.keys()
            t = next(p["text"] for p in pages if p["url"] == c["url"]); assert c["excerpt"] in " ".join(t.split())
            assert (c["published_at"] is None) == (k["published_at"] is None), c
        assert [{k: c[k] for k in ("url", "excerpt", "provider")} for c in x["candidates"] if c["value"] == x["value"]] == x["citations"], (f, x["citations"])
    return bad
def mk(R, i):
    y = R.choice([2013, 2014, 2014, 2015]); c = R.choice(["Lisbon", "Porto", "Lisbon"]); who = R.choice(["Dana Ruiz", "Sam Ortiz"]); n = R.choice([120, 130, 600]); fu = R.choice(["$12M", "12 million dollars", "$40M"]); ln = R.choice(["Acme Robotics, Inc.", "Acme Robotics Inc."])
    lines = [f"Acme Robotics was founded in {y}.", f"Acme Robotics is based in {c}.", f"{who} is CEO of Acme Robotics.", f"Acme Robotics employs {n} people.", f"Acme Robotics raised {fu}.", f"The legal name is {ln} today."]
    R.shuffle(lines); h = ""; k = R.choice([None, "own", "filing", "news", "aggregator", "Own", "blog", " news "]); pb = R.choice([None, "2026-01-10T00:00:00+00:00", "2026-02-20T00:00:00Z", "2026-01-10T01:00:00+01:00", "yesterday", "2026-02-30T00:00:00Z", "2026-03-01T00:00:00"])
    if k is not None: h += f"Kind: {k}\n"
    if pb is not None: h += f"Published: {pb}\n"
    u = R.choice([f"https://p{i}.test/x", f"https://www.acme-robotics.test/{i}", f"https://acme-robotics.test/{i}"])
    return {"url": u, "title": "t", "text": (h + "\n" if h else "") + "\n".join(lines[:R.randint(1, 6)]) + "\n", "company": A}
@t
def S2_candidates_vs_oracle():
    n = 0
    for seed in range(8):
        R = random.Random(seed); pages = [mk(R, i) for i in range(R.randint(1, 9))]; reset(); h = login(); fk("/_fake/set", {"pages": pages}); post(h, A); d = wait(h, A, 30); bad = check(d, pages); assert not bad, (seed, bad[:3]); l = log(); assert d["spent_units"] == units(l) <= 80, (d["spent_units"], units(l)); n += 1
        assert all(x["retrieved_at"].startswith("2026-03-01T09:00:00") for f in F for x in d["fields"][f]["candidates"])
@t
def S2_renders_only():
    reset(); h = login(); fk("/_fake/set", {"pages": [page(f"https://{A}/about", FULL)]}); post(h, A); wait(h, A); ex = [e for e in log() if e["op"] == "extract"]; assert ex and all(e.get("render") for e in ex), ex[:2]; assert not any(e.get("depth") == "deep" for e in log())
@t
def S2_429_three_in_a_row():
    for op in ("search", "extract", "start", "poll", "result", "*"):
        reset(); h = login(); u = f"https://{A}/about"; fk("/_fake/set", {"pages": [page(u, FULL)], "faults": [{"op": op, "mode": "status", "status": 429, "times": 3}]}); post(h, A); d = wait(h, A, 60); l = log(); print("   429", op, d["state"], d["spent_units"], units(l), [f for f in F if d["fields"][f]["value"] is None], flush=True); assert d["spent_units"] == units(l) <= 80 and d["state"] == "ready" and not [f for f in F if d["fields"][f]["value"] is None], op
        # same call not resent within 1 s of its 429
        bad = []
        for a in range(len(l)):
            if l[a].get("status") == 429:
                for b in l[a + 1:]:
                    if b["op"] == l[a]["op"] and b.get("query") == l[a].get("query") and b.get("url") == l[a].get("url") and b.get("run") == l[a].get("run"):
                        if b["t"] - l[a]["t"] < 1.0: bad.append((op, b["op"], round(b["t"] - l[a]["t"], 2)))
                        break
        assert not bad, bad[:3]
@t
def S2_negotiation():
    reset(); h = login(); H = {"Accept": "text/html,application/xhtml+xml"}
    for p in ["/", "/dossiers/" + A, f"/dossiers/{A}/evidence", "/contested", "/signup", "/login"]:
        r = urllib.request.Request(BASE + p, headers=H); x = urllib.request.urlopen(r, timeout=5); assert x.status == 200 and "text/html" in x.headers["Content-Type"], p
    st, j = raw("GET", "/dossiers/none.test", headers=h); assert st == 404
    st, j = raw("GET", "/dossiers/" + A); assert st == 401
@t
def S2_failed_refresh_keeps_candidates():
    reset(); h = login(); fk("/_fake/set", {"pages": [page(f"https://{A}/about", FULL)]}); post(h, A); d = wait(h, A); fk("/_fake/set", {"faults": [{"op": "*", "mode": "status", "status": 500}]}); raw("POST", f"/dossiers/{A}/refresh", None, K(h)); d2 = wait(h, A, 40); assert d2["state"] == "failed" and d2["fields"] == d["fields"], d2["state"]
@t
def S2_upgrade():
    u = json.load(open(os.environ.get("UPGRADE", "/tmp/vf/upgrade.json"))); reset(); h = u["headers"]
    for k in ("export", "running"):
        assert raw("POST", "/_test/import", u[k])[0] == 204, k; st, d = raw("GET", "/dossiers/" + A, headers=h); assert st == 200, (st, d)
        assert d["state"] == "ready" and d["spent_units"] == u["dossier"]["spent_units"] and d["researched_at"] == u["dossier"]["researched_at"]
        P = {"https://acme-robotics.test/about": None, "https://news.test/acme": None, "https://plain.test/x": None}
        for f in F: assert d["fields"][f]["candidates"], (k, f, "no candidate")
        ceo = d["fields"]["ceo"]; assert ceo["status"] == "contested" and ceo["value"] == "Dana Ruiz" and [c["value"] for c in ceo["candidates"]] == ["Dana Ruiz", "Sam Ortiz"], ceo
        fy = d["fields"]["founded_year"]; assert {c["value"] for c in fy["candidates"]} >= {2014, 2015} and fy["value"] == 2014, [(c["value"], c["url"], c["kind"]) for c in fy["candidates"]]; print("   ", k, "founded", [(c["value"], c["url"], c["kind"]) for c in fy["candidates"]])
        assert {c["value"] for c in d["fields"]["hq_city"]["candidates"]} == {"Lisbon", "Porto"}; assert all(c["retrieved_at"] == d["researched_at"] for f in F for c in d["fields"][f]["candidates"])
        assert post(h, A, "upg") == (200, u["post"])
        assert raw("GET", "/_test/export")[0] == 200 and raw("POST", "/_test/import", raw("GET", "/_test/export")[1])[0] == 204 and raw("GET", "/dossiers/" + A, headers=h)[1] == d
exec("res = []\nfor f in T:" + src[1])
