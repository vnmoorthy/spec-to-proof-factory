# Stage 1 coverage (verifier)

Evidence keys: BB = blackbox.py test, EX = extra.py, OR = oracle fuzz (JS oracle vs support.py), LG = large.py,
H = harness run (checks/s1-*), ADV = adversary report (not rerun by me), CR = code reading only, NONE = no evidence.
Ids are the verifier's (factory/requirements-verifier-stage-1.md). Runs apply to the revision named in the verdict;
the final revision must be listed there.

| V ids | requirement | evidence |
|---|---|---|
| V1 V2 V34 V36 | citations served, supporting, verbatim | BB V58 V36 V35, OR, EX V34 (fake pages), ADV |
| V3 V70 V72 V74 | cap 80, costs, faults | BB V59 V70, EX V3_cap_under_drops, ADV (44 fault sequences on e94fe8a) |
| V4 V5 V6 V9 V10 | Docker, RUN.md, dependencies | H (image built and started); RUN.md command not executed verbatim by me: NONE |
| V7 V8 V71 V73 | Nimble alone, via WebRouter, no render, research shape | BB V58 (fake log), EX V4; Tavily optional path: ADV only |
| V11 | 2 CPU / 3 GiB, 50 in flight | 35647dd container: 50 builds 6.7 and 7.0 s; blackbox 32/33 then the failed case 3/3 (see verdict) |
| V12 | no run-time network beyond providers | H isolated |
| V13 V14 | port, health | BB V14, H |
| V15 V16 V79 | reset | BB V15 V16, EX V16b |
| V17 V18 V20 | clock, timestamps | BB V18, V58; system-time before first reset: CR |
| V19 V21 V22 | content type, unknown fields, ids | BB (every response), V45 |
| V23 | all users see the same dossiers | BB V45 (second user, dossier id) |
| V24-V26 | domains | BB V24, OR |
| V27-V30 V38 | field shapes | BB V58 V36; V38 (several values): NONE by me, ADV/unit tests |
| V31 V60 | recall over all pages | BB V31, EX V60, ADV (R1); known limit: pages beyond the plan's queries |
| V32 V33 | exact-domain search | BB V58 V64, EX V32 |
| V35 V81-V93 | Appendix A | OR (over 560,000 inputs, 0 divergences), BB V35 |
| V37 V39-V41 | unknown, headers, fixture | BB V35 V36 V40, OR |
| V42-V49 | errors, auth | BB |
| V50 | hashed passwords | BB V75 (no plaintext in export), CR (scrypt) |
| V51-V57 | idempotency | BB V45 V55 |
| V58 V59 V64-V69 | builds, refresh, list | BB |
| V61 | 10 s bound | EX V61 V11, ADV timing.py; host sleep made 14:15-14:49 results inconclusive |
| V62 | live waits 30 s / 120 s / 300 s | NONE by me (core unit test with a fake clock if present); no live call made |
| V63 | no provider calls on reads | BB V45 (log unchanged); list/get calls: CR |
| V75-V78 | export/import | BB V75 V78, LG (1 MiB page, 200 dossiers: export 0.31 s, import 0.57 s at 2ea4d92) |
| V80 | linearizable | BB V55 V64, EX V80 (spent monotonic); general: NONE |
