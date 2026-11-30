# Final report (stages 1 and 2)

| Stage | Outcome | Frozen revision | Final check | Measured time |
|---|---|---|---|---|
| 1 | frozen, tag stage-1-final | 2184e339224fc2060f7d8369a4303ce1a1d00279 | harness isolated, 122 passed (checks/s1-05-final-2184e33) | 13:36 to 15:14 |
| 2 | frozen, tag stage-2-final | 32f5e758c027ece8c59f4c363677b10376130cf7 | harness isolated, stage 1 122 + stage 2 12 passed (checks/s2-04-final-32f5e75) | 15:14 to 15:42 |
| 3, 4 | not opened: under 20 minutes remained after the stage 2 freeze, too little to build and freeze a new stage | - | - | - |

## Open limits (not met or not evidenced)
- Stage 1: W5-1 (Tavily configured and both extract providers failing), recall beyond the plan's queries (R1), live-provider waits by unit test only, 50-build 10 s bound thin on a loaded host.
- Stage 2: RUL-26 (all rendered extracts refused: every field unknown; about 14 rendered pages per build), R2 recall, 429 and Tavily in stage 2 browser-unseen; screens tested by surface's own browser run (88 checks, axe 0 violations, stub builder), not repeated by the verifier; the CSP change in dfc172a is a hardening removed for tooling, with no requirement behind it (verifier's reservation, filed as is).
- Not run: live providers, 2-CPU container for stage 2.
- Machine: a host sleep/starvation at 14:15-14:49 invalidated some timings; they were repeated where reported.

Rejections and their effects are in factory/verdict-log.md.
