# Spec-to-Proof Factory: Dossier track

A five-seat Band Desktop factory that turns a specification into verified service code.
One dispatch is the only human input in the submitted run.

| | |
|---|---|
| Track | Dossier |
| Seats | lead, verifier, adversary (Claude Opus); core, surface (Claude Sonnet) |
| Stages claimed | 2 |
| Delivery time (first to last seat message) | 130 min |
| Room log | `room.json` (full session download, unchanged) |

## How to read this repository
- `stage-1/`, `stage-2/`: one complete service per stage, each with its own `Dockerfile` and `RUN.md`. Written by the seats.
- `adversary/`, `verify/`: the checking seats' own tests, oracles and attack tools.
- `mandates/`: one generic mandate per seat. They name no track detail.
- `factory/`: the band's own records: ledger, rulings, verdict log, stage reports.
- `FACTORY.md`: how to stand this factory up, why it is built this way, what it cost and how it catches bad work.
- `room.json`: the room, as Band stored it.
- `dossier-runway.com.json`: `GET /dossiers/runway.com` from the highest completed stage, on the live web.

To run stage 2, follow `stage-2/RUN.md`.

- `presentation/`: the 10-slide deck (`Spec-to-Proof.pptx`), a 3-minute demo video of the real room and service, and the
  3-minute spoken storyboard.

## Relation to other work by the same author
The mandates and the run scripts were prepared before the run. A separate repository holds a *development* build of
the same service made outside Band; it was kept out of the seats' workspace and none of its code is in `stage-N/`.
