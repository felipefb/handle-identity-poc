# Presentation (20 minutes)

Total: 20:00. Screen: terminal + `evidence/replay_v2.md` + Cobro open. Step-by-step executable script: `docs/DEMO.en.md`.

| # | Time | Block | Content |
|---|---|---|---|
| 1 | 0:00-2:00 | The problem and where it fits | Handle has two layers: System of Record and Vertical Agents; "The second layer does not work without the first"[^1]. I chose layer 1's Customers object, because collections, payments and reminders depend on it. Today each place answers differently: Cobro 58 customers, lake 65 (9 Nov, `evidence/replay_v1.md`). |
| 2 | 2:00-4:00 | Trace a value | João Pedro da Costa Lima: Birch's 709.89 on Alder's page in v1. This breaks "Full isolation per client"[^1]. `make trace`: balance → receipt → policy → record (file) → key and stamp. In v2: one customer per broker; a record without a document gets `inferred_tax_id` with its origin. |
| 3 | 4:00-6:00 | The 9 Nov refresh | Ticket "the note disappeared". v1: 6 records change id, 2 orphan notes, 1 orphan draft. v2: 1 change, 0 orphans, 1 note with a visible alert. A note on the wrong person is worse than a missing note. |
| 4 | 6:00-8:30 | Same number, different composition | 9 Nov: 58 → 65 → 69 → 74 → 60 → 58 (waterfall). Customers across brokers 7 → 0; false merges in the extended eval 21 → 0. The final count does not measure quality. |
| 5 | 8:30-10:30 | Impact on actions | Different recipient in 9 reminders per date. Blocks by "do not contact": 2 Nov 1 → 3, 9 Nov 3 → 7. Sendable 9 Nov: 27 → 22. Blocking more is the right effect (Renata, Birch ticket 10 Nov). These are the "human checkpoints"[^1]. |
| 6 | 10:30-13:00 | Live edit | Predict out loud, switch `requires_birth_date` to `false`, `.\run.ps1 replay` and `check`. Expected: 58 → 54 in Cobro and lake, stamp `#92be8a5c`, check fails with 28 differences. Switch back to `true`, check green. |
| 7 | 13:00-15:00 | One thing I did not do | Household protection (below). Tied to the collections agent's voice channel. |
| 8 | 15:00-17:00 | Six months and week two | Order: (1) "paid" only with carrier confirmation; (2) household before the voice channel; (3) phone/email only as support. PR-17 in one sentence: request changes; 39 ids change, 0 with the rule (`evidence/pr17_check.txt`). With many carriers[^3], this repeats on every import. |
| 9 | 17:00-20:00 | Past situation (3 min) | `docs/PAST_SITUATION.en.md`. |

Optional, if asked how I worked: `docs/DECISOES_HUMANAS.en.md` (where human judgment changed the solution; the main one is the queue 38 → 0).

## Block 7: what I chose not to do

**Choice: per-household reminder protection.** (Alternative considered: "fuzzy" name matching.)

- **What it is:** 5 households with two same-name customers at the same address, on both dates (`evidence/households_2026-11-0{2,9}.json`). A reminder can reach the wrong relative.
- **Why it matters more at Handle:** in the collections agent, email/WhatsApp/SMS can be drafts for approval; the call has no prior approval[^3]. On the voice channel, nobody catches the error first.
- **Why I did not do it:** the data already exists (household link). The protection is an action rule, a different area. Mixing them would change two rules in the same replay and hide the effect of each.
- **Why this one and not fuzzy:** fuzzy increases merges without a false-merge eval, against the team rule (`context/situation.md:17`). Not doing the protection is a real trade-off, with a measured risk.
- **Next step:** a same-name household blocks automatic calls and goes to review; measure how many drafts this affects.

## Rehearsal
- Run `.\run.ps1 all` beforehand; confirm the check is green.
- Time block 6 (goal: under 3 minutes of execution).
- Have `evidence/replay_v2.md` open at the waterfall.

[^1]: usehandle.ai/pt/plataforma, read on 2026-12-08.
[^2]: usehandle.ai/pt/agentes/validacao-de-pagamentos, read on 2026-12-08.
[^3]: usehandle.ai/pt/agentes/cobranca-multicanal, read on 2026-12-08.
