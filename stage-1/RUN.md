# Dossier, stage 1: company profiles

## Build and start

From this folder:

```sh
docker build -t dossier-stage-1 . && docker run --rm -p 8080:8080 -e PORT=8080 \
  -e NIMBLE_API_KEY -e NIMBLE_BASE_URL -e TAVILY_API_KEY -e TAVILY_BASE_URL \
  dossier-stage-1
```

The service answers `GET /health` on the chosen port once it can serve requests.

## Environment

| Variable | Meaning |
|---|---|
| `PORT` | Port to listen on, default `8080` |
| `NIMBLE_API_KEY` | Credential for the `nimble` provider |
| `NIMBLE_BASE_URL` | Base URL of the `nimble` endpoint; unset means the live provider |
| `TAVILY_API_KEY` | Credential for the `tavily` provider (optional) |
| `TAVILY_BASE_URL` | Base URL of the `tavily` endpoint (optional) |

`-e NAME` without a value passes the variable through from your shell, and passes
nothing when it is unset. State is held in memory and does not survive a restart; use
`GET /_test/export` and `POST /_test/import` to move it. Exports contain password hashes
and session tokens: keep them private.

## Layout

| File | Contents |
|---|---|
| `app/server.py` | HTTP interface: routing, authentication, validation, errors |
| `app/support.py` | When an excerpt supports a value (Appendix A) |
| `app/store.py` | State, clock, idempotency, export and import |
| `app/builder.py`, `app/gateway.py` | Builds, provider calls through WebRouter, spending cap |

## Tests

```sh
python3 -m unittest discover -s tests -t .
```

The tests use the Python standard library; those that load the provider modules also need
the packages in `requirements.txt`.
