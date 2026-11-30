#!/usr/bin/env python3
"""Differential fuzz: support.py (implementation) against oracle.js. usage: fuzz.py <dir containing app/> [n] [seed]"""
import json, random, subprocess, sys, os
root, n, seed = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20000, int(sys.argv[3]) if len(sys.argv) > 3 else 1
sys.path.insert(0, root)
from app import support as S
R = random.Random(seed); c = R.choice
DOMS = ["acme-robotics.test", "north.example", "zeta-3-labs.co.test", "ag.test", "3m.test", "a-b.test"]
PH = ["legal name","registered name","registered as","registered company","legal entity","name of record","headquartered in","headquarters in","head office in","based in","registered office in","registered seat in","chief executive officer","chief executive","CEO","founded","founding","established","incorporated","employs","employees","staff","people","headcount","workforce","raised","funding","invested","investment"]
NEG = ["in talks to","plans to","seeking","could","would","might","reportedly","rumoured","former","formerly","will become","not","notable","Not","performer"]
SUF = ["Inc.","Corp.","LLC","LLP","L.P.","Ltd","Limited","Pty Ltd","plc","PLC","GmbH","AG","KG","SE","AS","A/S","ASA","AB","Oy","Oyj","B.V.","N.V.","S.A.","S.A.S.","S.L.","S.r.l.","S.p.A.","s.r.o.","a.s.","K.K.","inc.","Ltd."]
WORDS = ["the","is","of","Dana","Ruiz","Müller","Zürich","Łódź","New","York","San","O'Neil","Smith-Jones","USA","AI","McLean","São","Paulo","since","in","and","about","X","Élan","İzmir","a","Holding","Group","Digital"]
NUM = ["2014","1799","2100","1800","2099","120","1,200","12.5","12,000,000","0","10","11","50","51","200","201","10000","10001","5,000","12,00","1234,567","1.2.3","007","51-200","2014-2018","2,014","2014.0","12M","5k","x9","9x","١٢","0.5","2014,","1990s","120.","10,001"]
AMT = ["$12M","5million dollars","$5million","5 milliondollars","$5thousand","5.5million US dollars","$12.5 million","US$12 million","USD 12 million","$12m","$12,000,000","12 million dollars","12,000,000 US dollars","€12M","A$5M","AUS$5","$ 5 bn","$5BN","USD5M","usd 5 thousand","$12 millions","$12MM","$1.2345 k","$0.5","$1.5","$12 M","$12 million dollars","12m dollars","2014 dollars","$2014","$2,014","$12-15 million","$1.2.3M","us$3mn","5 dollarsx","5  dollars","US $5","12 Million Dollars","$3 billion.","12 us DOLLARS","$12,00","$5K","x$5","5$", "C$ 12 million","12.5 thousand dollars"]
def name(d):
    nm = d.split(".")[0].replace("-", " ")
    return c([nm, nm.title(), nm.upper(), d, d.title(), d.upper(), nm.title()+"'s", nm.title()+"x", nm.title(), nm.title()])
def tok(d):
    r = R.random()
    if r < .18: return name(d)
    if r < .36: return c([str, str.title, str.upper, str, str])(c(PH))
    if r < .39: return c(NEG)
    if r < .50: return c(SUF)
    if r < .72: return c(WORDS)
    if r < .85: return c(NUM)
    return c(AMT)
SEP = [" "]*16 + ["  ", ", ", "-", ". ", "! ", '." ', ".) ", "\n", "\t", "? ", "", " ", ".” ", "; ", ": ", "/", "...  ", " "]
def templ(d):
    nm = name(d)
    return c([
      lambda: f"{nm}{c([' ',', ',' Holding ',' AI Group, ',' ',''])}{c(SUF)} is the {c(PH[:6])} on file{c(['.','',' in '+c(WORDS)])}",
      lambda: f"The {c(PH[:6])} is {nm}{c([' ',', ',' Holding ',' USA ',' Pty '])}{c(SUF)}{c(['.',' .','',')',' and '+nm+' '+c(SUF)])}",
      lambda: f"{nm} is {c(PH[6:12])} {c(WORDS)}{c([' ','-',', ','  '])}{c(WORDS)}{c([' ','-',', '])}{c(WORDS)}.",
      lambda: f"{c(WORDS)} {c(WORDS)} {c(WORDS)} is {c(PH[12:15])} of {nm}.",
      lambda: f"{nm} {c(PH[12:15])} {c(WORDS)} {c(WORDS)}{c([' ','-',', '])}{c(WORDS)}.",
      lambda: f"{nm} was {c(PH[15:19])} in {c(NUM)}{c([' with '+c(AMT),' and '+c(NUM),''])}.",
      lambda: f"{nm} {c(PH[19:25])} {c(NUM)}{c([' to '+c(NUM),'-'+c(NUM),'',' plus '+c(AMT)])} people{c(['.','!','?'])}",
      lambda: f"{nm} {c(PH[25:])} {c(AMT)}{c([' and '+c(AMT),'',' from '+c(NUM),''])}.",
    ])()
def text(d):
    if R.random() < .6: return templ(d)
    s = ""
    for _ in range(R.randint(2, 12)): s += tok(d) + c(SEP)
    return s
def page(d):
    h = c(["", "", "Title: x\nFacts: {}\n\n", "Content-Type: a\n\n", "X-Y: a\n\n", "Foo:\n\n", "Foo:bar\n\n", "foo: a\n\n", "Foo: a\nno header line\n\n", "Foo: a\r\n\r\n", "Facts: {}\n"])
    return h + c(["\n", " ", "\r\n", "\n\n"]).join(text(d) for _ in range(R.randint(1, 4)))
P = subprocess.Popen(["node", os.path.join(os.path.dirname(os.path.abspath(__file__)), "oracle.js")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
qs = []
for _ in range(n):
    d = c(DOMS); r = R.random()
    if r < .75: qs.append({"op": "sup", "domain": d, "field": c(S.FIELDS), "excerpt": text(d)})
    elif r < .95: qs.append({"op": "sent", "text": page(d)})
    else:
        s = c(["", " ", "\t", "www.", "WWW.", "www.www."]) + c([d, d.upper(), d + ".", d + "..", "http://" + d, d + "/x", "x" * 63 + ".test", "x" * 64 + ".test", "-a.test", "a-.test", "a_b.test", "é.test", "test", "a..b", ".a.b", "www.test", "www.", "a.b", "1.2", ("a" * 61 + ".") * 4 + "abcde", ("a" * 61 + ".") * 4 + "abcdef", "K.test", "a b.test"]) + c(["", " ", "\n", " ", ". "])
        qs.append({"op": "norm", "raw": s})
import threading
out = []
t = threading.Thread(target=lambda: out.extend(json.loads(l)["r"] for l in P.stdout)); t.start()
for q in qs: P.stdin.write(json.dumps(q) + "\n")
P.stdin.close(); t.join()
bad = 0; sup = 0
for q, o in zip(qs, out):
    if q["op"] == "sup": got = S.supported_value(q["domain"], q["field"], q["excerpt"]); sup += o is not None
    elif q["op"] == "sent": got = S.sentences(S.prose(q["text"]))
    else: got = S.normalise_domain(q["raw"])
    if got != o or (type(got) is not type(o)):
        bad += 1
        if bad <= 25: print(json.dumps({"q": q, "impl": got, "oracle": o}, ensure_ascii=False))
print(f"n={n} seed={seed} supported={sup} divergences={bad}")
sys.exit(bad > 0)
