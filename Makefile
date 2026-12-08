# customer.key POC. Same targets in run.sh (Linux/macOS) and run.ps1 (Windows).
# The rule lives in ONE place: lab/rules/registry.json, entry "customer.key" (see RUNBOOK).
PY ?= python
PYRUN = $(PY) -I -X utf8
TMPDIR ?= /tmp
VERSIONS ?= v1 v2
CUSTOMER ?= Joao Pedro da Costa Lima
AS_OF ?= 2026-11-09
RULE_VERSION ?= v2
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: all replay check test trace pr17

all: replay check test trace

replay:
	$(PYRUN) poc/replay/replay_identity.py --lab lab --pristine lab_pristine --versions $(VERSIONS) --out evidence

check:
	$(PYRUN) poc/checks/check_identity.py evidence/identity/summary.json poc/checks/expected_identity.json

test:
	$(PYRUN) -m unittest discover -s poc/tests -v

trace:
	$(PYRUN) poc/trace.py --customer "$(CUSTOMER)" --as-of $(AS_OF) --rule-version $(RULE_VERSION)

pr17:
	$(PYRUN) poc/checks/check_pr17.py $(TMPDIR)/pr17_copy $(TMPDIR) --build-from lab_pristine lab/changes/agent-pr-17/files
	$(PYRUN) poc/checks/check_pr17_on_rule.py $(TMPDIR)/pr17v2 $(TMPDIR)
