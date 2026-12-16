#!/bin/bash
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(dirname "$HERE")
OUT="$HERE/data"
RUNS=${1:-3}
mkdir -p "$OUT"
D=$(mktemp -d)
cp -r "$REPO/." "$D/"
cd "$D" || exit 1
make clean >/dev/null 2>&1
make kernel/kernel fs.img > build.log 2>&1 || { tail -20 build.log; exit 1; }
for r in $(seq 1 "$RUNS"); do
  echo "run $r start $(date +%T)"
  python3 "$HERE/drive.py" "$OUT/run$r.txt" fifotest sjftest cfstest lottery_test1 lottery_test2 lottery_test3 lottery_test4 mlfq1 mlfqRR mlfqBoost schedbench
  echo "run $r end $(date +%T)"
done
cd /
rm -rf "$D"
python3 "$HERE/parse.py" "$OUT"
