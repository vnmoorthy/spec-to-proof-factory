#!/bin/bash
# run_bb.sh <stage dir> [test substring] : native service + adversary fake + blackbox
D=$1; P=${PORTBASE:-9700}; cd "$(dirname "$0")"
python3 /tmp/vf/fake.py $((P+1)) >/tmp/vf/fake.log 2>&1 & F=$!
(cd $D && exec env PORT=$((P+2)) NIMBLE_API_KEY=k$RANDOM NIMBLE_BASE_URL=http://127.0.0.1:$((P+1)) /tmp/vf/venv/bin/python -m app.server) >/tmp/vf/svc.log 2>&1 & S=$!
for i in $(seq 50); do curl -sf localhost:$((P+2))/health >/dev/null && break; sleep .2; done
python3 ${SUITE:-blackbox.py} http://127.0.0.1:$((P+2)) http://127.0.0.1:$((P+1)) $2; R=$?
kill $S $F; tail -5 /tmp/vf/svc.log; exit $R
