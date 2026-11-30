# Stage 1 requirements ledger

Source: challenges/dossier/spec/stage-1.md (whole file, generated sentence split; text quoted verbatim). Risk H/M. Acceptance is stated per section group (time-boxed; noted in verdict log). Carry-forward: none (first stage). Evidence starts empty.

| id | section | requirement (verbatim) | acceptance | risk | owner | evidence |
|---|---|---|---|---|---|---|
| R1.1 | Dossier — Stage 1: company profiles | This stage defines the initial service and its API. | black-box request with the stated status, code and body | M | surface | |
| R1.2 | Dossier — Stage 1: company profiles | Build from the supplied requirements. | black-box request with the stated status, code and body | M | surface | |
| R1.3 | Dossier — Stage 1: company profiles | Source code, API documentation and schemas from existing products in this domain must not be used. | black-box request with the stated status, code and body | M | surface | |
| R1.4 | Dossier — Stage 1: company profiles | WebRouter's own documentation may be used. | black-box request with the stated status, code and body | M | surface | |
| R1.5 | 1. Scope | A caller asks for a company by its web domain. | every citation checked by oracle against served text; spend <= 80 | H | core | |
| R1.6 | 1. Scope | The service researches the company on the web and keeps a **dossier**: a profile of six fields, each with the value the web supports and the excerpts it came from. | every citation checked by oracle against served text; spend <= 80 | H | core | |
| R1.7 | 1. Scope | A dossier is built in the background, read any number of times, and refreshed on request. | every citation checked by oracle against served text; spend <= 80 | H | core | |
| R1.8 | 1. Scope | Only the HTTP API is required. | every citation checked by oracle against served text; spend <= 80 | H | core | |
| R1.9 | 1. Scope | The following apply to all operations, including concurrent requests and retries: | every citation checked by oracle against served text; spend <= 80 | H | core | |
| R1.10 | 1. Scope | Every value the service asserts cites at least one excerpt that a provider endpoint served to this service, and that excerpt supports the value. | every citation checked by oracle against served text; spend <= 80 | H | core | |
| R1.11 | 1. Scope | No citation is invented, reworded, or attached to a value it does not support. | every citation checked by oracle against served text; spend <= 80 | H | core | |
| R1.12 | 1. Scope | No build of a dossier spends more than 80 units (§9). | every citation checked by oracle against served text; spend <= 80 | H | core | |
| R1.13 | 1. Scope | Contact data, people search, and fields other than the six in §4 are out of scope. | every citation checked by oracle against served text; spend <= 80 | H | core | |
| R1.14 | 2. Delivery and deployment | Deliver an HTTP service, a `Dockerfile` and a `RUN.md` with a command that builds and starts the service without manual setup. | image builds and serves from RUN.md within limits | M | surface | |
| R1.15 | 2. Delivery and deployment | Language, framework and storage are unrestricted. | image builds and serves from RUN.md within limits | M | surface | |
| R1.16 | 2. Delivery and deployment | A `docker-compose.yml` is optional. | image builds and serves from RUN.md within limits | M | surface | |
| R1.17 | 2. Delivery and deployment | The submission is a containerized HTTP service, not a Python package. | image builds and serves from RUN.md within limits | M | surface | |
| R1.18 | 2. Delivery and deployment | Python is not required in the implementation. | image builds and serves from RUN.md within limits | M | surface | |
| R1.19 | 2. Delivery and deployment | TypeScript/JavaScript, Go, Rust, Java, Python and any other language are equally valid. | image builds and serves from RUN.md within limits | M | surface | |
| R1.20 | 2. Delivery and deployment | The submitted `Dockerfile` is built and started, and only its HTTP behavior is exercised; it does not import or execute the submission's source files on the host that runs it. | image builds and serves from RUN.md within limits | M | surface | |
| R1.21 | 2. Delivery and deployment | The image must run on its own with `-e PORT=<port>` and a port mapping. | image builds and serves from RUN.md within limits | M | surface | |
| R1.22 | 2. Delivery and deployment | All runtime dependencies, initialization and seed data must work within that single container. | image builds and serves from RUN.md within limits | M | surface | |
| R1.23 | 2. Delivery and deployment | Compose configuration is not used to start the service. | image builds and serves from RUN.md within limits | M | surface | |
| R1.24 | Web access | Two providers are available: | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.25 | Web access | `nimble` and `tavily`. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.26 | Web access | Nimble is the default provider: every service must be able to research companies using Nimble alone. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.27 | Web access | Tavily is optional: a service may use it beside Nimble, and its absence must not prevent research while Nimble answers. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.28 | Web access | The live submission and optional live judging provide a working Nimble key only. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.29 | Web access | The service reaches the providers only through WebRouter, the Python package `webrouter` (module `web_router`). | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.30 | Web access | The service may be written in any language, but every request to a provider goes through `web_router`: called in-process, or from a Python helper process that the service runs inside its own container. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.31 | Web access | The stage folder's dependency manifest lists `webrouter>=0.12.0`. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.32 | Web access | Calling a provider's API by any other route is not permitted. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.33 | Web access | Install it and the provider SDK dependencies from PyPI, including in the service's Docker build: | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.34 | Web access | The deployment provides these environment variables: | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.35 | Web access | Variable ∣ Meaning | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.36 | Web access | `PORT` ∣ The port to listen on (§3.1) | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.37 | Web access | `NIMBLE_API_KEY` ∣ Credential for the `nimble` provider | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.38 | Web access | `NIMBLE_BASE_URL` ∣ Base URL of the `nimble` provider endpoint | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.39 | Web access | `TAVILY_API_KEY` ∣ Credential for the `tavily` provider | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.40 | Web access | `TAVILY_BASE_URL` ∣ Base URL of the `tavily` provider endpoint | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.41 | Web access | Keys are opaque non-empty strings. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.42 | Web access | WebRouter's `nimble` provider reads `NIMBLE_API_KEY` and `NIMBLE_BASE_URL` from the environment, and its `tavily` provider reads `TAVILY_API_KEY`. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.43 | Web access | A service that uses Tavily passes its base URL to WebRouter in `provider_config`: | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.44 | Resource limits | The service must operate within these limits: | image builds and serves from RUN.md within limits | M | surface | |
| R1.45 | Resource limits | Limit ∣ Value | image builds and serves from RUN.md within limits | M | surface | |
| R1.46 | Resource limits | CPU ∣ 2 vCPU | image builds and serves from RUN.md within limits | M | surface | |
| R1.47 | Resource limits | Memory ∣ 3 GiB | image builds and serves from RUN.md within limits | M | surface | |
| R1.48 | Resource limits | Start to first healthy response ∣ 60 s | image builds and serves from RUN.md within limits | M | surface | |
| R1.49 | Resource limits | Concurrent requests ∣ up to 50 in flight | image builds and serves from RUN.md within limits | M | surface | |
| R1.50 | Resource limits | Per-request timeout ∣ 5 s (10 s for `POST /_test/reset`) | image builds and serves from RUN.md within limits | M | surface | |
| R1.51 | Resource limits | Outbound network ∣ available during `docker build`; at run time, **only the provider endpoints this specification lists** | image builds and serves from RUN.md within limits | M | surface | |
| R1.52 | Resource limits | Disk ∣ ephemeral; state need not survive a container restart | image builds and serves from RUN.md within limits | M | surface | |
| R1.53 | Resource limits | Runtime assets and dependencies must be included in the image. | image builds and serves from RUN.md within limits | M | surface | |
| R1.54 | Resource limits | This includes fonts, scripts and stylesheets; external services other than the provider endpoints this specification lists are unavailable at runtime. | image builds and serves from RUN.md within limits | M | surface | |
| R1.55 | 3.1 Listening | Listen on `0.0.0.0` using the `PORT` environment variable, default `8080`. | black-box request with the stated status, code and body | M | surface | |
| R1.56 | 3.2 Health | Return 200 once the service and its data store can serve requests, within 60 seconds of container start. | black-box request with the stated status, code and body | M | surface | |
| R1.57 | 3.2 Health | Non-200 responses are permitted before the service is ready. | black-box request with the stated status, code and body | M | surface | |
| R1.58 | 3.2 Health | `/health` makes no provider call. | black-box request with the stated status, code and body | M | surface | |
| R1.59 | 3.3 Reset and seed | Replace all service state with the fixture in the request body (§4). | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.60 | 3.3 Reset and seed | When reset returns 204, subsequent requests must see only that fixture: no users other than the seeded ones, no dossiers and no stored idempotent responses. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.61 | 3.3 Reset and seed | Repeated resets are supported. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.62 | 3.3 Reset and seed | A build still running when reset is called must not change the state that follows the reset. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.63 | 3.3 Reset and seed | This control endpoint must be enabled in the delivered image and requires no authentication. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.64 | 3.4 Clock | The service keeps a clock that only reset and `POST /_test/clock` move. | black-box request with the stated status, code and body | M | surface | |
| R1.65 | 3.4 Clock | Every timestamp the service records or returns is read from this clock. | black-box request with the stated status, code and body | M | surface | |
| R1.66 | 3.4 Clock | Reset sets the clock to the fixture's `now`. | black-box request with the stated status, code and body | M | surface | |
| R1.67 | 3.4 Clock | Before the first reset the clock follows the system time. | black-box request with the stated status, code and body | M | surface | |
| R1.68 | 3.4 Clock | The clock stands still between calls: two requests with no clock call between them read the same time. | black-box request with the stated status, code and body | M | surface | |
| R1.69 | 3.4 Clock | `now` is an RFC 3339 timestamp with an explicit offset. | black-box request with the stated status, code and body | M | surface | |
| R1.70 | 3.4 Clock | A `now` earlier than the clock's current time is 422 `validation_failed` and changes nothing. | black-box request with the stated status, code and body | M | surface | |
| R1.71 | 3.4 Clock | `POST /_test/clock` requires no authentication. | black-box request with the stated status, code and body | M | surface | |
| R1.72 | 3.5 Conventions | Requests and responses are `application/json; charset=utf-8`. | black-box request with the stated status, code and body | M | surface | |
| R1.73 | 3.5 Conventions | Timestamps in responses are RFC 3339 with an explicit offset, e.g. | black-box request with the stated status, code and body | M | surface | |
| R1.74 | 3.5 Conventions | `2026-09-24T19:00:00+02:00`. | black-box request with the stated status, code and body | M | surface | |
| R1.75 | 3.5 Conventions | Unknown fields in a request body are ignored, never an error. | black-box request with the stated status, code and body | M | surface | |
| R1.76 | 3.5 Conventions | Unknown query parameters are ignored. | black-box request with the stated status, code and body | M | surface | |
| R1.77 | 3.5 Conventions | IDs are opaque strings of at most 64 characters. | black-box request with the stated status, code and body | M | surface | |
| R1.78 | 3.5 Conventions | Their format is yours. | black-box request with the stated status, code and body | M | surface | |
| R1.79 | Users | Users sign up and log in (§6). | black-box request with the stated status, code and body | M | surface | |
| R1.80 | Users | Every authenticated user sees the same dossiers. | black-box request with the stated status, code and body | M | surface | |
| R1.81 | Domains | A company is identified by its domain. | black-box request with the stated status, code and body | M | surface | |
| R1.82 | Domains | Every domain the API takes, in a body or a path, is first **normalised**: surrounding whitespace removed, lowercased, one trailing `.` removed, and one leading `www.` removed. | black-box request with the stated status, code and body | M | surface | |
| R1.83 | Domains | The normalised domain must then be a valid host name: two or more labels separated by `.`, each label 1 to 63 characters of `a-z`, `0-9` and `-`, not starting or ending with `-`, and 253 characters or fewer in total. | black-box request with the stated status, code and body | M | surface | |
| R1.84 | Domains | Anything else, including a URL with a scheme or a path, is 422 `validation_failed`. | black-box request with the stated status, code and body | M | surface | |
| R1.85 | Domains | `Acme-Robotics.TEST.`, `www.acme-robotics.test` and `acme-robotics.test` name the same company and the same dossier. | black-box request with the stated status, code and body | M | surface | |
| R1.86 | Domains | Responses always carry the normalised domain. | black-box request with the stated status, code and body | M | surface | |
| R1.87 | Fields | A dossier has exactly these six fields: | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.88 | Fields | Field ∣ Value | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.89 | Fields | `legal_name` ∣ String: the company's registered name, e.g. `Acme Robotics, Inc.` | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.90 | Fields | `hq_city` ∣ String: the city of the company's headquarters, without region or country, e.g. `Lisbon` | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.91 | Fields | `ceo` ∣ String: the full name of the company's chief executive, e.g. `Dana Ruiz` | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.92 | Fields | `founded_year` ∣ Integer: the year the company was founded, e.g. `2014` | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.93 | Fields | `headcount_range` ∣ String: one of `1-10`, `11-50`, `51-200`, `201-500`, `501-1000`, `1001-5000`, `5001-10000`, `10001+` | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.94 | Fields | `funding_total` ∣ Integer: total equity funding raised, in whole US dollars, e.g. `12000000` | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.95 | Fields | A string value is written as the supporting excerpt writes it, without surrounding whitespace. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.96 | Fields | A headcount the web states as a number, or as a range that fits inside one of the ranges above, has the range that contains it as its value. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.97 | Fields | Each field in a response has this shape: | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.98 | Fields | `status` is `known` when `value` is not null, and `unknown` when it is. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.99 | Fields | A `known` field has one or more citations. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.100 | Fields | An `unknown` field has `"value": null` and `"citations": []`. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.101 | Fields | `url` is the URL of the page the excerpt was served for, `provider` is `nimble` or `tavily`, the provider that served it. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.102 | Evidence and support | The **evidence** for a company is every page that some search, through any provider and for any query naming the company (as in Appendix A.2), returns, with its full text, and every claim that a `nimble` research run for the company asking for all six fields answers with. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.103 | Evidence and support | Of the searches that a provider answers without an error, every build makes exactly one whose query is exactly the company's normalised domain, through a provider of its choice; its other such searches use other queries. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.104 | Evidence and support | A search that a provider answers with an error does not count. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.105 | Evidence and support | The pages whose text a build obtains from providers are the pages it **gathers**. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.106 | Evidence and support | A **citation** is an excerpt of text a provider served for the page at `url`: | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.107 | Evidence and support | The excerpt is copied character for character from that served text, except that any run of whitespace may be written as a single space. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.108 | Evidence and support | It is 1 to 500 characters long. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.109 | Evidence and support | It is taken from the page's prose (below), not from its header. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.110 | Evidence and support | An excerpt **supports** a value when, read on its own, it states that value for that field of this company, as Appendix A defines. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.111 | Evidence and support | The excerpt may write the value differently from the API: | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.112 | Evidence and support | `Acme Robotics has raised $12M.` and `Acme Robotics has raised 12 million dollars.` both support a `funding_total` of `12000000`, and `Acme Robotics employs about 120 people.` supports a `headcount_range` of `51-200`. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.113 | Evidence and support | A research answer carries a claimed value for a field and a citation for the claim. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.114 | Evidence and support | The claim is asserted only when its citation supports it. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.115 | Evidence and support | A field is `unknown` when no evidence supports a value for it, even when a research answer claims one. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.116 | Evidence and support | When the evidence supports more than one value for a field, the field holds one of them and cites only excerpts that support that value. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.117 | Pages | Every page has a URL, a title and a text. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.118 | Pages | A text may begin with **header lines**, each of the form `Name: value`, where the name is a capitalised word or several joined by `-`. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.119 | Pages | The header ends at the first empty line; everything after it is the page's **prose**. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.120 | Pages | A text whose first line is not a header line has no header and is all prose. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.121 | Pages | The header line `Facts:` carries a JSON object on the same line. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.122 | Pages | Its keys are field names from the table above, and its values are what the page states for those fields, in any format. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.123 | Pages | It is informative only: citations come from the prose, and whether an excerpt supports a value is decided by Appendix A alone. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.124 | Pages | The service may ignore other header lines. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.125 | Fixture format | `now` is required and sets the clock (§3.4). | black-box request with the stated status, code and body | M | surface | |
| R1.126 | Fixture format | Seeded users must be able to log in with the given password immediately. | black-box request with the stated status, code and body | M | surface | |
| R1.127 | Fixture format | A fixture with two users sharing an email is a reset error: 422 `validation_failed`, changing nothing. | black-box request with the stated status, code and body | M | surface | |
| R1.128 | 5. Errors | Every 4xx and 5xx response carries this body: | black-box request with the stated status, code and body | M | surface | |
| R1.129 | 5. Errors | Use the specified HTTP status and `code`. | black-box request with the stated status, code and body | M | surface | |
| R1.130 | 5. Errors | The human-readable `message` may use any wording. | black-box request with the stated status, code and body | M | surface | |
| R1.131 | 5. Errors | Endpoint-specific errors are listed with each endpoint. | black-box request with the stated status, code and body | M | surface | |
| R1.132 | 5. Errors | Status ∣ `code` ∣ When | black-box request with the stated status, code and body | M | surface | |
| R1.133 | 5. Errors | 400 ∣ `malformed_request` ∣ Unparseable body, or a field of the wrong JSON type | black-box request with the stated status, code and body | M | surface | |
| R1.134 | 5. Errors | 400 ∣ `missing_idempotency_key` ∣ Required `Idempotency-Key` header absent or empty | black-box request with the stated status, code and body | M | surface | |
| R1.135 | 5. Errors | 401 ∣ `unauthenticated` ∣ Missing, malformed or unknown bearer token | black-box request with the stated status, code and body | M | surface | |
| R1.136 | 5. Errors | 404 ∣ `not_found` ∣ No such resource, or not visible to this caller | black-box request with the stated status, code and body | M | surface | |
| R1.137 | 5. Errors | 409 ∣ `idempotency_key_reuse` ∣ Key already used by this caller with a different request body | black-box request with the stated status, code and body | M | surface | |
| R1.138 | 5. Errors | 422 ∣ `validation_failed` ∣ A required field or query parameter is missing, or a stated rule is violated with no more specific code | black-box request with the stated status, code and body | M | surface | |
| R1.139 | 5. Errors | A field of the correct JSON type with an invalid format or out-of-range value gives 422 `validation_failed`, unless an endpoint specifies a different error. | black-box request with the stated status, code and body | M | surface | |
| R1.140 | 5. Errors | In addition: | black-box request with the stated status, code and body | M | surface | |
| R1.141 | 5. Errors | An integer-valued **query parameter** is written as plain decimal digits: | black-box request with the stated status, code and body | M | surface | |
| R1.142 | 5. Errors | `1e9`, `4.0` and `+4` are 422 `validation_failed` whatever their numeric value. | black-box request with the stated status, code and body | M | surface | |
| R1.143 | 5. Errors | Reserve 400 `malformed_request` for a body that does not parse or a field of the wrong type. | black-box request with the stated status, code and body | M | surface | |
| R1.144 | 5. Errors | Shared ranges, enforced on every endpoint that takes them: | black-box request with the stated status, code and body | M | surface | |
| R1.145 | 5. Errors | Field ∣ Valid ∣ Otherwise | black-box request with the stated status, code and body | M | surface | |
| R1.146 | 5. Errors | `Idempotency-Key` ∣ 1 to 255 characters ∣ 422 `validation_failed` | black-box request with the stated status, code and body | M | surface | |
| R1.147 | 5. Errors | `limit` ∣ integer 1 to 200 ∣ 422 `validation_failed` | black-box request with the stated status, code and body | M | surface | |
| R1.148 | 5. Errors | `offset` ∣ integer 0 or more ∣ 422 `validation_failed` | black-box request with the stated status, code and body | M | surface | |
| R1.149 | 5. Errors | Requests must not produce 5xx responses, including under concurrent load and when a provider endpoint answers with an error. | black-box request with the stated status, code and body | M | surface | |
| R1.150 | 6. Authentication | Authentication supports signup and login. | black-box request with the stated status, code and body | M | surface | |
| R1.151 | 6. Authentication | Email verification, password reset, refresh tokens and role-management endpoints are out of scope. | black-box request with the stated status, code and body | M | surface | |
| R1.152 | 6. Authentication | Case ∣ Response | black-box request with the stated status, code and body | M | surface | |
| R1.153 | 6. Authentication | Email already registered ∣ 409 `email_taken` | black-box request with the stated status, code and body | M | surface | |
| R1.154 | 6. Authentication | Password shorter than 8 characters ∣ 422 `validation_failed` | black-box request with the stated status, code and body | M | surface | |
| R1.155 | 6. Authentication | `email` not of the form `local@domain` ∣ 422 `validation_failed` | black-box request with the stated status, code and body | M | surface | |
| R1.156 | 6. Authentication | `display_name` empty or longer than 100 characters ∣ 422 `validation_failed` | black-box request with the stated status, code and body | M | surface | |
| R1.157 | 6. Authentication | Wrong password or unknown email on login ∣ 401 `unauthenticated` | black-box request with the stated status, code and body | M | surface | |
| R1.158 | 6. Authentication | For a user seeded by the fixture (§3.3), `user_id` is that user's `id` in the fixture. | black-box request with the stated status, code and body | M | surface | |
| R1.159 | 6. Authentication | Every other endpoint requires a bearer token, except `/health`, the `/_test/*` endpoints and the two above. | black-box request with the stated status, code and body | M | surface | |
| R1.160 | 6. Authentication | A request to such an endpoint that lacks a valid token is 401 `unauthenticated`, even when it also lacks a required `Idempotency-Key`. | black-box request with the stated status, code and body | M | surface | |
| R1.161 | 6. Authentication | Tokens do not expire. | black-box request with the stated status, code and body | M | surface | |
| R1.162 | 6. Authentication | An account may have multiple valid tokens and concurrent sessions. | black-box request with the stated status, code and body | M | surface | |
| R1.163 | 6. Authentication | Passwords must be stored using a password-hashing function such as bcrypt, scrypt or Argon2, or an equivalent. | black-box request with the stated status, code and body | M | surface | |
| R1.164 | 6. Authentication | Plaintext password storage is not permitted. | black-box request with the stated status, code and body | M | surface | |
| R1.165 | 7. Idempotency | Two write paths require an idempotency key (§8): **`POST /dossiers`** and **`POST /dossiers/{domain}/refresh`**. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.166 | 7. Idempotency | Everything below applies to each of them independently. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.167 | 7. Idempotency | The key is scoped to **the authenticated user**. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.168 | 7. Idempotency | Two different users may use the same key string with no interaction between them. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.169 | 7. Idempotency | A replay means the same user sending the **same method, the same path and the same body**. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.170 | 7. Idempotency | The same key with the same body on a different path is a different request, not a replay, and must succeed normally. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.171 | 7. Idempotency | `Acme-Robotics.test` and `acme-robotics.test` in a path or body are different requests for this rule, though they name the same dossier. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.172 | 7. Idempotency | Situation ∣ Response | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.173 | 7. Idempotency | Header absent or empty ∣ 400 `missing_idempotency_key` | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.174 | 7. Idempotency | First use of the key ∣ The normal response (§8) | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.175 | 7. Idempotency | Replay: same key, same body ∣ **200**, body identical to the original response as a JSON value | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.176 | 7. Idempotency | Same key, different body ∣ 409 `idempotency_key_reuse` | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.177 | 7. Idempotency | Key reused after the original request failed with 4xx ∣ Treated as a first use | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.178 | 7. Idempotency | "Same body" means the same JSON value after parsing — key order and whitespace do not matter. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.179 | 7. Idempotency | Unknown fields are ignored (§3.5) and play no part in this comparison: a body that differs from the first only in unknown fields is the same body, so the request is a replay. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.180 | 7. Idempotency | `POST /dossiers/{domain}/refresh` takes no body; any body sent to it is ignored and plays no part in deciding a replay. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.181 | 7. Idempotency | For concurrent identical requests with an unused key, exactly one returns the normal response. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.182 | 7. Idempotency | The others return 200 with the same body. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.183 | 7. Idempotency | The operation takes effect only once. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.184 | 7. Idempotency | A successful replay returns the original response, even after the dossier has changed. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.185 | 7. Idempotency | It starts no build and makes no provider call. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.186 | 7. Idempotency | After the body has parsed as a JSON object and the caller is authenticated, an already claimed key is resolved before field validation. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.187 | 7. Idempotency | Thus changing a successful request to an invalid body with the same key still returns `409 idempotency_key_reuse`. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.188 | Builds | A **build** researches one dossier: it calls the providers, decides each field, and replaces the dossier's fields with the result when it completes. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.189 | Builds | A dossier's first build starts with `POST /dossiers`, and every later one with `POST /dossiers/{domain}/refresh`. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.190 | Builds | A build's **time** is the clock's time when the request that started it was received. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.191 | Builds | A dossier has at most one build running at a time. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.192 | Builds | A build ends in `ready` when it completed, or `failed` when none of its provider calls succeeded. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.193 | Builds | A failed build leaves the fields as they were. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.194 | Builds | When a build completes `ready`, each field is `known` exactly when the evidence (§4) supports a value for it. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.195 | Builds | A build whose provider calls each answer within one second ends within 10 seconds of the request that started it. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.196 | Builds | That bound is not a deadline for slower providers. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.197 | Builds | Against the live providers (`NIMBLE_BASE_URL` unset, or its host `sdk.nimbleway.com`), where a Nimble search can take over ten seconds and a research run about a minute, a build does not give up on a call that has been waiting less than 30 seconds, nor stop gathering because of the time it has run in its first 120 seconds. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.198 | Builds | It still ends `ready` or `failed` within 300 seconds. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.199 | Builds | Reading a dossier, listing dossiers and every other request except `POST /dossiers` and `POST /dossiers/{domain}/refresh` make no provider call. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.200 | `POST /dossiers` | **An idempotent write path.** `Idempotency-Key` is required; see §7. | black-box request with the stated status, code and body | M | surface | |
| R1.201 | `POST /dossiers` | When no dossier exists for the domain, the service creates one, starts its first build and returns 202. | black-box request with the stated status, code and body | M | surface | |
| R1.202 | `POST /dossiers` | When a dossier already exists for the domain, the service starts no build and returns **200** with that dossier's `dossier_id`, `domain` and current `state`. | black-box request with the stated status, code and body | M | surface | |
| R1.203 | `POST /dossiers` | Concurrent requests for the same domain create one dossier and start one build, whatever their keys. | black-box request with the stated status, code and body | M | surface | |
| R1.204 | `POST /dossiers` | Case ∣ Response | black-box request with the stated status, code and body | M | surface | |
| R1.205 | `POST /dossiers` | `domain` missing ∣ 422 `validation_failed` | black-box request with the stated status, code and body | M | surface | |
| R1.206 | `POST /dossiers` | `domain` invalid after normalisation (§4) ∣ 422 `validation_failed` | black-box request with the stated status, code and body | M | surface | |
| R1.207 | `GET /dossiers/{domain}` | `state` is `building` while a build runs, otherwise the outcome of the latest build, `ready` or `failed`. | black-box request with the stated status, code and body | M | surface | |
| R1.208 | `GET /dossiers/{domain}` | `fields` always holds all six fields. | black-box request with the stated status, code and body | M | surface | |
| R1.209 | `GET /dossiers/{domain}` | Before the first build completes `ready`, every field is `unknown`. | black-box request with the stated status, code and body | M | surface | |
| R1.210 | `GET /dossiers/{domain}` | While a later build runs, `fields` are those of the last build that completed `ready`. | black-box request with the stated status, code and body | M | surface | |
| R1.211 | `GET /dossiers/{domain}` | `researched_at` is the time of the last build that completed `ready`, or null. | black-box request with the stated status, code and body | M | surface | |
| R1.212 | `GET /dossiers/{domain}` | `spent_units` is the total cost (§9) of every provider call made for this dossier, by every build, since it was created. | black-box request with the stated status, code and body | M | surface | |
| R1.213 | `GET /dossiers/{domain}` | The domain in the path is normalised (§4). | black-box request with the stated status, code and body | M | surface | |
| R1.214 | `GET /dossiers/{domain}` | No dossier for it is 404 `not_found`. | black-box request with the stated status, code and body | M | surface | |
| R1.215 | `POST /dossiers/{domain}/refresh` | **An idempotent write path.** `Idempotency-Key` is required; see §7. | black-box request with the stated status, code and body | M | surface | |
| R1.216 | `POST /dossiers/{domain}/refresh` | No body. | black-box request with the stated status, code and body | M | surface | |
| R1.217 | `POST /dossiers/{domain}/refresh` | Starts a new build of the dossier and returns 202 with `{ "dossier_id", "domain", "state": | black-box request with the stated status, code and body | M | surface | |
| R1.218 | `POST /dossiers/{domain}/refresh` | "building" }`. | black-box request with the stated status, code and body | M | surface | |
| R1.219 | `POST /dossiers/{domain}/refresh` | A refresh received while a build of the dossier is running starts no second build and returns 202 with the same body. | black-box request with the stated status, code and body | M | surface | |
| R1.220 | `POST /dossiers/{domain}/refresh` | A refresh researches again: its build makes provider calls whether or not anything has changed since the last build, and its spending counts in `spent_units`. | black-box request with the stated status, code and body | M | surface | |
| R1.221 | `POST /dossiers/{domain}/refresh` | Case ∣ Response | black-box request with the stated status, code and body | M | surface | |
| R1.222 | `POST /dossiers/{domain}/refresh` | No dossier for the domain ∣ 404 `not_found` | black-box request with the stated status, code and body | M | surface | |
| R1.223 | `GET /dossiers` | `legal_name` is the value of the dossier's `legal_name` field, or null. | black-box request with the stated status, code and body | M | surface | |
| R1.224 | `GET /dossiers` | `q` is optional. | black-box request with the stated status, code and body | M | surface | |
| R1.225 | `GET /dossiers` | When present, only dossiers whose domain or `legal_name` contains `q`, compared case-insensitively, are listed. | black-box request with the stated status, code and body | M | surface | |
| R1.226 | `GET /dossiers` | An empty `q` lists every dossier. | black-box request with the stated status, code and body | M | surface | |
| R1.227 | `GET /dossiers` | Dossiers are ordered by domain ascending. | black-box request with the stated status, code and body | M | surface | |
| R1.228 | `GET /dossiers` | `limit` defaults to 50, range 1 to 200. | black-box request with the stated status, code and body | M | surface | |
| R1.229 | `GET /dossiers` | `offset` defaults to 0. | black-box request with the stated status, code and body | M | surface | |
| R1.230 | `GET /dossiers` | `has_more` is true when items exist beyond the last one returned. | black-box request with the stated status, code and body | M | surface | |
| R1.231 | 9. Providers and cost | Each provider call has a cost in **units**: | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.232 | 9. Providers and cost | Call ∣ Cost | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.233 | 9. Providers and cost | Search through `nimble`, depth `lite` (title, URL and snippet) ∣ 1 | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.234 | 9. Providers and cost | Search through `nimble`, depth `fast` (a truncated page body) ∣ 5 | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.235 | 9. Providers and cost | Search through `nimble`, depth `deep` (the full page) ∣ 15 | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.236 | 9. Providers and cost | Search through `tavily`, depth `lite` (title, URL and snippet) ∣ 8 | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.237 | 9. Providers and cost | Search through `tavily`, depth `fast` (title, URL and a longer snippet) ∣ 16 | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.238 | 9. Providers and cost | Search through `tavily`, depth `deep` (the full page) ∣ 16 | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.239 | 9. Providers and cost | Extract through `nimble` ∣ 1 per URL requested, including a URL for which no page is returned | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.240 | 9. Providers and cost | Extract through `tavily` ∣ 2 per URL requested, including a URL for which no page is returned | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.241 | 9. Providers and cost | Research run through `nimble` ∣ 25 when the run is started; checking on or collecting a run costs nothing | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.242 | 9. Providers and cost | A search's depth is WebRouter's `search_depth`. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.243 | 9. Providers and cost | A search returns at most 10 results, whatever number it asks for. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.244 | 9. Providers and cost | A call that a provider refuses with an error status costs nothing. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.245 | 9. Providers and cost | A call whose answer does not arrive, because it times out or its connection fails, costs its units as in the table, whether or not the provider received it. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.246 | 9. Providers and cost | An extract that the provider answers with no page for the URL is not refused: it costs its units, as in the table, whatever status says so. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.247 | 9. Providers and cost | An extract through `nimble` does not set `render`. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.248 | 9. Providers and cost | A build stops making provider calls before its spending would exceed 80 units, and completes with the pages and research claims it has obtained. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.249 | 9. Providers and cost | A research request names the company by its domain in its query, and names the fields it asks for by the field names in §4, as the property names of its output schema. | black-box build against a fake provider; fields, citations, spent_units and call log compared | H | core | |
| R1.250 | 10. Export and import | The service must support `GET /_test/export` and `POST /_test/import`. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.251 | 10. Export and import | Like reset, these are unauthenticated control endpoints. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.252 | 10. Export and import | Exports may contain credentials and session tokens; handle them as private artifacts. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.253 | 10. Export and import | Return 200 from export with a JSON object containing `track: | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.254 | 10. Export and import | "dossier"`, `format_version: 1` and `state` (an implementation-defined JSON object). | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.255 | 10. Export and import | The state format is opaque to the caller and must be accepted unchanged by import. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.256 | 10. Export and import | Import takes that entire object and atomically replaces the service's state, returning | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.257 | 10. Export and import | It must accept an unchanged export produced by this service. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.258 | 10. Export and import | No dependency on the source process, files, volume, port or network address is allowed. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.259 | 10. Export and import | Import is replacement, not merge; repeating it restores the exported state without duplicating anything. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.260 | 10. Export and import | Invalid JSON follows §5; missing fields, wrong track/version or an invalid state give 422 `validation_failed` without changing the destination. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.261 | 10. Export and import | These control calls have a 10-second timeout. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.262 | 10. Export and import | Export is an atomic, read-only snapshot; subsequent source writes do not change it. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.263 | 10. Export and import | Preserve accounts and hashed-password login, existing bearer tokens, dossiers with their ids, states, fields, citations, `researched_at` and `spent_units`, all completed idempotent request bodies and original responses. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.264 | 10. Export and import | Identities and timestamps must not be regenerated. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.265 | 10. Export and import | Import makes no provider call: imported dossiers are not researched again, and their citations remain citations served to this service. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.266 | 10. Export and import | Failed request keys remain reusable. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.267 | 10. Export and import | Existing tokens and retries must remain valid after import; replacing the state with a fresh fixture does not satisfy this requirement. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.268 | 10. Export and import | Import removes all previous destination data and credentials. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.269 | 10. Export and import | Reset clears all state, including imported state. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.270 | 10. Export and import | Export and import do not change the clock. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.271 | 10. Export and import | State need not survive an abrupt container restart. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.272 | 10. Export and import | An export taken while a build is running holds the dossier as it was before that build; after import, that dossier is in the state of its last completed build, or `failed` with every field `unknown` when no build had completed. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.273 | 11. Concurrency | Concurrent requests must produce the same results as executing them one at a time in some order. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.274 | 11. Concurrency | The requirements above hold at every read. | black-box reset/import/replay/burst sequence, states compared | H | core | |
| R1.275 | Appendix A. When an excerpt supports a value | This appendix is the whole definition of "supports" used in §4. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.276 | Appendix A. When an excerpt supports a value | The service decides support by these rules alone. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.277 | A.1 Sentences | A page's prose is split into lines at each line break, and each line into sentences. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.278 | A.1 Sentences | A sentence ends after a `.`, `!` or `?`, together with any `"`, `”`, `’` or `)` directly after it, when whitespace follows. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.279 | A.1 Sentences | A `.` that ends one of the legal-form suffixes in A.4, written as a whole word, does not end a sentence. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.280 | A.1 Sentences | Each sentence is taken without its surrounding whitespace; empty sentences are dropped. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.281 | A.1 Sentences | An excerpt is a **single sentence** when, with every run of whitespace written as one space, this rule splits it into exactly one sentence. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.282 | A.2 The rule | An excerpt supports the value V for the field F of a company exactly when all of these hold: | oracle comparison of support decisions on generated texts | H | surface | |
| R1.283 | A.2 The rule | It is a single sentence (A.1). | oracle comparison of support decisions on generated texts | H | surface | |
| R1.284 | A.2 The rule | It names the company: it contains the company's normalised domain, or the company's name. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.285 | A.2 The rule | The company's name is the first label of its domain with each `-` read as a space: | oracle comparison of support decisions on generated texts | H | surface | |
| R1.286 | A.2 The rule | `acme-robotics.test` is named by `Acme Robotics`. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.287 | A.2 The rule | It contains a statement phrase for F (A.3). | oracle comparison of support decisions on generated texts | H | surface | |
| R1.288 | A.2 The rule | It contains none of the negating phrases (A.3). | oracle comparison of support decisions on generated texts | H | surface | |
| R1.289 | A.2 The rule | It contains at least one value in F's format (A.4), and every value in F's format that it contains normalises to V (A.5). | oracle comparison of support decisions on generated texts | H | surface | |
| R1.290 | A.2 The rule | The company's name, its domain and every phrase are matched without regard to case and as whole words: the characters directly before and after the match are not letters or digits. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.291 | A.2 The rule | Phrases with a space match one space. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.292 | A.2 The rule | For example, for `acme-robotics.test`: | oracle comparison of support decisions on generated texts | H | surface | |
| R1.293 | A.2 The rule | Excerpt ∣ Supports | oracle comparison of support decisions on generated texts | H | surface | |
| R1.294 | A.2 The rule | `Dana Ruiz has led Acme Robotics as chief executive since 2021.` ∣ `ceo` `Dana Ruiz` | oracle comparison of support decisions on generated texts | H | surface | |
| R1.295 | A.2 The rule | `Acme Robotics CEO: Sam Ortiz.` ∣ `ceo` `Sam Ortiz` | oracle comparison of support decisions on generated texts | H | surface | |
| R1.296 | A.2 The rule | `Acme Robotics was founded in 2014.` ∣ `founded_year` `2014` | oracle comparison of support decisions on generated texts | H | surface | |
| R1.297 | A.2 The rule | `Acme Robotics employs about 120 people.` ∣ `headcount_range` `51-200` | oracle comparison of support decisions on generated texts | H | surface | |
| R1.298 | A.2 The rule | `Acme Robotics is reportedly in talks to raise $40M.` ∣ nothing: a negating phrase | oracle comparison of support decisions on generated texts | H | surface | |
| R1.299 | A.2 The rule | `Acme Robotics opened a sales office in Porto.` ∣ nothing: no statement phrase for `hq_city` | oracle comparison of support decisions on generated texts | H | surface | |
| R1.300 | A.3 Phrases | Field ∣ Statement phrases | oracle comparison of support decisions on generated texts | H | surface | |
| R1.301 | A.3 Phrases | `legal_name` ∣ `legal name`, `registered name`, `registered as`, `registered company`, `legal entity`, `name of record` | oracle comparison of support decisions on generated texts | H | surface | |
| R1.302 | A.3 Phrases | `hq_city` ∣ `headquartered in`, `headquarters in`, `head office in`, `based in`, `registered office in`, `registered seat in` | oracle comparison of support decisions on generated texts | H | surface | |
| R1.303 | A.3 Phrases | `ceo` ∣ `chief executive officer`, `chief executive`, `CEO` | oracle comparison of support decisions on generated texts | H | surface | |
| R1.304 | A.3 Phrases | `founded_year` ∣ `founded`, `founding`, `established`, `incorporated` | oracle comparison of support decisions on generated texts | H | surface | |
| R1.305 | A.3 Phrases | `headcount_range` ∣ `employs`, `employees`, `staff`, `people`, `headcount`, `workforce` | oracle comparison of support decisions on generated texts | H | surface | |
| R1.306 | A.3 Phrases | `funding_total` ∣ `raised`, `funding`, `invested`, `investment` | oracle comparison of support decisions on generated texts | H | surface | |
| R1.307 | A.3 Phrases | The negating phrases are: | oracle comparison of support decisions on generated texts | H | surface | |
| R1.308 | A.3 Phrases | `in talks to`, `plans to`, `planning to`, `wants to`, `expects to`, `hopes to`, `aims to`, `seeking`, `could`, `would`, `might`, `reportedly`, `rumoured`, `former`, `formerly`, `will become`, `not`. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.309 | A.4 Value formats | A **capitalised word** is an uppercase letter followed by one or more lowercase letters, with no letter or digit directly before or after it. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.310 | A.4 Value formats | The letters may be of any alphabet: | oracle comparison of support decisions on generated texts | H | surface | |
| R1.311 | A.4 Value formats | `Zürich` and `Müller` are capitalised words. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.312 | A.4 Value formats | An **uppercase word** is two or more uppercase letters, with no letter or digit directly before or after it: | oracle comparison of support decisions on generated texts | H | surface | |
| R1.313 | A.4 Value formats | `AI`, `USA`. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.314 | A.4 Value formats | A **number** is written in digits, optionally with a `,` before each group of three digits and a decimal part after a `.`: | oracle comparison of support decisions on generated texts | H | surface | |
| R1.315 | A.4 Value formats | `120`, `1,200`, `12.5`, `12,000,000`. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.316 | A.4 Value formats | Digits directly next to a letter, or joined to other digits by `,` or `.` in any other way, are not a number. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.317 | A.4 Value formats | Field ∣ Format | oracle comparison of support decisions on generated texts | H | surface | |
| R1.318 | A.4 Value formats | `legal_name` ∣ The company's name or its domain (matched as in A.2), then zero or more capitalised or uppercase words each after one space, then an optional `,`, one space, and a legal-form suffix with no letter or digit directly after it. Where several such texts start at the same place, the shortest counts | oracle comparison of support decisions on generated texts | H | surface | |
| R1.319 | A.4 Value formats | `hq_city` ∣ A place name directly after a statement phrase for `hq_city` and one space: the longest run of capitalised words joined by single spaces or by `-` that starts there, not part of a longer such run | oracle comparison of support decisions on generated texts | H | surface | |
| R1.320 | A.4 Value formats | `ceo` ∣ A person's name: a run of two or three capitalised words joined by single spaces that is not part of a longer such run. Occurrences of the company's name and of the statement phrases for `ceo` are first taken out of the sentence and separate the words around them | oracle comparison of support decisions on generated texts | H | surface | |
| R1.321 | A.4 Value formats | `founded_year` ∣ A number of exactly four digits, from 1800 to 2099, that is not part of an amount | oracle comparison of support decisions on generated texts | H | surface | |
| R1.322 | A.4 Value formats | `headcount_range` ∣ A number with no decimal part, 1 or more, that is not part of an amount. Words before it, such as `about` or `roughly`, do not change it. A stated range such as `51-200 employees` holds two numbers | oracle comparison of support decisions on generated texts | H | surface | |
| R1.323 | A.4 Value formats | `funding_total` ∣ An amount (below) | oracle comparison of support decisions on generated texts | H | surface | |
| R1.324 | A.4 Value formats | The legal-form suffixes, matched exactly as written here: | oracle comparison of support decisions on generated texts | H | surface | |
| R1.325 | A.4 Value formats | `Inc.`, `Corp.`, `LLC`, `LLP`, `L.P.`, `Ltd`, `Limited`, `Pty Ltd`, `plc`, `PLC`, `GmbH`, `AG`, `KG`, `SE`, `AS`, `A/S`, `ASA`, `AB`, `Oy`, `Oyj`, `B.V.`, `N.V.`, `S.A.`, `S.A.S.`, `S.L.`, `S.r.l.`, `S.p.A.`, `s.r.o.`, `a.s.`, `K.K.`. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.326 | A.4 Value formats | An **amount** is written in one of these forms, matched without regard to case, with no letter or digit directly before it or after it: | oracle comparison of support decisions on generated texts | H | surface | |
| R1.327 | A.4 Value formats | `$`, `US$` or `USD`, an optional space, a number, and optionally a scale: | oracle comparison of support decisions on generated texts | H | surface | |
| R1.328 | A.4 Value formats | `k`, `m`, `mn` or `bn` directly after the number, or one space and `thousand`, `million` or `billion`. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.329 | A.4 Value formats | Examples: | oracle comparison of support decisions on generated texts | H | surface | |
| R1.330 | A.4 Value formats | `$12M`, `$12.5 million`, `US$12 million`, `USD 12 million`, `$12m`, `$12,000,000`. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.331 | A.4 Value formats | A number, optionally one space and `thousand`, `million` or `billion`, then one space and `dollars` or `US dollars`. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.332 | A.4 Value formats | Examples: | oracle comparison of support decisions on generated texts | H | surface | |
| R1.333 | A.4 Value formats | `12 million dollars`, `12,000,000 US dollars`. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.334 | A.4 Value formats | Amounts in other currencies are not amounts. | oracle comparison of support decisions on generated texts | H | surface | |
| R1.335 | A.5 Normalisation | Field ∣ Normalised value | oracle comparison of support decisions on generated texts | H | surface | |
| R1.336 | A.5 Normalisation | `legal_name`, `hq_city`, `ceo` ∣ The text as the excerpt writes it | oracle comparison of support decisions on generated texts | H | surface | |
| R1.337 | A.5 Normalisation | `founded_year` ∣ The number as an integer | oracle comparison of support decisions on generated texts | H | surface | |
| R1.338 | A.5 Normalisation | `headcount_range` ∣ The range of §4 that contains the number | oracle comparison of support decisions on generated texts | H | surface | |
| R1.339 | A.5 Normalisation | `funding_total` ∣ The number times the scale (`k` and `thousand` 1,000; `m`, `mn` and `million` 1,000,000; `bn` and `billion` 1,000,000,000) in US dollars. An amount that does not come to a whole number of dollars is not a value | oracle comparison of support decisions on generated texts | H | surface | |
