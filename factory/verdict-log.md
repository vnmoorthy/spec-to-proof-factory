# Verdict log

| time | item | revision | verdict | reason | fixing revision | merge |
|---|---|---|---|---|---|---|

Process skips (time limit, dispatch rule): ledger acceptance criteria are per section group rather than per sentence; the `band task` board command was denied by this runtime's permissions, so the board is the room plan / board.md.
| 13:50 | W2 support | 1ff4cf4d55ea3567192da544fb53e483cf4e83fc | ACCEPT (A.1-A.5, D1 fixed); RUL-15 alignment pending | JS oracle 0 divergences over 500,000 inputs (seeds 1-4 at 857eab7, seed 11 at 1ff4cf4 with unspaced scale forms) | | |
| 13:46 | W2 decide | 857eab7 | REJECT D1 | claim asserted without regard to its own field/value (§4) | 1ff4cf4 | |
| 13:56 | W1 | e065f5d (merged a76bfd6) | REJECT D2, D3 | D2 §8: 10 s bound exceeded (10.5 s) with slow research + no-page extracts; D3 §4: exact-domain search not retried after 5 errors | | |
| 13:56 | W1+W2 | a76bfd6 | harness default mode 122 passed (checks/s1-01-merge-e065f5d-3e07385) | not isolated | | |
| 14:1x | W1 | 2ea4d92 | adversary A1 residual (11.86 s), T1 Tavily-only, R1 recall | fixes routed to core with wide plan | | |
| 14:14 | W4 | 57651d0 | adversary correction: plans.py measures found counts and units, not value correctness; plan ordering rests on those | | | |
| 14:55 | W1+W2 | 292e721ac472770232d1bd3d15430e2dc8422fe5 | W2, packaging ACCEPT; W1 D1, D2, D3 fixed; REJECT on T1 (Tavily path) pending W5 | isolated harness 122 passed (checks/s1-03-isolated-292e721); clean 2-CPU timing not evidenced | W5 | |
| 14:58 | W4 | 292e721 | no findings (timing 15/15 under 10 s, max 9.07; research, faults clean); T1, R1 open | W5 35647dd | 35647dd | |
| 15:22 | S1+S2 | cbc5176ac7899c638101e64220fc53cef6823958 | handed to verifier and adversary (native evidence by core: 88 unit tests, import round trip) | | | |
| 15:3x | S1+S2 | 202d20938841019fe97cc42f542ba5cc15e30fee | ACCEPT (harness stage 2 12/12 isolated; bb2 6/6; oracle fuzz 4,500 sets 0 divergences; D4 fixed) | known limits RUL-26; screens' quality via surface run | | |
| 15:36 | S2 | dfc172a | surface browser run 88/88, axe 0 violations (27 runs); two defects fixed (CSP blocked audit tools; uncertain element removed too early) | | dfc172a | |
| 15:43 | S1+S2 | 32f5e758c027ece8c59f4c363677b10376130cf7 | ACCEPT (isolated harness 122+12; bb2 6/6); reservation: CSP removal is a tooling hardening without requirement | tag stage-2-final | | |
