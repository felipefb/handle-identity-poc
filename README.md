# Customer identity in one home — Handle Staff Engineer take-home POC

This repository is a proof of concept for the Handle Staff Engineer take-home. It moves one rule, "which records are the same customer" (`customer.key`), into a single maintained home that both Cobro and the `lake/` weekly queries read. It replays the 2 Nov and 9 Nov carrier captures with before/after counts and a regression check, and runs offline in a container.

Languages: **English** · [Português](README.pt.md) · [Español](README.es.md)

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
| One page | [ONE_PAGER](docs/ONE_PAGER.en.md) | [ONE_PAGER](docs/ONE_PAGER.pt.md) | [ONE_PAGER](docs/ONE_PAGER.es.md) |
| PR-17 verdict | [PR17_VERDICT](docs/PR17_VERDICT.en.md) | [PR17_VERDICT](docs/PR17_VERDICT.pt.md) | [PR17_VERDICT](docs/PR17_VERDICT.es.md) |
| Runbook | [RUNBOOK](docs/RUNBOOK.en.md) | [RUNBOOK](docs/RUNBOOK.pt.md) | [RUNBOOK](docs/RUNBOOK.es.md) |
| Decisions | [DECISIONS](docs/DECISIONS.en.md) | [DECISIONS](docs/DECISIONS.pt.md) | [DECISIONS](docs/DECISIONS.es.md) |
| Coverage of the brief | [COBERTURA](docs/COBERTURA.en.md) | [COBERTURA](docs/COBERTURA.pt.md) | [COBERTURA](docs/COBERTURA.es.md) |
| Human decisions | [DECISOES_HUMANAS](docs/DECISOES_HUMANAS.en.md) | [DECISOES_HUMANAS](docs/DECISOES_HUMANAS.pt.md) | [DECISOES_HUMANAS](docs/DECISOES_HUMANAS.es.md) |
| Presentation (20 min) | [PRESENTATION](docs/PRESENTATION.en.md) | [PRESENTATION](docs/PRESENTATION.pt.md) | [PRESENTATION](docs/PRESENTATION.es.md) |
| Demo script | [DEMO](docs/DEMO.en.md) | [DEMO](docs/DEMO.pt.md) | [DEMO](docs/DEMO.es.md) |
| Past situation | [PAST_SITUATION](docs/PAST_SITUATION.en.md) | [PAST_SITUATION](docs/PAST_SITUATION.pt.md) | [PAST_SITUATION](docs/PAST_SITUATION.es.md) |
| References | [REFERENCES](docs/REFERENCES.en.md) | [REFERENCES](docs/REFERENCES.pt.md) | [REFERENCES](docs/REFERENCES.es.md) |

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
