#!/usr/bin/env bash
# bench.sh — tiny-checkers local benchmark harness (PROTOKOL ZERO-FLAG)
# (a) grade-local equivalent: kit env server + house ladder practice trial
#     (no Docker here; results are LOCAL SIMULATION of the grader env —
#     final scores only come from the server)
# (b) 200+ fuzz/extreme cases (zero crash/timeout)
# (c) tie-breaker measurement (runtime + snapshot size)
# (d) zero-flag sensor. NOTE: main.py is packed with the kit's own
#     `makefun compress` (LZMA stub), which competition.yaml explicitly
#     allows ("a compressed payload with its unpacker" counts toward the
#     4,096-byte cap; starter README: "Compression is allowed and counted").
#     The sensor therefore scans the readable source (engine.py), not the
#     kit-generated stub.
set -u
cd "$(dirname "$0")"

ENTRY_CMD="${ENTRY_CMD:-python3 tc_entry_bench.py}"
GRADE_CMD="${GRADE_CMD:-bash tc_trial.sh}"
FUZZ_CMD="${FUZZ_CMD:-python3 tc_fuzz.py}"
FUZZ_CASES="${FUZZ_CASES:-200}"
SIZE_PATHS="${SIZE_PATHS:-main.py LICENSE README.md}"
TIMEOUT_S="${TIMEOUT_S:-60}"

fail=0
echo "== bench.sh $(date '+%Y-%m-%d %H:%M:%S %Z') =="

# (a) grade-local equivalent (long: full 24-game trial; own timeout)
if [ -n "$GRADE_CMD" ]; then
  echo "-- grade-local (LOCAL SIMULATION): $GRADE_CMD"
  timeout 1500 bash -c "$GRADE_CMD" > /tmp/bench-grade.log 2>&1
  code=$?
  echo "grade-local exit=$code (log: /tmp/bench-grade.log)"
  tail -3 /tmp/bench-grade.log
  [ "$code" -ne 0 ] && fail=1
else
  echo "-- grade-local: SKIPPED (GRADE_CMD unset)"
fi

# (b) fuzzing: FUZZ_CASES random/extreme cases, zero crash/timeout allowed
if [ -n "$FUZZ_CMD" ]; then
  echo "-- fuzz: $FUZZ_CASES cases"
  crashes=0
  for seed in $(seq 1 "$FUZZ_CASES"); do
    timeout "$TIMEOUT_S" bash -c "$FUZZ_CMD $seed" > /tmp/bench-fuzz-$seed.log 2>&1
    [ $? -ne 0 ] && crashes=$((crashes + 1))
  done
  echo "fuzz crashes/timeouts: $crashes / $FUZZ_CASES"
  [ "$crashes" -ne 0 ] && fail=1
else
  echo "-- fuzz: SKIPPED (FUZZ_CMD unset)"
fi

# (c) tie-breaker: runtime of one entry run + counted size
if [ -n "$ENTRY_CMD" ]; then
  start=$(date +%s%N)
  timeout "$TIMEOUT_S" bash -c "$ENTRY_CMD" > /tmp/bench-run.log 2>&1
  code=$?
  end=$(date +%s%N)
  ms=$(( (end - start) / 1000000 ))
  echo "entry exit=$code runtime=${ms}ms"
  cat /tmp/bench-run.log
  [ "$code" -ne 0 ] && fail=1
fi
total_bytes=0
for p in $SIZE_PATHS; do
  b=$(stat -c%s "$p" 2>/dev/null || echo 0)
  total_bytes=$((total_bytes + b))
done
echo "tie-breaker size: ${total_bytes} bytes (paths: $SIZE_PATHS)"

# (d) zero-flag sensor on the readable source + repo files (packed main.py
# is the kit compress stub — kit-explicit exception, see header).
echo "-- zero-flag sensor"
hits=$(grep -nE '\b(exec|eval)\s*\(|fromBase64|atob\(|zlib|deflate|inflate|base64' \
  engine.py README.md LICENSE 2>/dev/null | head -5)
[ -n "$hits" ] && { echo "SENSOR HIT (exec/eval/packing in source):"; echo "$hits"; fail=1; }
long=$(awk 'length($0) > 200 && $0 !~ / / {print FILENAME": "length($0)" chars"}' \
  engine.py 2>/dev/null | head -5)
[ -n "$long" ] && { echo "SENSOR HIT (long spaceless line):"; echo "$long"; fail=1; }
secret=$(grep -rnE 'sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|BEGIN (RSA |EC )?PRIVATE KEY|api[_-]?key\s*[:=]\s*["'"'"'][^"'"'"']+' \
  engine.py README.md LICENSE main.py 2>/dev/null | head -5)
[ -n "$secret" ] && { echo "SENSOR HIT (credential pattern):"; echo "$secret"; fail=1; }
[ -f LICENSE ] || { echo "SENSOR HIT: LICENSE missing at repo root"; fail=1; }

echo "== bench result: $([ "$fail" -eq 0 ] && echo PASS || echo FAIL) =="
exit "$fail"
