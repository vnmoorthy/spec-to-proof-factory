#!/usr/bin/env python3
"""Large pages and exports (§10: control calls within 10 s). usage: large.py BASE FAKE"""
import sys, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blackbox.py")).read().split("res = []\nfor f in T:")
exec(src[0]); T.clear()
@t
def V75_large_export_import():
    reset(); h = login(); big = FULL + ("Filler words that say nothing about any company at all. " * 19000); u = "https://big.test/p"
    fk("/_fake/set", {"pages": [page(u, big)] + [page(f"https://n{i}.test/", FULL.replace("Acme Robotics", "Other Co"), co="") for i in range(5)]})
    post(h, A); d = wait(h, A, 60); print("   1 MiB page build:", d["state"], d["spent_units"], [f for f, x in d["fields"].items() if x["value"] is None]); assert d["state"] == "ready" and shape(d, {u: big}) == EXP
    fk("/_fake/set", {"pages": [page(f"https://n{i}.test/", FULL, co="") for i in range(5)]}); t0 = time.time()
    for s in range(0, 200, 25):
        with ThreadPoolExecutor(25) as ex: list(ex.map(lambda i: post(h, f"d{i}.test"), range(s, s + 25)))
        for i in range(s, s + 25): wait(h, f"d{i}.test", 60)
    print("   200 builds", round(time.time() - t0, 1), "s"); a = time.time(); e = raw("GET", "/_test/export", timeout=30); ex_t = time.time() - a; n = len(json.dumps(e[1])); a = time.time(); im = raw("POST", "/_test/import", e[1], timeout=30); im_t = time.time() - a
    print("   export", round(ex_t, 2), "s,", n // 1024, "KiB; import", round(im_t, 2), "s"); assert im[0] == 204 and ex_t < 10 and im_t < 10
    assert raw("GET", "/dossiers/" + A, headers=h)[1] == d and len(raw("GET", "/dossiers?limit=200", headers=h)[1]["dossiers"]) == 200
exec("res = []\nfor f in T:" + src[1])
