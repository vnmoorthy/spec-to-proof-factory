# The Spec-to-Proof Factory

Hidden checks decide the result, so the factory treats every sentence of the specification as unproven until the
band has its own evidence for it, and never lets the author of code decide that the code is right.

## Seats

| Seat | Harness and model | Owns |
|---|---|---|
| `lead` | Claude Code, claude-opus-5-5 (high) | requirements ledger, handoffs, rulings, merges, stage freezes. Writes no product code. |
| `core` | Claude Code, claude-sonnet-5-5 (high) | data model, concurrency, idempotency, the one gateway to external services, crash recovery |
| `surface` | Claude Code, claude-sonnet-5-5 (high) | the HTTP interface, authentication, and the screens |
| `verifier` | Claude Code, claude-opus-5-5 (high) | its own reading of the requirements, oracles, acceptance tests, the check lock, the veto |
| `adversary` | Claude Code, claude-opus-5-5 (high) | attacks: races, kills, provider faults, upgrades. Never fixes product code. |

The checking seats run a different model (Opus) from the seats that write code (Sonnet). Both are Claude models, so the
independence is in reading, role and model, not in vendor. The plan was Codex for both checkers: the available Codex account
rejected the planned model on its first turn, although the runtime's startup probe had passed. Two other models the account
lists were not tried.

## Stand it up
1. Create an empty result repository with one Git worktree and identity per seat: `new-run.sh <name>`.
2. Create five Band Desktop seats named exactly as above, with each `mandates/<seat>.md` as its instructions.
   Claude seats use the local login, Band's MCP server only, Auto permission mode, and no memory plugin, so no
   earlier memory enters the run. Full seat handles (`@owner/name`) are required: a bare `@name` reaches no one.
3. Check in a throwaway room that every seat answers a mention and that the verifier may run the harness.
4. Send one dispatch to `@lead` naming the specification files, the result repository and the harness command.
   Nothing else is typed until the final report.

## Design choices and why
- **Ledger before code.** Each normative sentence is quoted with an id and gets its own evidence column. The
  supplied checks cover only part of the specification, so they are a smoke test.
- **Independent second reading.** The verifier writes its own requirement list before reading the ledger. Every
  difference is settled by a recorded ruling, which is how a misread sentence gets caught.
- **One dispatch.** The dispatch was sent through the team's own Band account by the team's assistant, on the entrant's
  instruction, with the text prepared beforehand. Nothing else was typed in the room.
- **Owned files, one merger.** Each seat commits in its own worktree. Only `lead` changes `main`, with a merge commit.
- **One check lock.** One heavy run at a time: the machine has 8 GB of memory and parallel runs time out.
- **Accept only a named revision.** A verdict names the commit, the commands and their results.
- **Write-ahead reservations** for metered calls, so limits hold under crashes and concurrency.

## How it catches and recovers from bad work
Every entry below is in `factory/verdict-log.md`, with the revision it names. The important point is the order: at
14:02 the stage 1 candidate already passed **all 122 shipped checks, in isolated mode**. The band still refused to freeze it.

| Defect | Found by | What was wrong | Fixed in |
|---|---|---|---|
| D1 | verifier, with its own oracle | A research claim counted for fields other than its own | `1ff4cf4` |
| D2 | verifier | A build could take 10.5 s when research was slow and extracts returned no page; the bound is 10 s | `292e721` |
| D3 | verifier | The exact-domain search was not retried after repeated errors | `292e721` |
| A1 | adversary | A remaining timing path took 11.86 s | `292e721`, `35647dd` |
| T1 | adversary | With only Tavily answering, the service left pages unread | `35647dd` |

Each REJECT named a revision and the requirement it broke, returned to the owner through the room, and ended in a new
commit. The adversary also corrected its own report when it saw that a tool it wrote measured counts, not correctness,
and refused to let a timing run taken while the machine was stalled count either way.

## What we tried that failed
- **The machine slept.** The room went silent for about 34 minutes (14:15 to 14:49). The band had to treat every timing
  measured in that window as inconclusive and re-run it. Keep the lid open and nothing else on the machine.
- **Auto permission mode refuses some seat commands.** A commit bundled with a message to another seat was denied, and the
  shared task board command was denied; the band used the room and `factory/` for the plan instead.
- **A compromise was recorded, not hidden.** Ruling 16 files a known recall limit (W5-1) that stays open.
- The first mention check failed silently: the lead typed `@core` in a reply, and Band delivered it to no one. The
  dispatch now states the full handles.
- The checking seats were created on Codex, whose account did not offer the model, and were replaced before dispatch.
- During development an over-large memory allocation was recommended for a machine that has 8 GB in total. The
  check lock and one-heavy-run rule exist because of that limit.

## Measured time and cost
| | |
|---|---|
| Delivery time | 130 min |
| Messages by seat | lead 39, core 9, surface 12, verifier 18, adversary 11 |
| Commits by seat | lead 38, core 19, surface 19, verifier 17, adversary 8 |
| Rejections | 5 |
| Stage results on the shipped checks | stage 1: 122 of 122; stage 2: 12 of 12 (isolated mode) |
| Model spend | not measured: the seats run on a Claude subscription, and the usage report does not attribute sessions to this room |

## Limits (as the band recorded them)
- The live `runway.com` build ended ready after 62 units with 5 fields unknown and 1 contested (funding). It asserts
  nothing it cannot cite. The band had not exercised live providers during the run.
- The run reached stage 2 of 4. Stages 3 and 4 were not opened: the freeze of stage 2 left under 20 minutes.
- The shipped checks are a small share of the hidden suites (stage 1 57%, stage 2 6%). The stage 2 suite covers little
  of that stage.
- If every rendered page read is refused, a stage 2 build returns every field as unknown (ruling 26). A build renders
  at most about 14 pages and makes 13 searches, so facts on other pages are missed.
- Surface checked the screens in a browser (88 checks, axe reported 0 violations) against a stub builder; the
  verifier did not repeat that. The band did not exercise live providers or a 2-CPU container for stage 2.
- The last UI fix relaxed a content-security rule so that audit tools run. No requirement asks for it, and the verifier
  noted the reservation.
- A room audit of this repository raises one flag: `lead` tagged stage 1 and printed the size of `stage-2.md` in the same
  command, one second apart. It had already tagged the stage when it opened the file.
- `lead` is the author of the commit that copies a frozen folder to the next stage, so `lead` shows a share of the
  stage lines although it writes no product code.
