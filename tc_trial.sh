#!/usr/bin/env bash
# Local practice trial: kit env server + house ladder (bench.sh GRADE_CMD).
# LOCAL SIMULATION of the grader environment (no Docker); final scores only
# come from the server. Practice instance: $TC_TRIAL (default 0).
# Engine file: $TC_ENGINE (default engine.py; set main.py for packed runs).
set -u
cd "$(dirname "$0")"
KIT=~/workspace/makefun/kits-20261202/tiny-checkers-kit/tiny-checkers-01-run-20261201-kit
TRIAL="${TC_TRIAL:-0}"
PORT="${TC_PORT:-18081}"
ENGINE="${TC_ENGINE:-engine.py}"
rm -rf /tmp/tc-bench-data /tmp/tc-bench-state /tmp/tc-bench-scores /tmp/tc-bench-ref
mkdir -p /tmp/tc-bench-data /tmp/tc-bench-state /tmp/tc-bench-scores /tmp/tc-bench-ref
cp "$KIT/practice/trial-$TRIAL/input/env/gauntlet.json" /tmp/tc-bench-data/gauntlet.json
cp "$KIT/practice/trial-$TRIAL/reference/gauntlet.json" /tmp/tc-bench-ref/gauntlet.json
MAKEFUN_ENV_DATA_DIR=/tmp/tc-bench-data MAKEFUN_STATE_DIR=/tmp/tc-bench-state \
  MAKEFUN_ENV_PORT=$PORT node "$KIT/program/env/server.mjs" > /tmp/tc-bench-server.log 2>&1 &
SRV=$!
sleep 2
START=$(date +%s)
MAKEFUN_ENV_URL=http://127.0.0.1:$PORT python3 -P -s "$ENGINE" > /tmp/tc-bench-engine.log 2>&1
RC=$?
END=$(date +%s)
kill -TERM $SRV 2>/dev/null
wait $SRV 2>/dev/null
echo "trial exit=$RC wall=$((END-START))s engine=$ENGINE"
tail -2 /tmp/tc-bench-engine.log
MAKEFUN_REFERENCE_DIR=/tmp/tc-bench-ref MAKEFUN_OUTPUT_DIR=/tmp/tc-bench-state/export \
  MAKEFUN_SCORES_DIR=/tmp/tc-bench-scores node "$KIT/program/scorer/score.mjs"
SRC=$?
python3 - <<'EOF'
import json
tot=0; mx=0; n=0
for line in open('/tmp/tc-bench-state/calls.ndjson'):
    c=json.loads(line)
    t=c.get('think_ms')
    if t:
        tot+=t; mx=max(mx,t); n+=1
print(f"think total={tot/1000:.1f}s/360s moves={n} max_move={mx}ms/10000ms")
EOF
[ "$RC" -eq 0 ] && [ "$SRC" -eq 0 ]
