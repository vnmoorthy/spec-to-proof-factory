"""Adversary test double for the nimble and tavily endpoints WebRouter calls. Standard library only.

  python fake.py [port]
Control (JSON):
  POST /_fake/set   {"pages":[{url,title,text,"tags":[..]}], "claims":{field:{value,citations:[{url,excerpts}]}},
                     "faults":[{"op","mode","status","seconds","times","match"}], "latency": s,
                     "run_seconds": s, "trust": true}
  POST /_fake/clear   -> empties log, faults and corpus
  GET  /_fake/log     -> every request, with op, query/url, units and outcome
ops: search extract start poll result tavily_search tavily_extract
modes: status (HTTP status), hang (sleep then answer), drop (close without answer), nopage (extract; 200 blocked),
       page404 (extract; status success, page status_code 404), badjson (200, unparseable), stall (answer headers, then sleep)
"""
import json, sys, threading, time, uuid, socket, struct
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

L = threading.Lock()
S = {"pages": [], "claims": {}, "faults": [], "latency": 0.0, "run_seconds": 0.5, "trust": True, "bad_start_status": None}
LOG, RUNS = [], {}
COST = {("search", "lite"): 1, ("search", "standard"): 5, ("search", "deep"): 15}

R429 = {}
def limited(op, ident, e):
    """Per-identity 429s: S["limit429"] = {"n": 3, "ops": [...]}; an early repeat (<1 s) is 429 again."""
    cfg = S.get("limit429")
    if not cfg or (cfg.get("ops") and op not in cfg["ops"]): return False
    with L:
        cnt, last = R429.get(ident, (0, 0.0))
        early = cnt > 0 and time.time() - last < 1.0
        e["early"] = early
        if early or cnt < cfg.get("n", 3):
            R429[ident] = (cnt if early else cnt + 1, time.time() + 0.0)
            return True
        R429.pop(ident, None)   # answered: the run of 429s is over
        S["limit429"].setdefault("done", []).append(ident)
    return False

def fault(op, text):
    with L:
        for f in S["faults"]:
            if f.get("op") not in (op, "*"): continue
            if f.get("match") and f["match"] not in text: continue
            if "times" in f:
                if f["times"] <= 0: continue
                f["times"] -= 1
            if f.get("every"):
                f["_n"] = f.get("_n", 0) + 1
                if f["_n"] % f["every"]: continue
            return dict(f)

def name_of(domain): return domain.split(".")[0].replace("-", " ")

def matches(query):
    q = query.lower(); out = []
    for p in S["pages"]:
        dom = p.get("company", "")
        if dom and not (dom in q or name_of(dom) in q): continue
        tags = p.get("tags")
        if tags and not any(t.lower() in q for t in tags): continue
        out.append((0 if tags else 1, p))
    return [p for _, p in sorted(out, key=lambda x: x[0])][:10]

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def send(self, status, obj, raw=None):
        b = raw if raw is not None else json.dumps(obj).encode()
        self.send_response(status); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}
    def record(self, op, **kw):
        e = {"t": time.time(), "op": op, "units": 0, **kw}
        with L: LOG.append(e)
        return e
    def guard(self, op, text, e, units):
        """Returns True when the request was already answered (or dropped)."""
        e["units"] = units
        if S["latency"]: time.sleep(S["latency"])
        ident = op + "|" + json.dumps(self.args, sort_keys=True) + "|" + self.path
        if limited(op, ident, e) if ident not in (S.get("limit429") or {}).get("done", []) else False:
            e["units"] = 0; e["status"] = 429; e["fault"] = "429"
            self.send(429, {"message": "slow down"}); R429[ident] = (R429[ident][0], time.time()); return True
        f = fault(op, text)
        if not f: return None
        e["fault"] = f["mode"]
        m = f["mode"]
        if m == "status":
            e["units"] = 0; e["status"] = f.get("status", 500)
            self.send(e["status"], {"detail": {"error": "fake"}, "message": "fake error"}); return True
        if m == "hang": time.sleep(f.get("seconds", 30)); return None
        if m == "drop":
            self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
            self.close_connection = True; self.connection.close(); return True
        if m == "badjson": self.send(200, None, b"{not json"); return True
        return m
    def do_GET(self): self.route("GET")
    def do_POST(self): self.route("POST")
    def route(self, method):
        try: self._route(method)
        except (BrokenPipeError, ConnectionResetError, OSError): self.close_connection = True
    def _route(self, method):
        p = self.path.split("?")[0]; b = self.body() if method == "POST" else {}; self.args = b
        if p == "/_fake/set":
            with L: S.update(b)
            return self.send(200, {})
        if p == "/_fake/clear":
            with L:
                LOG.clear(); RUNS.clear(); R429.clear()
                S.update(pages=[], claims={}, faults=[], latency=0.0, run_seconds=0.5, trust=True, limit429=None)
            return self.send(200, {})
        if p == "/_fake/log":
            with L: return self.send(200, LOG)
        if p.endswith("/v2/search") and method == "POST":
            depth = "deep" if b.get("full_content") else b.get("search_depth", "standard")
            e = self.record("search", provider="nimble", query=b.get("query"), depth=depth, auth=bool(self.headers.get("Authorization")))
            g = self.guard("search", b.get("query", ""), e, {"lite": 1, "standard": 5, "deep": 15}[depth])
            if g is True: return
            res = []
            for i, pg in enumerate(matches(b.get("query", ""))):
                t = pg["text"]; prose = t
                content = {"lite": "", "standard": t[:2000], "deep": t}[depth]
                res.append({"title": pg.get("title", ""), "description": prose[:120], "url": pg["url"], "content": content,
                            "metadata": {"country": "US", "entity_type": "organic", "locale": "en", "position": i + 1}})
            return self.send(200, {"request_id": str(uuid.uuid4()), "results": res, "total_results": len(res)})
        if p.endswith("/v2/extract") and method == "POST":
            url = b.get("url", "")
            e = self.record("extract", provider="nimble", url=url, render=b.get("render"), formats=b.get("formats"))
            g = self.guard("extract", url, e, 3 if b.get("render") else 1)
            if g is True: return
            pg = next((x for x in S["pages"] if x["url"] == url), None)
            if pg is None or g == "nopage":
                return self.send(200, {"status": "failed", "url": url, "task_id": "t", "status_code": 404, "data": {}, "warnings": []})
            sc = 404 if g == "page404" else 200
            return self.send(200, {"status": "success", "url": url, "task_id": "t", "status_code": sc,
                                   "data": {"markdown": pg["text"] if b.get("render") else pg.get("static", pg["text"]), "html": None}, "metadata": {}})
        if p.endswith("/v2/agents/runs") and method == "POST":
            e = self.record("start", provider="nimble", input=b.get("input"), schema=b.get("output_schema"))
            g = self.guard("start", b.get("input", ""), e, 25)
            if g is True: return
            rid = "run_" + uuid.uuid4().hex
            with L: RUNS[rid] = {"t": time.time(), "schema": b.get("output_schema") or {}}
            return self.send(200, self.run(rid, "queued"))
        if "/v2/agents/" in p and method == "GET":
            parts = p.split("/"); op = "result" if parts[-1] == "result" else "poll"
            rid = parts[-2] if op == "result" else parts[-1]
            e = self.record(op, provider="nimble", run=rid)
            g = self.guard(op, rid, e, 0)
            if g is True: return
            r = RUNS.get(rid)
            if not r: return self.send(404, {"message": "no run"})
            done = time.time() - r["t"] >= S["run_seconds"]
            final = S.get("final_status") or "completed"
            if op == "poll": return self.send(200, self.run(rid, final if done else "running"))
            props = (r["schema"].get("properties") or {}) if isinstance(r["schema"], dict) else {}
            content = {k: (S["claims"].get(k) or {}).get("value") for k in props}
            claims = [{"path": S["claims"][k].get("path", k), "confidence": "high", "reasoning": "", "citations": S["claims"][k].get("citations", [])}
                      for k in props if k in S["claims"]]
            out = {"type": "json", "content": content, "trust": {"claims": claims, "sources": [], "confidence": "high", "reasoning": ""} if S["trust"] else None}
            return self.send(200, {"output": out, "run": self.run(rid, "completed")})
        if p.endswith("/search") and method == "POST":
            d = b.get("search_depth", "basic"); raw = b.get("include_raw_content")
            e = self.record("tavily_search", provider="tavily", query=b.get("query"), depth="deep" if raw else d)
            g = self.guard("tavily_search", b.get("query", ""), e, 8 if d == "basic" and not raw else 16)
            if g is True: return
            res = [{"url": x["url"], "title": x.get("title", ""), "content": x["text"][:400], "score": 1.0,
                    "raw_content": x["text"] if raw else None} for x in matches(b.get("query", ""))]
            return self.send(200, {"query": b.get("query"), "results": res, "response_time": 0.1, "request_id": "r"})
        if p.endswith("/extract") and method == "POST":
            urls = b.get("urls"); urls = [urls] if isinstance(urls, str) else urls or []
            e = self.record("tavily_extract", provider="tavily", urls=urls)
            g = self.guard("tavily_extract", " ".join(urls), e, 2 * len(urls))
            if g is True: return
            ok = [x for x in S["pages"] if x["url"] in urls and g != "nopage"]
            okset = {x["url"] for x in ok}
            return self.send(200, {"results": [{"url": x["url"], "raw_content": x["text"]} for x in ok],
                                   "failed_results": [{"url": u, "error": "no page"} for u in urls if u not in okset], "response_time": 0.1})
        self.record("unknown", path=p, method=method); self.send(404, {"message": "unknown"})
    def run(self, rid, status):
        return {"id": rid, "created_at": "2026-01-01T00:00:00Z", "effort": "low", "interaction_id": "i", "is_active": status in ("queued", "running"),
                "status": status, "web_search_agent_id": "agent_1", "completed_at": None, "error": {"message": "x", "ref_id": rid} if status == "failed" else None, "prompt": ""}

class Srv(ThreadingHTTPServer):
    daemon_threads = True; request_queue_size = 256

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9555
    Srv(("0.0.0.0", port), H).serve_forever()
