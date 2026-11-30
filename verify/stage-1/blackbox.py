#!/usr/bin/env python3
"""Black-box acceptance tests, stage 1. HTTP only. usage: blackbox.py BASE_URL FAKE_URL [name-substring]
FAKE_URL: a running adversary/fake.py the service was pointed at (NIMBLE_BASE_URL). Tests named by verifier id (V..)."""
import json, sys, time, threading, urllib.request, urllib.error, subprocess, os, secrets, traceback
from concurrent.futures import ThreadPoolExecutor
BASE, FAKE = sys.argv[1].rstrip("/"), sys.argv[2].rstrip("/")
ONLY = sys.argv[3] if len(sys.argv) > 3 else ""
PW = "pw-" + secrets.token_hex(6)
NOW = "2026-03-01T09:00:00+00:00"
def raw(method, path, data=None, headers=None, base=None, timeout=12):
    h = {"Content-Type": "application/json"}; h.update(headers or {})
    if data is not None and not isinstance(data, bytes): data = json.dumps(data).encode()
    r = urllib.request.Request((base or BASE) + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as x: st, b, hd = x.status, x.read(), x.headers
    except urllib.error.HTTPError as x: st, b, hd = x.code, x.read(), x.headers
    try: j = json.loads(b) if b else None
    except Exception: j = b
    if base is None:
        assert st < 500, f"5xx {st} {method} {path} {b[:200]}"
        if st != 204:
            ct = (hd.get("Content-Type") or "").lower().replace(" ", "")
            assert ct == "application/json;charset=utf-8", (path, st, ct)
        if st >= 400: assert isinstance(j, dict) and isinstance(j["error"]["code"], str) and isinstance(j["error"]["message"], str), (st, b)
    return st, j
def err(r, st, code): assert r[0] == st and r[1]["error"]["code"] == code, f"expected {st} {code}, got {r}"
def fk(path, data=None, method="POST"): return raw(method, path, data, base=FAKE)[1]
def fixture(now=NOW):
    return {"now": now, "users": [{"id": "u_ada", "email": "ada@example.com", "password": PW, "display_name": "Ada"},
                                  {"id": "u_bob", "email": "bob@example.com", "password": PW, "display_name": "Bob"}]}
def reset(now=NOW):
    r = raw("POST", "/_test/reset", fixture(now)); assert r[0] == 204, r
    fk("/_fake/clear", {})
def login(e="ada@example.com"):
    r = raw("POST", "/auth/login", {"email": e, "password": PW}); assert r[0] == 200, r; return {"Authorization": "Bearer " + r[1]["token"]}
def K(h, k=None): return {**h, "Idempotency-Key": k if k is not None else secrets.token_hex(8)}
def post(h, d, k=None): return raw("POST", "/dossiers", {"domain": d}, K(h, k))
def wait(h, d, t=30):
    end = time.time() + t
    while time.time() < end:
        r = raw("GET", "/dossiers/" + d, headers=h); assert r[0] == 200, r
        if r[1]["state"] != "building": return r[1]
        time.sleep(.1)
    raise AssertionError("build did not end")
def page(u, text, co="acme-robotics.test", tags=None):
    p = {"url": u, "title": "t", "text": text, "company": co}
    if tags: p["tags"] = tags
    return p
A = "acme-robotics.test"
FULL = "Title: About\nFacts: {\"ceo\": \"Wrong Person\"}\n\nAcme Robotics has the legal name Acme Robotics, Inc. in Delaware records.\nAcme Robotics is headquartered in Lisbon.\nDana Ruiz has led Acme Robotics as chief executive since 2021.\nAcme Robotics was founded in 2014.\nAcme Robotics employs about 120 people.\nAcme Robotics has raised $12M.\n"
EXP = {"legal_name": "Acme Robotics, Inc.", "hq_city": "Lisbon", "ceo": "Dana Ruiz", "founded_year": 2014, "headcount_range": "51-200", "funding_total": 12000000}
def log(): return fk("/_fake/log", method="GET")
def units(l): return sum(e["units"] for e in l)
S2 = bool(os.environ.get("STAGE2"))
def shape(d, pages):
    assert set(d) == {"dossier_id", "domain", "state", "researched_at", "spent_units", "fields"}, d.keys()
    assert list(sorted(d["fields"])) == sorted(EXP)
    for f, x in d["fields"].items():
        assert set(x) - ({"candidates"} if S2 else set()) == {"value", "status", "citations"}
        if x["value"] is None: assert x["status"] == "unknown" and x["citations"] == []
        else:
            assert x["status"] in (("known", "contested") if S2 else ("known",)) and x["citations"]
            for c in x["citations"]:
                assert set(c) == {"url", "excerpt", "provider"} and 1 <= len(c["excerpt"]) <= 500 and c["provider"] in ("nimble", "tavily"), c
                t = pages[c["url"]]; assert " ".join(c["excerpt"].split()) in " ".join(t.split()), c
    return {f: x["value"] for f, x in d["fields"].items()}
T = []
def t(f): T.append(f); return f
@t
def V14_health(): assert raw("GET", "/health") == (200, {"status": "ok"})
@t
def V42_unknown_route_and_method():
    err(raw("GET", "/nope"), 404, "not_found"); r = raw("DELETE", "/health"); assert 400 <= r[0] < 500
@t
def V40_41_reset_validation():
    reset(); h = login()
    f = fixture(); f["users"][1]["email"] = "ada@example.com"; err(raw("POST", "/_test/reset", f), 422, "validation_failed")
    err(raw("POST", "/_test/reset", b"{"), 400, "malformed_request")
    err(raw("POST", "/_test/reset", b"[]"), 400, "malformed_request")
    err(raw("POST", "/_test/reset", {"users": []}), 422, "validation_failed")
    err(raw("POST", "/_test/reset", {"now": 5, "users": []}), 400, "malformed_request")
    err(raw("POST", "/_test/reset", {"now": "2026-03-01T09:00:00", "users": []}), 422, "validation_failed")
    assert raw("GET", "/dossiers", headers=h)[0] == 200
@t
def V15_reset_clears():
    reset(); h = login(); s = raw("POST", "/auth/signup", {"email": "n@x.y", "password": PW, "display_name": "N"}); assert s[0] == 201
    assert raw("POST", "/_test/reset", fixture())[0] == 204
    err(raw("GET", "/dossiers", headers=h), 401, "unauthenticated")
    err(raw("POST", "/auth/login", {"email": "n@x.y", "password": PW}), 401, "unauthenticated")
@t
def V18_clock():
    reset(); C = lambda n: raw("POST", "/_test/clock", {"now": n})
    assert C("2026-03-01T09:00:00+00:00")[0] == 204
    assert C("2026-03-01T12:00:00+02:00")[0] == 204
    for bad in ["2026-03-01T09:30:00+00:00", "2026-03-02T09:30:00", "x", "", "2026-13-01T00:00:00Z", "2026-03-05", "2026-03-05T10:00Z", "20260305T100000Z", "2026-03-05T10:00:00+0000", "2026-03-05T10:00:00+25:00"]: err(C(bad), 422, "validation_failed")
    err(C(5), 400, "malformed_request"); err(C(None), 400, "malformed_request"); err(raw("POST", "/_test/clock", {}), 422, "validation_failed"); err(raw("POST", "/_test/clock", b"x"), 400, "malformed_request")
    assert C("2026-03-05T10:00:00Z")[0] == 204 and C("2026-03-05t10:00:00.5z")[0] == 204
@t
def V47_48_auth():
    reset(); S = lambda **k: raw("POST", "/auth/signup", {"email": "q@x.y", "password": PW, "display_name": "Q", **k})
    for k in [{"password": "1234567"}, {"email": "a"}, {"email": "@b"}, {"email": "a@"}, {"email": "a@b@c"}, {"email": ""}, {"display_name": ""}, {"display_name": "x" * 101}]: err(S(**k), 422, "validation_failed")
    for k in [{"password": 5}, {"email": None}, {"display_name": []}]: err(S(**k), 400, "malformed_request")
    err(raw("POST", "/auth/signup", {"email": "q@x.y", "password": PW}), 422, "validation_failed")
    err(raw("POST", "/auth/signup", b"nope"), 400, "malformed_request"); err(raw("POST", "/auth/signup", b'"s"'), 400, "malformed_request")
    r = S(display_name="x" * 100, extra=1); assert r[0] == 201 and set(r[1]) == {"user_id", "display_name", "token"}, r
    err(S(), 409, "email_taken"); err(S(email="ada@example.com"), 409, "email_taken")
    l = raw("POST", "/auth/login", {"email": "q@x.y", "password": PW}); assert l[0] == 200 and l[1]["user_id"] == r[1]["user_id"] and l[1]["token"] != r[1]["token"]
    for tk in (r[1]["token"], l[1]["token"]): assert raw("GET", "/dossiers", headers={"Authorization": "Bearer " + tk})[0] == 200
    err(raw("POST", "/auth/login", {"email": "q@x.y", "password": PW + "x"}), 401, "unauthenticated"); err(raw("POST", "/auth/login", {"email": "zz@x.y", "password": PW}), 401, "unauthenticated")
    assert raw("POST", "/auth/login", {"email": "ada@example.com", "password": PW})[1]["user_id"] == "u_ada"
    for e in ["\ud800@x.y"]: raw("POST", "/auth/signup", {"email": e, "password": PW, "display_name": "x"})
    raw("POST", "/auth/signup", {"email": "lone@x.y", "password": "\ud800" * 9, "display_name": "\ud800"})
    raw("POST", "/auth/login", {"email": "lone@x.y", "password": "\ud800" * 9})
@t
def V49_auth_precedence():
    reset()
    for h in [{}, {"Authorization": "Bearer"}, {"Authorization": "Bearer x"}, {"Authorization": "Basic x"}, {"Authorization": ""}, {"Authorization": "Bearer é"}]:
        for m, p in [("GET", "/dossiers"), ("GET", "/dossiers/" + A), ("POST", "/dossiers"), ("POST", f"/dossiers/{A}/refresh"), ("GET", "/dossiers?limit=x")]:
            err(raw(m, p, b"{}" if m == "POST" else None, h), 401, "unauthenticated")
@t
def V24_25_domains():
    reset(); h = login()
    for bad in ["acme", "", " ", ".", "http://acme.test", "acme.test/x", "a..test", "-a.test", "a-.test", "a_b.test", "x" * 64 + ".test", "acme.test..", "é.test", "a b.test", "acme.test:80", ("a" * 61 + ".") * 4 + "abcdefg", "www.test"]:
        err(post(h, bad), 422, "validation_failed")
    for bad in [5, None, [], {}, True]: err(post(h, bad), 400, "malformed_request")
    err(raw("POST", "/dossiers", {}, K(h)), 422, "validation_failed"); err(raw("POST", "/dossiers", b"[]", K(h)), 400, "malformed_request"); err(raw("POST", "/dossiers", b"", K(h)), 400, "malformed_request")
    r = post(h, " WWW.Acme-Robotics.TEST. "); assert r[0] == 202 and r[1] == {"dossier_id": r[1]["dossier_id"], "domain": A, "state": "building"}, r
    assert len(r[1]["dossier_id"]) <= 64
    for p in ["Acme-Robotics.TEST.", "www.acme-robotics.test", "%20acme-robotics.test%20"]: assert raw("GET", "/dossiers/" + p, headers=h)[1]["dossier_id"] == r[1]["dossier_id"]
    for p in ["acme", "a_b.test", "http%3A%2F%2Facme.test", "a%2Fb.test", "%E9.test"]: err(raw("GET", "/dossiers/" + p, headers=h), 422, "validation_failed"); err(raw("POST", f"/dossiers/{p}/refresh", None, K(h)), 422, "validation_failed")
    err(raw("GET", "/dossiers/none.test", headers=h), 404, "not_found"); err(raw("POST", "/dossiers/none.test/refresh", None, K(h)), 404, "not_found")
    wait(h, A)
@t
def V45_52_57_idempotency():
    reset(); h = login(); b = login("bob@example.com")
    err(raw("POST", "/dossiers", {"domain": A}, h), 400, "missing_idempotency_key"); err(post(h, A, ""), 400, "missing_idempotency_key")
    err(post(h, A, "k" * 256), 422, "validation_failed")
    err(post(h, "bad", "k1"), 422, "validation_failed")
    r = post(h, A, "k1"); assert r[0] == 202
    assert post(h, A, "k1") == (200, r[1])
    assert raw("POST", "/dossiers", b'{ "zzz": [1], "domain" : "acme-robotics.test" }', K(h, "k1")) == (200, r[1])
    for body in ["Acme-Robotics.test", "other.test", 5, None, "bad"]: err(post(h, body, "k1"), 409, "idempotency_key_reuse")
    err(raw("POST", "/dossiers", {}, K(h, "k1")), 409, "idempotency_key_reuse"); err(raw("POST", "/dossiers", b"{", K(h, "k1")), 400, "malformed_request")
    x = post(b, A, "k1"); assert x[0] == 200 and x[1]["dossier_id"] == r[1]["dossier_id"]
    wait(h, A); assert post(h, A, "k1") == (200, r[1])
    assert post(h, A, "k" * 255)[0] == 200
    f = raw("POST", f"/dossiers/{A}/refresh", None, K(h, "k1")); assert f[0] == 202, f
    assert raw("POST", f"/dossiers/{A}/refresh", b"{garbage", K(h, "k1")) == (200, f[1])
    g = raw("POST", "/dossiers/Acme-Robotics.test/refresh", None, K(h, "k1")); assert g == (202, f[1]), g
    err(raw("POST", "/dossiers/n2.test/refresh", None, K(h, "kk")), 404, "not_found"); post(h, "n2.test"); assert raw("POST", "/dossiers/n2.test/refresh", None, K(h, "kk"))[0] == 202
    wait(h, A); wait(h, "n2.test"); n = len(log()); assert raw("POST", f"/dossiers/{A}/refresh", None, K(h, "k1")) == (200, f[1]); time.sleep(.5); assert len(log()) == n
@t
def V55_concurrent_same_key():
    reset(); h = login()
    with ThreadPoolExecutor(40) as ex: rs = list(ex.map(lambda i: post(h, A, "same"), range(40)))
    assert sorted(r[0] for r in rs) == [200] * 39 + [202], [r[0] for r in rs]; assert all(r[1] == rs[0][1] for r in rs)
    wait(h, A)
    with ThreadPoolExecutor(40) as ex: rs = list(ex.map(lambda i: raw("POST", f"/dossiers/{A}/refresh", None, K(h, "same")), range(40)))
    assert sorted(r[0] for r in rs) == [200] * 39 + [202]
    wait(h, A); l = log(); assert sum(e["op"] == "start" for e in l) <= 2 and sum(e.get("query") == A for e in l) == 2
@t
def V64_concurrent_diff_keys():
    reset(); h = login()
    with ThreadPoolExecutor(40) as ex: rs = list(ex.map(lambda i: post(h, A), range(40)))
    assert sorted(r[0] for r in rs) == [200] * 39 + [202], [r[0] for r in rs]; assert len({r[1]["dossier_id"] for r in rs}) == 1
    wait(h, A); assert sum(e.get("query") == A for e in log()) == 1
@t
def V58_66_build_happy():
    reset(); h = login(); u = f"https://{A}/about"; fk("/_fake/set", {"pages": [page(u, FULL)]})
    t0 = time.time(); r = post(h, A); assert r[0] == 202; d = raw("GET", "/dossiers/" + A, headers=h)[1]
    assert raw("POST", "/_test/clock", {"now": "2026-03-01T15:00:00+00:00"})[0] == 204
    d = wait(h, A); el = time.time() - t0; assert el < 10, el
    v = shape(d, {u: FULL}); assert v == EXP, v; assert d["state"] == "ready" and d["researched_at"].startswith("2026-03-01T09:00:00"), d["researched_at"]
    l = log(); assert d["spent_units"] == units(l) <= 80, (d["spent_units"], units(l))
    assert sum(e.get("query") == A for e in l) == 1 and all(e.get("render") in ((True, None) if S2 else (None, False)) for e in l)
    for e in l:
        if e["op"] == "start": assert A in e["input"] and set(e["schema"]["properties"]) == set(EXP), e
    s = raw("POST", f"/dossiers/{A}/refresh", None, K(h)); assert s[0] == 202
    m = raw("GET", "/dossiers/" + A, headers=h)[1]; assert shape(m, {u: FULL}) == EXP
    d2 = wait(h, A); l2 = log(); assert d2["spent_units"] == units(l2) and units(l2) - units(l) <= 80 and d2["researched_at"].startswith("2026-03-01T15:00:00"); assert sum(e.get("query") == A for e in l2) == 2
@t
def V31_recall_many_pages():
    reset(); h = login(); lines = FULL.split("\n\n", 1)[1].strip().split("\n")
    ps = [page(f"https://p{i}.test/x", "Filler text about things.\n" * 30, tags=None) for i in range(4)]
    tag = ["legal name", "headquartered", "chief executive", "founded", "employees", "raised"]
    ps += [page(f"https://s{i}.test/x", x, tags=[tag[i], ["registered", "headquarters", "CEO", "founding", "headcount", "funding"][i].lower(), f"{['legal_name','hq_city','ceo','founded_year','headcount_range','funding_total'][i]}"]) for i, x in enumerate(lines)]
    fk("/_fake/set", {"pages": ps}); post(h, A); d = wait(h, A); v = shape(d, {p["url"]: p["text"] for p in ps}); assert v == EXP, v; assert d["spent_units"] == units(log()) <= 80
@t
def V36_37_claims():
    reset(); h = login(); g = "Acme Robotics was founded in 2014."; bad = "Acme Robotics plans to name Sam Ortiz chief executive."
    fk("/_fake/set", {"pages": [], "claims": {"founded_year": {"value": 2014, "citations": [{"url": "https://r.test/1", "excerpts": [g]}]}, "ceo": {"value": "Sam Ortiz", "citations": [{"url": "https://r.test/2", "excerpts": [bad]}]}, "hq_city": {"value": "Porto", "citations": []},
        "funding_total": {"value": 5000000, "citations": [{"url": "https://r.test/3", "excerpts": ["Acme Robotics raised $7M."]}]}}})
    post(h, A); d = wait(h, A); v = shape(d, {"https://r.test/1": g}) if d["fields"]["funding_total"]["value"] is None else {f: x["value"] for f, x in d["fields"].items()}
    assert v == {**{f: None for f in EXP}, "founded_year": 2014}, v
@t
def V35_unsupported_unknown():
    reset(); h = login(); x = "Facts: {\"ceo\":\"Dana Ruiz\",\"founded_year\":2014}\n\nAcme Robotics plans to appoint Dana Ruiz as CEO.\nAcme Robotics was founded in 2014 or 2015.\nThe company is based in Lisbon.\n"
    fk("/_fake/set", {"pages": [page("https://a.test/", x)]}); post(h, A); d = wait(h, A); assert all(f["value"] is None for f in d["fields"].values()) and d["state"] == "ready", d
def faults(name, fl, state, pages=None, maxt=45, extra=None):
    reset(); h = login(); u = f"https://{A}/about"; fk("/_fake/set", {"pages": [page(u, FULL)] if pages is None else pages, "faults": fl, **(extra or {})})
    post(h, A); prev = 0; end = time.time() + maxt
    while True:
        d = raw("GET", "/dossiers/" + A, headers=h)[1]; assert d["spent_units"] >= prev, ("spent fell", prev, d["spent_units"]); prev = d["spent_units"]
        if d["state"] != "building": break
        assert time.time() < end, "too long"; time.sleep(.05)
    l = log(); assert d["spent_units"] == units(l) <= 80, (name, d["spent_units"], units(l)); 
    if state: assert d["state"] == state, (name, d["state"])
    v = shape(d, {u: FULL}) ; return d, v, l
@t
def V59_all_calls_refused(): d, v, l = faults("all500", [{"op": "*", "mode": "status", "status": 500}], "failed"); assert d["spent_units"] == 0 and d["researched_at"] is None
@t
def V59_all_401(): faults("all401", [{"op": "*", "mode": "status", "status": 401}], "failed")
@t
def V59_failed_refresh_keeps_fields():
    d, v, l = faults("ok", [], "ready"); h = login(); fk("/_fake/set", {"faults": [{"op": "*", "mode": "status", "status": 503}]})
    raw("POST", f"/dossiers/{A}/refresh", None, K(h)); d2 = wait(h, A); assert d2["state"] == "failed" and d2["fields"] == d["fields"] and d2["researched_at"] == d["researched_at"] and d2["spent_units"] == d["spent_units"], d2["state"]
@t
def V70_429_every_third(): d, v, l = faults("429", [{"op": "*", "mode": "status", "status": 429, "every": 3}], "ready"); assert v == EXP, v
@t
def V32_exact_search_error_then_ok(): d, v, l = faults("exact", [{"op": "search", "mode": "status", "status": 500, "match": A, "times": 1}], "ready"); assert v == EXP and sum(e.get("query") == A and not e.get("status") for e in l) == 1
@t
def V70_research_refused(): d, v, l = faults("res", [{"op": "start", "mode": "status", "status": 500}], "ready"); assert v == EXP, v
@t
def V60_extract_refused_recall(): d, v, l = faults("ext500", [{"op": "extract", "mode": "status", "status": 500}], "ready"); assert v == EXP, v
@t
def V60_extract_nopage_recall(): d, v, l = faults("nopage", [{"op": "extract", "mode": "nopage"}], "ready"); assert v == EXP, v
@t
def V70_drop_connections(): faults("drop", [{"op": "*", "mode": "drop"}], None)
@t
def V70_bad_json(): faults("badjson", [{"op": "*", "mode": "badjson"}], None)
@t
def V61_latency_one_second():
    reset(); h = login(); u = f"https://{A}/about"; fk("/_fake/set", {"pages": [page(u, FULL)], "latency": 0.95, "run_seconds": 1.0}); t0 = time.time(); post(h, A); d = wait(h, A); el = time.time() - t0; assert el < 10, el; assert shape(d, {u: FULL}) == EXP; assert d["spent_units"] == units(log()) <= 80
@t
def V16_reset_during_build():
    reset(); h = login(); fk("/_fake/set", {"pages": [page(f"https://{A}/about", FULL)], "latency": 1.0}); post(h, A); time.sleep(.6)
    assert raw("POST", "/_test/reset", fixture())[0] == 204; h = login(); time.sleep(1.5); n = len(log()); time.sleep(4); assert len(log()) == n, "calls after reset"; err(raw("GET", "/dossiers/" + A, headers=h), 404, "not_found")
@t
def V68_refresh_while_running():
    reset(); h = login(); fk("/_fake/set", {"pages": [page(f"https://{A}/about", FULL)], "latency": .5}); r = post(h, A); s = raw("POST", f"/dossiers/{A}/refresh", None, K(h)); assert s == (202, r[1]); wait(h, A); assert sum(e.get("query") == A for e in log()) == 1
@t
def V69_44_list():
    reset(); h = login(); ds = ["b.test", "a.test", "acme-robotics.test", "z.test"]
    fk("/_fake/set", {"pages": [page(f"https://{A}/about", FULL)]})
    for d in ds: post(h, d)
    for d in ds: wait(h, d)
    G = lambda q="": raw("GET", "/dossiers" + q, headers=h); r = G()[1]; assert [x["domain"] for x in r["dossiers"]] == sorted(ds) and r["has_more"] is False
    assert all(set(x) == {"dossier_id", "domain", "state", "legal_name", "researched_at", "spent_units"} for x in r["dossiers"])
    r = G("?limit=2&offset=1")[1]; assert [x["domain"] for x in r["dossiers"]] == sorted(ds)[1:3] and r["has_more"] is True
    assert G("?limit=2&offset=2")[1]["has_more"] is False and G("?offset=99999999999999999999")[1] == {"dossiers": [], "has_more": False}
    assert len(G("?q=")[1]["dossiers"]) == 4 and [x["domain"] for x in G("?q=ROBOTICS,%20inc")[1]["dossiers"]] == [A] and [x["domain"] for x in G("?q=ACME-")[1]["dossiers"]] == [A]
    for bad in ["limit=0", "limit=201", "limit=1e2", "limit=4.0", "limit=%2B4", "limit=-1", "limit=", "offset=-1", "offset=", "offset=1e9", "limit=%D9%A3", "offset=%201", "limit=1_0"]: err(G("?" + bad), 422, "validation_failed")
    assert G("?limit=200&zz=1&limitx=q")[0] == 200
@t
def V75_79_export_import():
    reset(); h = login(); u = f"https://{A}/about"; fk("/_fake/set", {"pages": [page(u, FULL)]}); r = post(h, A, "kx"); d = wait(h, A)
    e = raw("GET", "/_test/export"); assert e[0] == 200 and e[1]["track"] == "dossier" and e[1]["format_version"] == 1 and isinstance(e[1]["state"], dict); assert PW not in json.dumps(e[1])
    raw("POST", "/_test/clock", {"now": "2026-04-01T00:00:00+00:00"}); reset("2027-01-01T00:00:00+00:00"); o = login("bob@example.com"); n = len(log())
    assert raw("POST", "/_test/import", e[1])[0] == 204 and raw("POST", "/_test/import", e[1])[0] == 204 and raw("GET", "/_test/export")[1] == e[1]
    err(raw("GET", "/dossiers", headers=o), 401, "unauthenticated"); assert raw("GET", "/dossiers/" + A, headers=h)[1] == d; assert post(h, A, "kx") == (200, r[1]); err(post(h, "q.test", "kx"), 409, "idempotency_key_reuse"); login(); assert len(log()) == n
    err(raw("POST", "/_test/clock", {"now": "2026-12-31T00:00:00+00:00"}), 422, "validation_failed")
    for bad in [{}, {**e[1], "track": "x"}, {**e[1], "format_version": 2}, {**e[1], "format_version": True}, {**e[1], "state": {}}, {**e[1], "state": []}, {**e[1], "state": None}, {k: v for k, v in e[1].items() if k != "state"}]:
        x = raw("POST", "/_test/import", bad); assert x[0] in (400, 422), x; assert x[0] == 422 or bad.get("state") in ([], None), (bad.keys(), x)
    err(raw("POST", "/_test/import", b"{"), 400, "malformed_request"); assert raw("GET", "/dossiers/" + A, headers=h)[1] == d
@t
def V78_export_during_build():
    reset(); h = login(); u = f"https://{A}/about"; fk("/_fake/set", {"pages": [page(u, FULL)], "latency": .7}); post(h, A, "kb"); time.sleep(.3); e = raw("GET", "/_test/export")[1]; wait(h, A); 
    assert raw("POST", "/_test/import", e)[0] == 204; d = raw("GET", "/dossiers/" + A, headers=h)[1]; assert d["state"] == "failed" and d["researched_at"] is None and d["spent_units"] == 0 and all(x["status"] == "unknown" for x in d["fields"].values()), d
    assert post(h, A, "kb")[0] == 200; raw("POST", f"/dossiers/{A}/refresh", None, K(h)); time.sleep(.2); d1 = wait(h, A); raw("POST", f"/dossiers/{A}/refresh", None, K(h)); time.sleep(.3); e = raw("GET", "/_test/export")[1]; assert raw("POST", "/_test/import", e)[0] == 204; assert raw("GET", "/dossiers/" + A, headers=h)[1] == d1; time.sleep(6); assert raw("GET", "/dossiers/" + A, headers=h)[1] == d1
@t
def V11_46_load():
    reset(); h = login(); fk("/_fake/set", {"pages": [page(f"https://{A}/about", FULL)], "latency": .3}); bad = []
    def one(i):
        t0 = time.time(); r = [post(h, f"d{i % 25}.test"), raw("GET", "/dossiers", headers=h), raw("GET", "/dossiers/" + A, headers=h), raw("POST", "/auth/signup", {"email": f"l{i}@x.y", "password": PW, "display_name": "L"}), raw("GET", "/_test/export")]
        dt = time.time() - t0
        if dt > 5 * 5: bad.append(dt)
        return [x[0] for x in r], dt
    with ThreadPoolExecutor(50) as ex: rs = list(ex.map(one, range(150)))
    assert not bad, bad[:5]; print("   slowest 5-request chain", round(max(x[1] for x in rs), 2)); 
    for i in range(25): assert wait(h, f"d{i}.test", 60)["state"] in ("ready", "failed")
@t
def V46_bodies():
    reset(); h = login()
    for b in [b"", b"null", b"1", b"[" * 20000, b'{"domain":' + b"[" * 20000, b"\xff\xfe", b'{"domain":"\\ud800.test"}', b'{"domain": NaN}', b'{"domain":"a.test","domain":"b.test"}', b'{"domain":1e999}', b'{"domain":' + b"1" * 5000 + b"}"]: raw("POST", "/dossiers", b, K(h)); raw("POST", "/_test/import", b); raw("POST", "/auth/login", b); raw("POST", "/_test/clock", b)
    raw("POST", "/dossiers", {"domain": A}, K(h, "é" * 10)); assert raw("GET", "/dossiers?q=%ff%00", headers=h)[0] == 200
res = []
for f in T:
    if ONLY and ONLY not in f.__name__: continue
    t0 = time.time()
    try: f(); print(f"PASS {f.__name__} {time.time()-t0:.1f}s", flush=True); res.append(1)
    except Exception as x:
        res.append(0); tb = traceback.extract_tb(x.__traceback__)[-1 if not isinstance(x, AssertionError) else -1]
        ln = [z for z in traceback.extract_tb(x.__traceback__) if z.name == f.__name__]
        print(f"FAIL {f.__name__} line {ln[-1].lineno if ln else '?'}/{tb.lineno}: {type(x).__name__} {str(x)[:700]}", flush=True)
print(f"{sum(res)}/{len(res)} passed"); sys.exit(sum(res) != len(res))
