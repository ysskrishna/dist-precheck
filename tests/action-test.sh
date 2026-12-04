#!/usr/bin/env bash
# Runs action.yml's bash step as the runner would (inputs via env), offline (name-check false) and online.
set -u
HERE="$(cd "$(dirname "$0")/.." && pwd)"
STEP="$(python3 - "$HERE/action.yml" <<'P'
import sys
t=open(sys.argv[1]).read()
print(t.split("run: |\n",1)[1].replace("\n        ","\n").lstrip())
P
)"
pass=0; fail=0
run() { # name want path namecheck
  out=$(DPC_PATH="$3" DPC_NAME_CHECK="$4" PYTHONPATH="$HERE" bash -c "$STEP" 2>&1); code=$?
  if [ "$code" = "$2" ]; then pass=$((pass+1)); echo "PASS $1 (exit $code)"; else fail=$((fail+1)); echo "FAIL $1 (exit $code, want $2)"; fi
  echo "$out" | sed 's/^/    /' | tail -3
}
T=$(mktemp -d); mkdir -p "$T/good" "$T/bad" "$T/empty" "$T/similar"
cp "$HERE"/dist/* "$T/good/"
python3 - "$T" <<'P'
import sys, zipfile, os
T=sys.argv[1]
z=zipfile.ZipFile(os.path.join(T,"bad","pkg-1.0-py3-none-linux_x86_64.whl"),"w"); z.writestr("pkg/__init__.py",""); z.writestr("pkg-1.0.dist-info/METADATA","Metadata-Version: 2.1\nName: pkg\nVersion: 1.0\n"); z.close()
z=zipfile.ZipFile(os.path.join(T,"similar","redstar-1.0-py3-none-any.whl"),"w"); z.writestr("RedStar/__init__.py",""); z.writestr("redstar-1.0.dist-info/METADATA","Metadata-Version: 2.1\nName: RedStar\nVersion: 1.0\n"); z.close()
P
run "own dists pass (name check on)" 0 "$T/good" true
run "linux_x86_64 wheel fails (offline)" 1 "$T/bad" false
run "empty dist folder fails clearly" 1 "$T/empty" true
run "RedStar first upload fails on name" 1 "$T/similar" true
run "RedStar with name-check false passes" 0 "$T/similar" false
echo "$pass passed, $fail failed"; [ "$fail" = 0 ]
