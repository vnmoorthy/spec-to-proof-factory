"""Make stage-1 exports for the upgrade test. usage: make_export.py BASE FAKE outdir"""
import sys, os, json
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blackbox.py")).read().split("res = []\nfor f in T:")
OUT = sys.argv[3]; sys.argv[3:] = []; exec(src[0])
u = f"https://{A}/about"; n = "https://news.test/acme"
P = [page(u, "Kind: own\nPublished: 2026-01-10T00:00:00+00:00\n\n" + FULL.split("\n\n", 1)[1]), page(n, "Kind: news\nPublished: 2026-02-20T00:00:00+00:00\n\nAcme Robotics CEO: Sam Ortiz.\nAcme Robotics was founded in 2015.\n"), page("https://plain.test/x", "Acme Robotics is headquartered in Porto.\n")]
reset(); h = login(); fk("/_fake/set", {"pages": P, "claims": {"founded_year": {"value": 2013, "citations": [{"url": "https://claim.test/1", "excerpts": ["Acme Robotics was founded in 2013."]}]}}})
r = post(h, A, "upg"); d = wait(h, A); e = raw("GET", "/_test/export")[1]
fk("/_fake/set", {"latency": 1.0}); raw("POST", f"/dossiers/{A}/refresh", None, K(h, "r2")); time.sleep(2.5); e2 = raw("GET", "/_test/export")[1]; wait(h, A)
json.dump({"export": e, "running": e2, "dossier": d, "headers": h, "post": r[1], "pw": PW}, open(OUT + "/upgrade.json", "w")); print("ok", d["state"], {f: x["value"] for f, x in d["fields"].items()})
