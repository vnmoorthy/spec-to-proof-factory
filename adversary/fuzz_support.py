import sys, random, importlib.util
sys.path.insert(0, __file__.rsplit("/",1)[0]); import oracle as o
spec=importlib.util.spec_from_file_location("support",sys.argv[1]); s=importlib.util.module_from_spec(spec); sys.modules["support"]=s; spec.loader.exec_module(s)
R=random.Random(int(sys.argv[2]) if len(sys.argv)>2 else 1); N=int(sys.argv[3]) if len(sys.argv)>3 else 60000
D=["acme-robotics.test","www1.test","a.test","nova.io","zürich.test"][:4]
W=["Acme","Robotics","Acme Robotics","ACME ROBOTICS","acme-robotics.test","Nova","nova.io","A","a.test","Dana","Ruiz","José","Müller","Zürich","O'Brien","McDonald","Jean-Luc","Lisbon","New York","Stratford-upon-Avon","AI","USA","U.S.A.","S.A.","S.A.S.","Inc.","Inc","Corp.","LLC","LLP","L.P.","Ltd","Limited","Pty Ltd","plc","PLC","GmbH","AG","SE","AS","A/S","ASA","Oy","Oyj","B.V.","S.r.l.","s.r.o.","a.s.","K.K.",", ",",",".","!","?","\"","”",")","(",":",";","-","–","  ","\t","\n"," "," ","2014","2014-2016","1,999","2014.","1800","2099","2100","1799","120","1,200","12,00","1.5","0","10001","51-200","120k","Q3","€12m","$12M","$12.5 million","US$12 million","USD 12 million","usd12bn","$12,000,000","$ 12 m","$12m","$12mn","$12mm","$1.5","$1.2345 k","A$12m","C$5m","12 million dollars","12,000,000 US dollars","12 dollars","5million dollars","$12 million dollars","$5-10 million","$.5m","the","of","is","was","in","and","about","has","for","by","The","In","Officer"]
for l in o.PH.values(): W+=l+[l[0].title(),l[0].upper()]
W+=o.NEG+["cannot","nothing"]
bad={}
for i in range(N):
    d=R.choice(D); nm=d.split(".")[0].replace("-"," ")
    f=R.choice(o.FIELDS); base=[R.choice(W) for _ in range(R.randint(0,6))]
    base=[w for w in base if w not in o.NEG or R.random()<.1]
    base.insert(R.randint(0,len(base)),R.choice([nm,nm.title(),d])); base.insert(R.randint(0,len(base)),R.choice(o.PH[f]))
    if f in("hq_city",) and R.random()<.6:
        base.append(R.choice(o.PH[f])+" "+R.choice(["Lisbon","New York","Aix-en-Provence","Baden-Baden","Zürich","São Paulo","Lisbon-Porto City"]))
    if f=="legal_name" and R.random()<.6: base.append(nm.title()+R.choice([" "," Group ",", "," AI "])+R.choice(o.SUF))
    t="".join(w+(R.choice([" "]*9+["","  "])) for w in base)+R.choice(["",".","!"])
    def ex(fn,*a):
        try: return fn(*a)
        except Exception as e: return "EXC "+repr(e)
    for fld in o.FIELDS:
        a=ex(o.supported,d,fld,t); b=ex(s.supported_value,d,fld,t)
        if a!=b: bad.setdefault(fld,[]).append((len(t),d,t,a,b))
    a=ex(o.sentences,t); b=ex(s.sentences,t)
    if a!=b: bad.setdefault("sentences",[]).append((len(t),d,t,a,b))
for f,l in bad.items():
    print(f,len(l)); 
    for x in sorted(l,key=lambda z:z[0])[:6]: print("   ",x[1:])
print("done",N)
