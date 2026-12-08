# Customer identity in one home — Handle Staff Engineer take-home POC

This repository is a proof of concept for the Handle Staff Engineer take-home. It moves one rule, "which records are the same customer" (`customer.key`), into a single maintained home that both Cobro and the `lake/` weekly queries read. It replays the 2 Nov and 9 Nov carrier captures with before/after counts and a regression check, and runs offline in a container.

Languages: **English** · [Português](../pt/README.md) · [Español](../es/README.md)

## Quick start

Python 3.11+, standard library only.

| Platform | Command |
|---|---|
| Windows (PowerShell) | `.\run.ps1 all` |
| Linux / macOS | `./run.sh all` or `make all` |
| Docker (no network) | `docker build -t handle-identity .` then `docker run --rm --network none handle-identity` |

Expected: `OK identity check`, 41 tests OK, exit 0. Details in the RUNBOOK.

## Documents

| Document | English | Português | Español |
|---|---|---|---|
| One page | [ONE_PAGER](ONE_PAGER.md) | [ONE_PAGER](../pt/ONE_PAGER.md) | [ONE_PAGER](../es/ONE_PAGER.md) |
| PR-17 verdict | [PR17_VERDICT](PR17_VERDICT.md) | [PR17_VERDICT](../pt/PR17_VERDICT.md) | [PR17_VERDICT](../es/PR17_VERDICT.md) |
| Runbook | [RUNBOOK](RUNBOOK.md) | [RUNBOOK](../pt/RUNBOOK.md) | [RUNBOOK](../es/RUNBOOK.md) |
| Decisions | [DECISIONS](DECISIONS.md) | [DECISIONS](../pt/DECISIONS.md) | [DECISIONS](../es/DECISIONS.md) |
| Coverage of the brief | [COBERTURA](COBERTURA.md) | [COBERTURA](../pt/COBERTURA.md) | [COBERTURA](../es/COBERTURA.md) |
| Human decisions | [DECISOES_HUMANAS](DECISOES_HUMANAS.md) | [DECISOES_HUMANAS](../pt/DECISOES_HUMANAS.md) | [DECISOES_HUMANAS](../es/DECISOES_HUMANAS.md) |
| Presentation (20 min) | [PRESENTATION](PRESENTATION.md) | [PRESENTATION](../pt/PRESENTATION.md) | [PRESENTATION](../es/PRESENTATION.md) |
| Demo script | [DEMO](DEMO.md) | [DEMO](../pt/DEMO.md) | [DEMO](../es/DEMO.md) |
| Past situation | [PAST_SITUATION](PAST_SITUATION.md) | [PAST_SITUATION](../pt/PAST_SITUATION.md) | [PAST_SITUATION](../es/PAST_SITUATION.md) |
| References | [REFERENCES](REFERENCES.md) | [REFERENCES](../pt/REFERENCES.md) | [REFERENCES](../es/REFERENCES.md) |

## Repository layout

```
lab/            the supplied lab, modified: rule home in lab/rules/ (registry.json + identity.py), Cobro and lake read it
lab_pristine/   the supplied lab, unmodified: the "before" baseline for the replay and the PR-17 check
poc/            replay, checks (golden), tests, trace, PR-17 check
evidence/       recorded outputs: replay before/after, review queue, quality flags, households, PR-17 log, docker run
docs/           documents above; docs/staff-engineer-takehome/ is the original brief
Dockerfile, Makefile, run.sh, run.ps1
```

`lab_pristine/` is the supplied lab exactly as received and is used as the "before" baseline. `lab/` is the modified copy. The diff between them is the change:

```sh
git diff --no-index lab_pristine lab
```
