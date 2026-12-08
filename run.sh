#!/bin/sh
# Same targets as the Makefile, for machines without make. Usage: ./run.sh [all|replay|check|test|trace|pr17]
set -eu
cd "$(dirname "$0")"
PY="${PY:-python3}"
PYRUN="$PY -I -X utf8"
TMPDIR="${TMPDIR:-/tmp}"
VERSIONS="${VERSIONS:-v1 v2}"
CUSTOMER="${CUSTOMER:-Joao Pedro da Costa Lima}"
AS_OF="${AS_OF:-2026-11-09}"
RULE_VERSION="${RULE_VERSION:-v2}"
export PYTHONDONTWRITEBYTECODE=1

replay() { $PYRUN poc/replay/replay_identity.py --lab lab --pristine lab_pristine --versions $VERSIONS --out evidence; }
check()  { $PYRUN poc/checks/check_identity.py evidence/identity/summary.json poc/checks/expected_identity.json; }
test_()  { $PYRUN -m unittest discover -s poc/tests -v; }
trace()  { $PYRUN poc/trace.py --customer "$CUSTOMER" --as-of "$AS_OF" --rule-version "$RULE_VERSION"; }
pr17()   { $PYRUN poc/checks/check_pr17.py "$TMPDIR/pr17_copy" "$TMPDIR" --build-from lab_pristine lab/changes/agent-pr-17/files && $PYRUN poc/checks/check_pr17_on_rule.py "$TMPDIR/pr17v2" "$TMPDIR"; }

case "${1:-all}" in
  all) replay; check; test_; trace ;;
  replay) replay ;;
  check) check ;;
  test) test_ ;;
  trace) trace ;;
  pr17) pr17 ;;
  *) echo "usage: $0 [all|replay|check|test|trace|pr17]" >&2; exit 2 ;;
esac
