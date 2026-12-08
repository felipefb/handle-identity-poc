# Decisions (short ADR format)

ADR = a short record of an architecture decision: context, choice and consequence. Each item has five parts: origin, what it solves, measured impact, how much the POC covers, and evolution.

Conventions:
- Numbers from `evidence/replay_v1.md` / `evidence/replay_v2.md`, unless stated otherwise. "2 Nov" and "9 Nov" are the two captures.
- "Ref #n" points to `docs/REFERENCES.en.md`.
- "Brief bullets" = the 5 items of "A useful result shows" in `docs/staff-engineer-takehome/README.md`: (B1) what the product can say; (B2) actions that wait for a person; (B3) job guarantees; (B4) definitions and owners; (B5) what to build first. "Deliverables" = (E1) POC, (E2) one page, (E3) PR-17 verdict.
- Files cited as `file:line` are relative to `lab/`.
- "Site" = Handle public pages read on 2026-12-08 (footnotes at the end).

## How the POC relates to Handle's product

The platform has "Layer 01 System of Record" (Policies, Endorsements, Installments, Customers, Payments; sources: portals, email, WhatsApp, calls, CRM, ERP, Excel) and "Layer 02 Vertical Agents" (Personal Lines Quoting, Commercial Lines Quoting, Payment Validation, Multichannel Collections). "The second layer does not work without the first"[^1].

| Site promise | POC piece | Number |
|---|---|---|
| Layer 1 Customers object[^1] | `customer.key` in a single home (D2-D6) | Cobro = lake 58/58 |
| "Full isolation per client"[^1] | per-broker scope (D2) | cross-broker groups 7 → 0 |
| "Complete record of every agent action"[^1] | rule stamp + provenance (`inferred_tax_id` with `from_member`), trace down to the file | `customer.key@v2#28d8795b` |
| "human checkpoints you define"[^1] | parameters in `registry.json` + review queue + golden | queue 0; check fails on unreviewed change |
| Missing installment becomes "not verifiable"[^2] | `TBD` / `A DEFINIR` shown as "unknown" in the trace | (original Cobro shows 0.00) |
| Onboarding many carriers (GNP, Quálitas mentioned[^3]) | PR-17: new import goes through the replay | 39 ids change without the rule; 0 with the rule |

---

## D1. Text normalization (names)

- **Origin:** on Windows, without explicit UTF-8, the original code reads "JoÃ£o" and counts 58/59 customers instead of 57/58 (reproducible by running `lab_pristine/cobro/app.py` without `-X utf8`; see "If something fails" in `docs/DEMO.en.md`). Question 7 in `context/questions.md` (Ana Paula's spellings). Prior practice: a deterministic resolver I used before versioned normalization as its own rule.
- **What it solves:** the same name written with accents, without accents, or in "SURNAME, Name" order (CRM) produces the same key. Rule `name_norm.v2`: explicit UTF-8, no accents, lowercase, sorted words, particles kept.
- **Measured impact:** no number of its own in the replay. Test T15 guarantees 0 names with "Ã"; v1 and v2 normalize the 146 names the same way (tests T2 and T15 in `poc/tests/test_identity.py`; `make test`).
- **POC coverage:** done for the lab names. Contributes to B1 and E1.
- **Evolution:** MX company suffixes ("sa de cv") in a `name_norm.v3`; each new version goes through the replay.

## D2. Key scoped by broker

- **Origin:** `rules/registry.json:2-6` already said `scope=broker`, but nobody read it. Cobro merged without broker (57 customers on 2 Nov) and the lake with broker (64). Case João Pedro da Costa Lima: Birch's 709.89 on Alder's page (`make trace`; `docs/DEMO.en.md` §5). Business rule: a broker must never know what another one has (`context/situation.md:13`). Ref #6, #7 (define once, every consumer reads it).
- **What it solves:** leakage across brokers and the Cobro vs lake disagreement.
- **Measured impact:** cross-broker groups 7 → 0 on both dates. Cobro/lake 57/64 → 58/58 (2 Nov) and 58/65 → 58/58 (9 Nov). Waterfall step: +7 customers, 37 members affected.
- **POC coverage:** done. One module, three consumers (Cobro, `weekly-customers.sql`, `weekly-reminders.sql`). B1 partial (identity yes; owed/overdue no), B4 partial (only this definition), E1 done.
- **Evolution:** per-broker scope becomes a Postgres constraint (key includes `broker_id`), not just a code convention.

## D3. Valid tax document

- **Origin:** group of the placeholder document `XX000000L` with 11 records (`evidence/replay_v2.md`, "Maior grupo" before; `poc/tests/test_identity.py`); `source-notes/tax-id-format.md` defines the check digit. Ref #17 (contract at the edge), #20 (data tests).
- **What it solves:** a placeholder document or one with a wrong check digit merged different people. Now it counts as "no document" and raises an alert.
- **Measured impact:** waterfall step +4 customers, 12 members. Largest group 11 → 5.
- **POC coverage:** done for the lab format. E1.
- **Evolution:** one validator per country/source in each source's contract, with a visible rejected count.

## D4. Name-only merge requires birth date

- **Origin:** the two Carlos Medina Torres (1960 and 1991) became one customer; one's "do not contact" blocked the other (`lab/captures/`; `poc/tests/test_identity.py`). Ref #14 (start with a deterministic key and escalate the ambiguous).
- **What it solves:** namesakes are no longer merged.
- **Measured impact:** waterfall step +5 customers, 8 members, 6 without a date. Groups merged by name only: 5 → 1.
- **POC coverage:** done. It is the parameter of the live edit (`docs/RUNBOOK.en.md` §3).
- **Evolution:** use extra evidence only with evaluation (e.g. same policy). See "what we did not do" in `docs/PRESENTATION.en.md`.

## D5. Ambiguous cases do not merge

- **Origin:** Ref #14 (escalate instead of guessing), Ref #24 (human approval for high-impact actions). Prior practice: the deterministic resolver I used before returned "resolved / ambiguous / unresolved" with a reason.
- **What it solves:** the rule never chooses on its own between two possible people.
- **Measured impact:** review queue = 0 on both dates (`evidence/review_queue_2026-11-0{2,9}.json`). It was 38 before 13.3 (intermediate version kept in `evidence/history/v2_split_all_13_1/evidence/replay_v2.md`).
- **POC coverage:** partial. The outcome and the queue exist; there is no review screen. B2 partial.
- **Evolution:** review screen with a `MergeParties` action (DN-8), operator reason and an entry in the journal.

## D6. Stable id and redirect

- **Origin:** ticket 9 Nov Alder "the note disappeared" (`ops/tickets.md:3-4`); the id was a hash of the members (`cobro/dn7.py:23`). Ref #9, #11 (immutable captures, derived state), #13. Prior practice: opaque id assigned once, in the deterministic resolver I used before.
- **What it solves:** the customer id does not change when a member changes. Notes and drafts follow the redirect; without a target, they become alerts.
- **Measured impact (9 Nov):** members with a different id than the previous date 6 → 1. Notes ok/redir/orphan/alerted 3/1/2/0 → 4/4/0/1. Orphan drafts 1 → 0 (10 alerted).
- **POC coverage:** done in the lab, file-based ledger (`poc/state/identity/v2/`). B1 done for notes; B3 partial.
- **Evolution:** opaque id written once in a Postgres table; "do not contact" and history also by id.

## D7. Merge history

- **Origin:** Ref #9 (record history only grows), Ref #22 (golden). Prior practice: merge journal with undo.
- **What it solves:** knowing, on each refresh, which ids changed and why.
- **Measured impact:** the replay writes `waterfall` and `records-<version>-<date>.json` with the reason for each record (`evidence/replay_v2.json`).
- **POC coverage:** partial. There is a log; there is no undo.
- **Evolution:** append-only merge journal with undo, before Customer 360.

## D8. Final record (displayed name/email)

- **Origin:** prior practice of survivorship by source authority. Ref #17.
- **What it solves:** nothing new. Kept: most recent wins; empty does not overwrite.
- **Measured impact:** not measured.
- **POC coverage:** not done, by choice.
- **Evolution:** authority per source and field; a conflict blocks instead of overwriting.

## D9. Evaluation with "different" pairs

- **Origin:** the DN-7 eval has 50 pairs, all "same person" (`design-note/eval_sample.csv`; `design-note/DN-7-unified-customer.md:27`); the team rule forbids external reads before measuring false merges (`context/situation.md:17`). Ref #20-23.
- **What it solves:** measuring false merges and false splits separately.
- **Measured impact:** extended eval false merge/split 21/12 → 0/1. Original eval: split 2 → 6 (known regression; the original eval labels follow the document).
- **POC coverage:** done as a regression test (`make check`). B5 (first evidence).
- **Evolution:** labeled set from Operations, sample of 1 in 5 drafts (`context/situation.md:15`).

## 13.3 Document vs name/date cross-check

- **Origin:** `source-notes/tax-id-format.md` (2 letters = surname initials; 6 digits = birth date). Documents reused by different people (`evidence/quality_flags_2026-11-09.json`). Ref #14.
- **What it solves:** a document that does not "fit" the person does not merge. A record without a document gets `inferred_tax_id` (derived field, with origin and version); the raw field never changes.
- **Measured impact:** waterfall step 73 → 60 (2 Nov) and 74 → 60 (9 Nov). 9 Nov: `tax_id_fit` 94, `tax_id_reassigned_by_fit` 3, `inferred_tax_id` 26. Quality report: 3 `tax_id_not_owned` + 3 `tax_id_reassigned` (`evidence/quality_flags_2026-11-09.json`).
- **POC coverage:** done. Rule 6 (ambiguous) has no case in the lab; tested with reduced data.
- **Evolution:** quality report sent to the broker; per-country cross-validation.

## 13.5 Address confirms, never merges alone; household

- **Origin:** Clara and Elena without a date and with someone else's document. Ref #1, #4 (link between objects).
- **What it solves:** name + address equal to an owner with a valid document merge; conflicting dates never merge.
- **Measured impact:** step 60 → 58 on both dates, 6 members. Households 10 (2 Nov) and 9 (9 Nov), 5 with the same name (`evidence/households_2026-11-0{2,9}.json`).
- **POC coverage:** done for identity. Per-household reminder protection: not done.
- **Evolution:** `Household` link in the ontology; a reminder for a same-name household goes to review.

## PR-17 (Cima import)

- **Origin:** `changes/agent-pr-17/`. Ref #24, #25 (deterministic check before accepting an agent's change), #16 (`Decimal`).
- **What it solves:** preventing a new carrier from changing the identity of existing customers.
- **Measured impact:** 39 existing records change id; 2 customers merge brokers; 6 of 12 charges dropped (`evidence/pr17_check.txt`).
- **POC coverage:** E3 done; verdict in `docs/PR17_VERDICT.en.md`.
- **Evolution:** every new import runs replay + identity regression before merge. The site talks about many carriers (GNP, Quálitas[^3]); each one is a potential PR-17.

---

## Prioritized gaps (not done; six-month direction order)

### L1. "Paid" only when the carrier confirms
- **Origin:** ticket Alder 10 Nov ("the receipt I marked as paid", `ops/tickets.md:9-10`). `context/definitions.md:8`: paid is the settled state at the carrier; reconciliation is not paid. Cobro accepts `{"status":"paid"}` from the team (`cobro/README.md:26`). The site promises: "It never marks it as paid just because the customer said so"[^2].
- **What it solves:** a balance the team cannot explain; the payment agent's promise.
- **Measured impact:** not measured. Next step: count receipts reported "paid" without confirmation in the capture.
- **POC coverage:** not done (outside the chosen rule). B1 and B4 remain partial.
- **Evolution:** the team's report becomes evidence ("reported paid"), not state. "Paid" state only from the carrier capture; without a capture, "not verifiable".

### L2. Household protection before the voice channel
- **Origin:** `evidence/households_2026-11-0{2,9}.json`: 5 households with two same-name customers at the same address. In the collections agent, email/WhatsApp/SMS can be drafts for approval, but calls have no prior approval; it escalates after 5 attempts[^3]. Ref #24 (human approval for high-impact actions).
- **What it solves:** charging the wrong relative in a call nobody reviews.
- **Measured impact:** 5 households at risk on both dates. Affected drafts: [to verify: not measured].
- **POC coverage:** partial. The household link exists; the action rule does not.
- **Evolution:** a same-name household blocks automatic calls and sends them to review.

### L3. Phone and email as supporting evidence
- **Origin:** the site's sources include email, WhatsApp and calls[^1]. The address showed that contact data identifies the household, not the person (13.5).
- **What it solves:** avoids merging father and son who share a phone or email.
- **Measured impact:** not measured.
- **POC coverage:** not done.
- **Evolution:** same rule as the address: confirms, never merges alone; measure in the extended eval before turning it on.

[^1]: usehandle.ai/pt/plataforma, read on 2026-12-08.
[^2]: usehandle.ai/pt/agentes/validacao-de-pagamentos, read on 2026-12-08.
[^3]: usehandle.ai/pt/agentes/cobranca-multicanal, read on 2026-12-08.
