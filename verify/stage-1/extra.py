#!/usr/bin/env python3
"""Second black-box set: timing, recall, faults. usage: extra.py BASE FAKE [substring] (imports helpers from blackbox.py source)"""
import sys, os, re
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blackbox.py")).read().split("res = []\nfor f in T:")
exec(src[0]); T.clear()
@t
def V61_slow_run_poll_and_citations():  # research ends late, cites unread pages, each answer ~1 s
    reset(); h = login(); cits = {f: {"value": v, "citations": [{"url": f"https://c{i}.test/", "excerpts": [FULL.split("\n\n")[1].strip().split("\n")[i]]}]} for i, (f, v) in enumerate(EXP.items())}
    for rs in (5.0, 6.5, 7.5, 60):
        fk("/_fake/clear", {}); fk("/_fake/set", {"pages": [], "claims": cits, "latency": 0.98, "run_seconds": rs}); t0 = time.time()
        if rs == 5.0: post(h, A)
        else: raw("POST", f"/dossiers/{A}/refresh", None, K(h))
        d = wait(h, A, 40); el = time.time() - t0; print("   run", rs, "build", round(el, 2), d["state"], [f for f, x in d["fields"].items() if x["value"] is not None], flush=True); assert el < 10, (rs, el)
@t
def V61_latency_with_refusals():
    for fl in ([{"op": "extract", "mode": "status", "status": 500}], [{"op": "search", "mode": "status", "status": 503, "every": 2}], [{"op": "*", "mode": "status", "status": 500}], [{"op": "start", "mode": "status", "status": 500}]):
        reset(); h = login(); u = f"https://{A}/about"; fk("/_fake/set", {"pages": [page(u, FULL)], "latency": .98, "run_seconds": 60, "faults": fl}); t0 = time.time(); post(h, A); d = wait(h, A, 40); el = time.time() - t0; l = log(); print("   ", fl[0]["op"], round(el, 2), d["state"], d["spent_units"], units(l), [f for f, x in d["fields"].items() if x["value"] is None], flush=True); assert el < 10 and d["spent_units"] == units(l) <= 80
@t
def V60_recall_needle_behind_many():  # 12 pages share results; the supporting ones rank late
    reset(); h = login(); ls = FULL.split("\n\n")[1].strip().split("\n"); ps = [page(f"https://f{i}.test/", "Acme Robotics is a company with many stories.") for i in range(6)] + [page(f"https://v{i}.test/", x) for i, x in enumerate(ls)]
    fk("/_fake/set", {"pages": ps}); post(h, A); d = wait(h, A); print("   known", [f for f, x in d["fields"].items() if x["value"] is not None], d["spent_units"])
    l = log(); assert d["spent_units"] == units(l) <= 80; got = {f for f, x in d["fields"].items() if x["value"] is not None}; assert {"legal_name", "hq_city", "ceo", "founded_year"} <= got
@t
def V3_cap_under_drops():
    for fl in ([{"op": "extract", "mode": "drop"}], [{"op": "search", "mode": "drop"}], [{"op": "start", "mode": "drop"}], [{"op": "*", "mode": "drop", "every": 3}], [{"op": "extract", "mode": "badjson"}], [{"op": "poll", "mode": "status", "status": 500, "every": 2}], [{"op": "poll", "mode": "drop"}], [{"op": "result", "mode": "status", "status": 500}]):
        d, v, l = faults(str(fl), fl, None, pages=[page(f"https://m{i}.test/", FULL) for i in range(30)] + [page(f"https://{A}/about", FULL)]) if False else faults(str(fl), fl, None); print("   ", fl[0], d["state"], d["spent_units"], units(l), [f for f in v if v[f] is None], flush=True)
@t
def V32_exact_search_many_errors():
    for n in (3, 4, 5, 6):
        reset(); h = login(); u = f"https://{A}/about"; fk("/_fake/set", {"pages": [page(u, FULL)], "run_seconds": 3, "faults": [{"op": "search", "mode": "status", "status": 503, "match": A, "times": n}]}); post(h, A); d = wait(h, A, 30); ok = sum(e.get("query") == A and not e.get("status") for e in log()); print("   errors", n, "answered exact", ok, flush=True)
        assert ok == 1, (n, ok)
@t
def V4_empty_web():
    reset(); h = login(); post(h, A); d = wait(h, A); assert d["state"] == "ready" and all(x["value"] is None for x in d["fields"].values()), d["state"]
@t
def V34_whitespace_and_unicode():
    reset(); h = login(); u = "https://w.test/"; x = "Title: a\n\nAcme   Robotics\tis headquartered in Zürich.\r\nMüller Anna has led Acme Robotics as CEO.\n" + "x" * 600 + " Acme Robotics was founded in 2014.\n"
    fk("/_fake/set", {"pages": [page(u, x)]}); post(h, A); d = wait(h, A); v = shape(d, {u: x}); assert v["hq_city"] == "Zürich" and v["ceo"] == "Müller Anna" and v["founded_year"] is None, v
@t
def V16b_import_during_build():
    reset(); h = login(); e = raw("GET", "/_test/export")[1]; fk("/_fake/set", {"pages": [page(f"https://{A}/about", FULL)], "latency": 1.0}); post(h, A); time.sleep(.5); assert raw("POST", "/_test/import", e)[0] == 204; time.sleep(1.5); n = len(log()); r = raw("GET", "/dossiers", headers=h); assert r[1]["dossiers"] == []; post(h, A); d = wait(h, A); assert d["state"] == "ready" and d["spent_units"] <= 80
@t
def V80_spent_monotonic_under_429_latency():
    reset(); h = login(); fk("/_fake/set", {"pages": [page(f"https://{A}/about", FULL)], "latency": .4, "faults": [{"op": "*", "mode": "status", "status": 429, "every": 2}]}); post(h, A); p = 0
    while True:
        d = raw("GET", "/dossiers/" + A, headers=h)[1]; assert d["spent_units"] >= p, (p, d["spent_units"]); p = d["spent_units"]
        if d["state"] != "building": break
        time.sleep(.02)
    assert p == units(log())
@t
def V11_50_builds():
    reset(); h = login(); fk("/_fake/set", {"pages": [page(f"https://{A}/about", FULL)], "latency": .9, "run_seconds": 2}); t0 = time.time()
    with ThreadPoolExecutor(50) as ex: rs = list(ex.map(lambda i: (time.time(), post(h, f"c{i}.test"))[1], range(50)))
    assert all(r[0] == 202 for r in rs); mx = 0
    while any(x["state"] == "building" for x in raw("GET", "/dossiers?limit=200", headers=h)[1]["dossiers"]):
        a = time.time(); raw("GET", "/health"); mx = max(mx, time.time() - a); time.sleep(.1); assert time.time() - t0 < 60
    print("   50 builds", round(time.time() - t0, 1), "s; slowest health", round(mx, 2)); assert time.time() - t0 < 10.5
exec("res = []\nfor f in T:" + src[1])
