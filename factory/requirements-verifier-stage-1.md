# Stage 1 — verifier's independent requirement list (written before reading the ledger)

§1
V1 Every asserted value cites >=1 excerpt a provider endpoint served to this service, and the excerpt supports the value.
V2 No citation invented, reworded, or attached to a value it does not support.
V3 No build spends more than 80 units, under concurrency, retries and faults.
V4 Dossier: six fields; built in the background; only the HTTP API.
§2
V5 Dockerfile and RUN.md (one command builds and starts).
V6 Image runs alone with -e PORT and a port mapping; all deps, init and seed inside; no compose.
V7 Must research with Nimble alone; Tavily absent must not prevent it; works without TAVILY_* set (and without any key: still no 5xx).
V8 Every provider request goes through web_router (in process or Python helper).
V9 Stage folder's dependency manifest lists `webrouter>=0.12.0`; installed from PyPI in the Docker build with extras.
V10 NIMBLE_API_KEY / NIMBLE_BASE_URL from environment; tavily base through provider_config.
V11 2 vCPU, 3 GiB, healthy < 60 s, 50 in flight, 5 s per request (10 s reset).
V12 No run-time network except provider endpoints (no tokenizer / telemetry downloads); runtime assets in image.
§3
V13 Listen 0.0.0.0:PORT default 8080.
V14 GET /health 200 {"status":"ok"}; no provider call.
V15 POST /_test/reset: 204; replaces ALL state: users, dossiers, idempotency, tokens; repeatable; no auth.
V16 A build running at reset never changes later state.
V17 Clock moves only on reset / clock; every timestamp from it; before the first reset follows system time.
V18 POST /_test/clock 204; RFC 3339 explicit offset; earlier than current -> 422, unchanged; equal accepted; no auth; missing/naive/bad -> 422; wrong type -> 400.
V19 Responses application/json; charset=utf-8, errors included.
V20 Response timestamps RFC 3339 with explicit offset.
V21 Unknown body fields and query parameters ignored.
V22 IDs opaque strings <= 64 chars.
§4
V23 All users see the same dossiers.
V24 Normalisation in order: strip whitespace, lowercase, one trailing '.', one leading 'www.'.
V25 Valid host: >=2 labels, each 1..63 [a-z0-9-], no leading/trailing '-', total <=253; otherwise 422 (bodies and paths, URLs included).
V26 Responses carry the normalised domain.
V27 Exactly six fields, types as tabled; funding and year integers; headcount enum.
V28 String value as the excerpt writes it, no surrounding whitespace.
V29 known <=> value non-null; known has >=1 citations; unknown: null + [].
V30 Citation {url, excerpt, provider}; url the page served; provider nimble|tavily that served it.
V31 Evidence: every page some search through any provider for any query naming the company returns, full text; every claim of a nimble research run asking all six fields.
V32 Exactly one provider-answered search per build with query == normalised domain; errors don't count.
V33 All other answered searches use other queries.
V34 Excerpt: char-for-char from served text, whitespace runs may be one space; 1..500 chars; from prose not header.
V35 Supports: Appendix A alone (Facts and claims are informative only).
V36 Research claim asserted only when its citation supports it.
V37 unknown when no evidence supports, even when claimed.
V38 Several supported values: holds one, cites only excerpts for that one.
V39 Header parse: capitalised word(s) joined by '-', "Name: value"; ends at first empty line; first line not header -> all prose.
V40 Fixture: now required; users seeded can log in immediately; user_id is the fixture id.
V41 Two users sharing an email -> 422, changes nothing. Malformed reset -> 400/422, changes nothing.
§5
V42 Every 4xx/5xx carries error body (404 unknown routes, 405 too).
V43 Codes 400 malformed_request, 400 missing_idempotency_key, 401, 404, 409 idempotency_key_reuse, 422.
V44 Integer query params plain decimal digits; 1e9, 4.0, +4, empty, -1, non-ASCII digits -> 422.
V45 Key 1..255 else 422 (over), 400 (absent/empty). limit 1..200; offset >=0 (huge offset not 5xx).
V46 No 5xx ever, concurrent load and provider errors included.
§6
V47 signup 201 {user_id, display_name, token}; login 200 same.
V48 409 email_taken; pw <8 422; bad email 422; display_name empty/>100 422; login failure 401.
V49 401 precedence over missing key. Missing/malformed/unknown bearer 401. Multiple tokens.
V50 Passwords hashed. Export holds no plaintext.
§7
V51 Scoped to user; method+path+body; same key other path succeeds.
V52 Missing 400; replay 200 identical JSON; different body 409; after 4xx first use.
V53 Same body as JSON value; unknown fields play no part; refresh's body ignored (even unparseable).
V54 Differing case of domain in path/body: different requests.
V55 Concurrent identical: exactly one normal response, others 200; one effect.
V56 Replay returns the original even after the dossier changed; no build, no provider call.
V57 Claimed key resolved before field validation -> 409 for invalid body.
§8
V58 Build states; one at a time; fields replaced at completion; build time = clock when the request was received.
V59 ready when completed; failed when no provider call succeeded; failed leaves fields (and researched_at) unchanged.
V60 ready: field known exactly when evidence supports (recall: all pages reachable by search, under the 80 cap).
V61 Each call within 1 s -> build ends within 10 s of the request.
V62 Live: no give-up on a call waiting < 30 s; gathering not stopped in first 120 s; ends within 300 s. Live = NIMBLE_BASE_URL unset or host sdk.nimbleway.com.
V63 No provider calls on any request other than the two writes.
V64 POST /dossiers 202 {dossier_id, domain, state building} new; 200 existing with current state, no build; concurrent -> one.
V65 domain missing/invalid 422.
V66 GET dossier shape; researched_at null or last ready build's time; spent_units all builds.
V67 GET path normalised; invalid 422; none 404.
V68 refresh 202; while running 202 same body, no second build; 404 none; always makes provider calls; cumulative spent.
V69 list: order by domain, q substring case-insensitive on domain or legal_name, empty q all, limit 50 default, has_more.
§9
V70 Cost table; max 10 results/search; error status costs 0; timeout/conn failure costs; extract with no page costs "whatever status says so".
V71 nimble extract never sets render.
V72 Stops before exceeding 80, completes with what it has.
V73 Research query names the domain; output schema property names are the six field names; started run 25, poll free.
V74 Retries inside WebRouter/SDK counted in spend.
§10
V75 export 200 {track, format_version 1, state}; import 204 atomic replace; repeat safe; bad -> 400/422 unchanged.
V76 Preserves accounts, tokens, dossiers (ids, fields, citations, researched_at, spent), idempotency, failed keys reusable; identities stable.
V77 Import removes previous data and credentials; no provider call; clock unchanged by both.
V78 Export during build: dossier as before; import: last completed state or failed/unknown.
V79 Reset clears imported state. Export read only. Cross-process portable.
§11
V80 Linearizable; requirements hold at every read.
Appendix A
V81 A.1 sentence split: lines, enders . ! ? + closers " ” ’ ) , whitespace follows; legal suffix '.' whole word exception; trim; drop empties.
V82 single sentence after whitespace collapse.
V83 A.2(2) names company (domain or name) whole word, case-insensitive; name = first label, '-' as space.
V84 A.2(3)(4) statement and negating phrases, whole word, case-insensitive; phrase space = one space.
V85 A.2(5) >=1 value and every value normalises to V.
V86 A.4 capitalised word, any alphabet; uppercase word; boundaries letter/digit.
V87 A.4 number grammar, joins and letters adjacency.
V88 legal_name: company match, words, optional comma, one space, suffix; shortest at same start.
V89 hq_city: directly after phrase + one space; longest run, joined by space or '-'; not part of a longer run.
V90 ceo: company name and statement phrases removed and separate; runs of exactly two or three.
V91 founded_year 4 digits 1800..2099 not in amount.
V92 headcount: no decimal part, >=1, not part of amount; ranges two numbers.
V93 amounts grammar both forms, boundaries, whole dollars only.
