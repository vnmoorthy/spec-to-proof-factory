#!/bin/sh
# serve.sh REV PORT -> extracts REV and starts it on PORT (nimble) and PORT+1 (nimble+tavily) against fake 9556
D=$TMPDIR/adv-r-$1; rm -rf $D; mkdir $D; git archive $1 stage-1 | tar -x -C $D; cd $D/stage-1
PY=$TMPDIR/adv-wr/venv/bin/python
PORT=$2 NIMBLE_API_KEY=k NIMBLE_BASE_URL=http://127.0.0.1:9556 $PY -m app.server > $D/log 2>&1 &
PORT=$(($2+1)) NIMBLE_API_KEY=k NIMBLE_BASE_URL=http://127.0.0.1:9556 TAVILY_API_KEY=k TAVILY_BASE_URL=http://127.0.0.1:9556 $PY -m app.server > $D/logt 2>&1 &
sleep 4
