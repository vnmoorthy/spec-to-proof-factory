<p align="center"><img src="presentation/assets/banner.png" alt="Spec-to-Proof Factory: two of four stages frozen, 122 of 122 and 12 of 12 shipped checks in isolated mode, five defects caught before the freeze, 130 minutes" width="100%"></p>

<p align="center">
  <b>Five AI seats in one Band room turn a specification into verified code from a single dispatch.</b><br>
  The seat that writes the code never decides it is right.
</p>

<p align="center">
  <a href="https://vnmoorthy.github.io/spec-to-proof-factory/"><b>Live page</b></a> ·
  <a href="presentation/Spec-to-Proof-demo.mp4"><b>3-minute demo video</b></a> ·
  <a href="presentation/Spec-to-Proof.pptx">Slides</a> ·
  <a href="FACTORY.md">How the factory works</a> ·
  <a href="factory/verdict-log.md">Every verdict</a> ·
  <a href="room.json">The whole room</a>
</p>

| | |
|---|---|
| **Team** | vnmoorthy |
| **Track** | Dossier |
| **Reached** | Stage 2 of 4. Stages 3 and 4 were not opened |
| **Official checks, isolated mode, fresh clone** | Stage 1: 122 of 122. Stage 2: 12 of 12. Both folders claim their stage |
| **Delivery time** | 130 minutes, first to last seat message |
| **Seats** | lead, verifier, adversary on Claude Opus; core, surface on Claude Sonnet |
| **Human input** | One dispatch. The rest is the seats |

## The moment that matters

At 13:55 the stage 1 candidate passed **all 122 shipped checks**. A normal pipeline would ship it. The verifier rejected it,
with two defects the checks never asked about and a reproducer for each.

<p align="center"><img src="presentation/assets/room-reject-122.jpg" alt="Screenshot of the Band room: the verifier reports 122 checks passed and rejects the work with two defects" width="86%"></p>

| Defect | Found by | What was wrong |
|---|---|---|
| D1 | verifier | A research claim counted for fields other than its own |
| D2 | verifier | A build could take 10.5 s. The limit is 10 s |
| D3 | verifier | The exact-domain search was not retried after errors |
| A1 | adversary | A fix still took 11.86 s on one path |
| T1 | adversary | Pages were left unread when Nimble was silent |

All five were fixed, retested and frozen. Each one is in [`factory/verdict-log.md`](factory/verdict-log.md) with the revision it names.

## How it works

```mermaid
flowchart LR
  H[Human<br/>one dispatch] --> L[lead · Opus<br/>ledger, handoffs, merges]
  L --> C[core · Sonnet]
  L --> S[surface · Sonnet]
  C --> V[verifier · Opus<br/>own reading, oracle, harness]
  S --> V
  V -->|ACCEPT names a commit| M[lead merges]
  V -->|REJECT with a reproducer| L
  C --> A[adversary · Opus<br/>races, faults, upgrades]
  S --> A
  A -->|finding| L
  M --> F[[freeze and tag the stage]]
  F --> L
```

1. **Ledger first.** The lead quotes every sentence of the spec with an id and a risk, before any code exists.
2. **Owned files.** Builders commit only their own branches. Only the lead changes `main`.
3. **A second reading.** The verifier writes its own requirement list before it sees the ledger.
4. **A veto.** Work merges only on an ACCEPT that names a commit. One heavy run at a time.
5. **Attack.** The adversary kills, races and starves the service. It never fixes it.

<p align="center"><img src="presentation/assets/factory.png" alt="Diagram of the factory: dispatch, lead, builders, checkers and merge. The room transcript in it is illustrative." width="92%"></p>
<p align="center"><sub>Illustration of the design. The real room is in <a href="room.json">room.json</a>.</sub></p>

## What the band built: Dossier, stage 2

A company-research service where every value shows the sentence that states it.

<p align="center">
  <img src="presentation/assets/app-dossier.jpg" alt="A dossier on the event's fictional sample company: known and contested fields, each with a quoted source" width="49%">
  <img src="presentation/assets/app-evidence.jpg" alt="The evidence screen: ranked candidates with excerpts and dates" width="49%">
</p>
<p align="center"><sub>Screens show the event's fictional sample companies.</sub></p>

Run it:

```sh
docker build -t dossier-stage-2 stage-2
docker run --rm -p 8080:8080 -e PORT=8080 -e NIMBLE_API_KEY dossier-stage-2
```

Then open <http://localhost:8080>. Every variable is in [`stage-2/RUN.md`](stage-2/RUN.md).

## Run the factory yourself

[`FACTORY.md`](FACTORY.md) is the complete guide: the seats, the setup, the design choices with reasons, the measured time,
what failed and the known limits. The five [`mandates/`](mandates) are generic. They name no endpoint, field or error code.

## Find your way around

| Path | What is in it |
|---|---|
| `stage-1/`, `stage-2/` | One complete service per stage, each with its own Dockerfile and RUN.md. Written by the seats |
| `factory/` | The band's own ledger, rulings, verdict log and final report |
| `verify/`, `adversary/` | The checkers' tests, oracles and attack tools |
| `mandates/` | One mandate per seat |
| `room.json` | The room as Band stored it: 1,483 messages |
| `dossier-runway.com.json` | The live `runway.com` response: ready, 62 units, one field contested, five unknown |
| `presentation/` | Slides, video, storyboard, images |

## What is not done

The band recorded its limits in [`factory/report-final.md`](factory/report-final.md). The short list: stages 3 and 4 were not opened;
the stage 2 shipped suite is small; live providers were not exercised during the run; on live `runway.com` five of six fields came back
unknown rather than guessed.

## Relation to other work by the same author
The mandates and run scripts were prepared before the run. A separate repository,
[dossier](https://github.com/vnmoorthy/dossier), holds a *development* build of the same service made outside Band. It was kept out of
the seats' workspace and none of its code is in `stage-N/`.
