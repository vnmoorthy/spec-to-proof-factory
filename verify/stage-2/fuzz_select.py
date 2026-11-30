#!/usr/bin/env python3
"""select.assemble against select_oracle.js on random pages. usage: fuzz_select.py <stage-2 dir> [n]"""
import sys, os, json, random, subprocess
sys.path.insert(0, sys.argv[1]); from app import select as SEL, support as S
D = os.path.dirname(os.path.abspath(__file__)); n = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
A = "acme-robotics.test"; src = open(D + "/bb2.py").read(); ns = {"random": random, "A": A}; exec(src[src.index("def mk("):src.index("@t\ndef S2_candidates")], ns); mk = ns["mk"]
bad = 0; p = subprocess.Popen(["node", "-e", "const o=require(process.argv[1]+'/select_oracle.js');require('readline').createInterface({input:process.stdin}).on('line',l=>{const q=JSON.parse(l);console.log(JSON.stringify(o.fields(q.domain,q.pages)))})", D], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
for seed in range(n):
    R = random.Random(seed); pages, seen = [], set()
    for i in range(R.randint(0, 8)):
        x = mk(R, i)
        if x["url"] in seen: continue
        seen.add(x["url"])
        if R.random() < .15: x["text"] = x["text"].replace("Kind:", "kind:").replace("\n", "\r\n")
        pages.append(x)
    p.stdin.write(json.dumps({"domain": A, "pages": pages}) + "\n"); p.stdin.flush(); o = json.loads(p.stdout.readline())
    got = SEL.assemble(A, [{"url": x["url"], "text": x["text"], "provider": "nimble", "kind": "page"} for x in pages], "2026-03-01T09:00:00+00:00")
    for f in S.FIELDS:
        a, b = got[f], o[f]
        if (a["status"], a["value"]) != (b["status"], b["value"]) or [(c["value"], c["url"], c["kind"], c["published_at"]) for c in a["candidates"]] != [(c["value"], c["url"], c["kind"], c["published_at"]) for c in b["candidates"]]:
            bad += 1; print(seed, f, a["value"], b["value"], [(c["value"], c["url"], c["kind"], c["published_at"]) for c in a["candidates"]], [(c["value"], c["url"], c["kind"], c["published_at"]) for c in b["candidates"]]) if bad < 4 else None
print("pages sets", n, "divergences", bad)
