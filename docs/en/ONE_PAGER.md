# One page: customer identity with a single rule

For: a mid-level engineer and a product person. Numbers from `evidence/replay_v2.md` (captures of 2 Nov and 9 Nov).

**Where this fits in Handle.** The platform has two layers: "Layer 01 System of Record" (Policies, Endorsements, Installments, Customers, Payments) and "Layer 02 Vertical Agents" (quoting, payment validation, multichannel collections). The site itself says: "The second layer does not work without the first"[^1]. The POC works on layer 1, on the **Customers** object, which every agent depends on.

**What I built.** The rule "which records are the same customer" (`customer.key`) lives in one place: parameters in `lab/rules/registry.json` and code in `lab/rules/identity.py`. Cobro and the `lake/` queries (weekly SQL) import the same module. Every result carries a **stamp** (rule version + hash, e.g. `customer.key@v2#28d8795b`). A **replay** (reprocessing both captures with the old and the new rule) produces before/after counts. A **regression check** (compares against an approved result, the "golden") fails if anything changes without review.

| Result (9 Nov) | Before | After | Site promise[^1] |
|---|---|---|---|
| Customers Cobro / lake | 58 / 65 | 58 / 58 | one source of truth |
| Customers mixing brokers | 7 | 0 | "Full isolation per client" |
| Orphan notes after the refresh | 2 | 0 (1 with alert) | "Complete record of every action" |
| False merge / false split (extended eval) | 21 / 12 | 0 / 1 | |
| Reminders blocked by "do not contact" | 3 | 7 | "human checkpoints" |

The same total (58) hides a different composition: 58 → 65 (separate brokers) → 69 (valid document) → 74 (name requires birth date) → 60 (document matches name/date) → 58 (name + address).

**Foundation vs product.** *Foundation* (layer 1): immutable captures, identity rule, stable id, stamp, replay and checks. It answers "who is who" and "since when". *Product* (Cobro, agents): screens, drafts, human approval. It reads from the foundation and does not recompute rules. Notes and "do not contact" are broker data: a refresh never deletes them; if they lose their target, they become an alert. A `TBD` value shows as "unknown", in the same spirit as the payment agent's "not verifiable"[^2].

**What I would not build now.** Graph database, full formal ontology, external API (the team forbids external reads before measuring false merges, `context/situation.md:17`), approximate name matching ("fuzzy"), automatic sending.

**Six months (about 52 person-weeks; the backlog asks for 91, `context/backlog.md`).**
1. Months 1-2: stable id in Postgres with a merge journal and undo; rule versioning and re-derivation.
2. **"Paid" only when the carrier confirms.** Today Cobro accepts "paid" from the team, against `context/definitions.md:8` and against the promise "It never marks it as paid just because the customer said so"[^2]. Ticket Alder 10 Nov.
3. **Household protection before turning on the voice channel.** 5 households with the same name at the same address; calls have no prior approval[^3].
4. Phone and email only as supporting evidence, never to merge on their own.
5. Months 3-6: new carriers (the site mentions GNP and Quálitas[^3]) going through the same replay + regression. PR-17 shows the risk: 39 ids change (`evidence/pr17_check.txt`).
6. Out: graph, formal ontology, external API, until false merges are measured and low.

**First evidence in week two.** At the pilot broker: Cobro = lake, 0 customers across brokers, false merges measured with "different" pairs, weekly refresh report (changed ids, notes with alert). All coming out of `make all`.

**Code, data, configuration, memory.** *Code* (`identity.py`): how to interpret the rule; changes rarely, with tests. *Configuration* (`registry.json`): the parameters; changes through a reviewed PR and the stamp changes with it. *Data*: captures (never rewritten), notes and "do not contact" (from the broker), id ledger, eval and golden. *Memory*: only what is derived and recomputable. Nothing the broker wrote lives only in memory.

Details: `docs/en/DECISIONS.md`, `docs/en/COBERTURA.md`, `docs/en/DECISOES_HUMANAS.md`.

[^1]: usehandle.ai/pt/plataforma, read on 2026-12-08.
[^2]: usehandle.ai/pt/agentes/validacao-de-pagamentos, read on 2026-12-08.
[^3]: usehandle.ai/pt/agentes/cobranca-multicanal, read on 2026-12-08.
