# Coverage of the brief

Source: `docs/staff-engineer-takehome/README.md`. Status: **done**, **partial** or **not done**. Commands from the repository root (Windows: `.\run.ps1 <target>`; Linux/container: `make <target>`).

## Deliverables

| Requirement | Status | Evidence / command |
|---|---|---|
| POC: one rule in a single home | done | `lab/rules/registry.json` (`customer.key`) + `lab/rules/identity.py`; `docs/RUNBOOK.en.md` §1 |
| Cobro reads the rule | done | `lab/cobro/dn7.py`, `lab/cobro/pipeline.py` import `identity.py` |
| `lake/` query reads the rule | done | `lab/lake/run.py` + `weekly-customers.sql`, `weekly-reminders.sql`; Cobro = lake = 58/58 (`evidence/replay_v2.md`) |
| Replay over both dates with before/after | done | `make replay` → `evidence/replay_v1.md`, `evidence/replay_v2.md` |
| Regression check | done | `make check` (golden `poc/checks/expected_identity.json`); `make test` |
| Instructions for another engineer | done | `docs/RUNBOOK.en.md` (also `.pt.md`, `.es.md`) |
| Runs in a container without network | done | `docker build -t handle-identity .` and `docker run --rm --network none handle-identity`: 41 tests OK, exit 0. Full output in `evidence/docker_run.txt`. |
| One page | done | `docs/ONE_PAGER.en.md` |
| PR-17 verdict + one check | done | `docs/PR17_VERDICT.en.md`; `make pr17`; `evidence/pr17_check.txt` |
| Delivery 1 business day before the review | not done (pending) | delivery email, outside the repository |

## "A useful result shows"

| Item | Status | Evidence / command |
|---|---|---|
| What the product can say about a customer and the book, including notes, reports and preferences when the source changes | partial | Identity and notes: done (notes 9 Nov 4 ok, 4 redirected, 0 orphan, 1 alerted, `evidence/replay_v2.md`); `python -X utf8 poc/checks/check_cobro_web.py`. Reports and owed: not done |
| Actions that wait for a person vs actions a check allows | partial | "Do not contact" gate by stable id (blocks 9 Nov: 3 → 7, `evidence/replay_v2.md`); review queue `evidence/review_queue_*.json`; `docs/DECISIONS.en.md` D5 and L2 |
| Job guarantees (overlap, retry, crash, stop) and how to know | partial | Replay job only: `.lock` (exit 75), atomic write, idempotency key in `evidence/identity/run.json` (`docs/DEMO.en.md`, "If something fails"). Cobro jobs (`sync`, `remind`): not done |
| Definitions behind screens and actions, and who owns them | partial | `customer.key` with owner and version; other definitions (owed, overdue, paid) in `docs/DECISIONS.en.md` L1 and `docs/DECISOES_HUMANAS.en.md` §2 |
| What to build first and what not to build | done | `docs/ONE_PAGER.en.md` |

## "Be ready to"

| Item | Status | Evidence / command |
|---|---|---|
| Trace a value back to the source | done | `make trace CUSTOMER="Joao Pedro da Costa Lima"` (or `python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 --rule-version v1`) |
| Show what happens on the 9 Nov refresh | done | `evidence/replay_v1.md` vs `replay_v2.md` (changed ids 6 → 1); `poc/checks/check_cobro_web.py` |
| Explain one thing we chose not to do | done | `docs/PRESENTATION.en.md` block 7 |
| Predict a small change, edit and run it in 10 minutes | done | `docs/RUNBOOK.en.md` §3 (58 → 54, stamp `#92be8a5c`, check fails with 28 differences; measured on 2026-12-08) |
| Past situation (3 min) | done | `docs/PAST_SITUATION.en.md` (author's real case, 180 s) |
| Demo script | done | `docs/DEMO.en.md` |

## Handle's public promises (site read on 2026-12-08)

| Promise | Status in the POC | Evidence / command |
|---|---|---|
| Layer 1 (System of Record), Customers object, foundation for agents[^1] | done for identity | `lab/rules/identity.py`; Cobro = lake 58/58 (`evidence/replay_v2.md`) |
| "Full isolation per client"[^1] | done | cross-broker groups 7 → 0 (`evidence/replay_v2.md`) |
| "Complete record of every agent action"[^1] | partial | stamp on every output; `make trace`; merge journal with undo is missing |
| "human checkpoints you define"[^1] | partial | `registry.json` + `make check` + `evidence/review_queue_*.json`; no review screen |
| Payment: "It never marks it as paid just because the customer said so"; missing installment "not verifiable"[^2] | not done (display only) | trace shows `TBD` as unknown; Cobro accepts "paid" from the team (`lab/cobro/README.md:26`). Gap L1 in `docs/DECISIONS.en.md` |
| Collections: calls without prior approval; escalates after 5 attempts[^3] | not done | 5 same-name households (`evidence/households_2026-11-0{2,9}.json`). Gap L2 |
| Many carriers (GNP, Quálitas mentioned)[^3] | done as a check | `make pr17` → 39 / 146 / 0 changed ids (`evidence/pr17_check.txt`) |

## Human judgment

| Item | Status | Evidence |
|---|---|---|
| Where the human decision changed the solution | done | `docs/DECISOES_HUMANAS.en.md` |

[^1]: usehandle.ai/pt/plataforma, read on 2026-12-08.
[^2]: usehandle.ai/pt/agentes/validacao-de-pagamentos, read on 2026-12-08.
[^3]: usehandle.ai/pt/agentes/cobranca-multicanal, read on 2026-12-08.
