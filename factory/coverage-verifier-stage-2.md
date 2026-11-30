# Stage 2 coverage (verifier), final 32f5e75 (runs on 202d209 and 98a12fe named in the verdicts)

| requirement | evidence |
|---|---|
| Page kind, Published | fuzz_select.py (4,500 page sets vs JS oracle, 0 divergences), bb2 S2_candidates_vs_oracle |
| Candidates, selection, status, citations, selected, retrieved_at | fuzz_select + bb2 (through the service) |
| Page text = rendered Nimble extract | bb2 S2_renders_only; hidden-text difference: adversary only |
| Render cost 3, cap 80 | bb2 (spend equals fake log), extra V3 on 1e44c83 |
| 429: three in a row, 1 s rule, free | bb2 S2_429_three_in_a_row |
| 10 s bound with waits excluded | core/adversary reports; NONE by me on 202d209 |
| Research-cited pages read; unread claims give nothing (RUL-24) | stage-1 set V36 |
| Upgrade import (kinds, claims, running build, replay, tokens, re-import) | bb2 S2_upgrade on real stage-1-final exports; harness stage 2 |
| Negotiation | bb2 S2_negotiation |
| Screens and test ids | harness stage 2 (12 tests); surface's browser run; NONE by me |
| Product direction, 375 px, contrast, focus | surface browser run (88 checks, axe 27 runs, stub builder); NONE by me |
| Latest read wins, uncertain flows, polling | harness; NONE by me |
| kernel / browserbase | not used (optional) |
| Known limit: all renders refused or no page -> every field unknown | stage-1 set V60 (fails by RUL-20) |
