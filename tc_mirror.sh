#!/usr/bin/env bash
# READ-ONLY GRADER MIRROR GATE (LOCAL SIMULATION, no Docker):
# packed main.py run as uid 65534, cwd=/, /bot copy read-only 0444/0555,
# against the kit env server (practice instance 0). Exit 0 required.
set -u
KIT=~/workspace/makefun/kits-20261203/tiny-checkers-kit/tiny-checkers-01-run-20261201-kit
REPO=~/workspace/makefun/entries/tiny-checkers
PORT=18082
rm -rf /tmp/bot-sim /tmp/tc-mirror-data /tmp/tc-mirror-state /tmp/tc-mirror-scores /tmp/tc-mirror-ref
mkdir -p /tmp/bot-sim /tmp/tc-mirror-data /tmp/tc-mirror-state /tmp/tc-mirror-scores /tmp/tc-mirror-ref
cp "$REPO/main.py" "$REPO/LICENSE" "$REPO/README.md" /tmp/bot-sim/
chmod 0444 /tmp/bot-sim/*
chmod 0555 /tmp/bot-sim
cp "$KIT/practice/trial-0/input/env/gauntlet.json" /tmp/tc-mirror-data/gauntlet.json
cp "$KIT/practice/trial-0/reference/gauntlet.json" /tmp/tc-mirror-ref/gauntlet.json
MAKEFUN_ENV_DATA_DIR=/tmp/tc-mirror-data MAKEFUN_STATE_DIR=/tmp/tc-mirror-state \
  MAKEFUN_ENV_PORT=$PORT node "$KIT/program/env/server.mjs" > /tmp/tc-mirror-server.log 2>&1 &
SRV=$!
sleep 2
START=$(date +%s)
cd / && MAKEFUN_ENV_URL=http://127.0.0.1:$PORT setpriv --reuid=65534 --regid=65534 --clear-groups \
  python3 -P -s /tmp/bot-sim/main.py > /tmp/tc-mirror-engine.log 2>&1
RC=$?
END=$(date +%s)
kill -TERM $SRV 2>/dev/null
wait $SRV 2>/dev/null
echo "mirror engine exit=$RC wall=$((END-START))s (LOCAL SIMULATION)"
tail -2 /tmp/tc-mirror-engine.log
MAKEFUN_REFERENCE_DIR=/tmp/tc-mirror-ref MAKEFUN_OUTPUT_DIR=/tmp/tc-mirror-state/export \
  MAKEFUN_SCORES_DIR=/tmp/tc-mirror-scores node "$KIT/program/scorer/score.mjs"
SRC=$?
python3 - <<'EOF'
import json
tot=0; mx=0; n=0
for line in open('/tmp/tc-mirror-state/calls.ndjson'):
    c=json.loads(line)
    t=c.get('think_ms')
    if t:
        tot+=t; mx=max(mx,t); n+=1
print(f"think total={tot/1000:.1f}s/360s moves={n} max_move={mx}ms/10000ms")
EOF
[ "$RC" -eq 0 ] && [ "$SRC" -eq 0 ]
