# Where human judgment changed the solution

**How the work was organized.** One person led: set the strategy, asked the questions and approved every decision. Specialized coding agents did the lab analysis, implementation, verification from a clean copy and writing, always under written rules (a repository instruction file and a written role per agent). The agents propose; the person decides. This document records the points where the human decision changed the result, with the number that shows the difference.

Convention: numbers from `evidence/` unless stated otherwise. Each replay rewrites `evidence/`; the intermediate version of the rule (before addenda 13.3 and 13.5) is kept in `evidence/history/v2_split_all_13_1/`.

---

## 1. Process governance
- **Context:** short deadline, material in English, delivery in three languages.
- **Agents' proposal:** write the final documents directly in English and Spanish.
- **Human intervention (strategy):** documents first in Portuguese, to understand everything before translating. Fixed rules: no tool attribution in the deliverables; all processing on drive E:; local ports 8780 (portal) and 8781 (Cobro), configurable.
- **Why:** the presenter must defend every number without reading. Translating only what is approved avoids three diverging versions.
- **Measured value:** one source of truth (`*.pt.md`); en/es only after approval. No `C:\` paths in the deliverables.

## 2. "Are the rules inside or outside Cobro, and how do they talk to the sources?"
- **Context:** the agents already had a proposal to unify the rule.
- **Agents' proposal:** go straight to implementation.
- **Human intervention (question):** before unifying, map each rule against each source.
- **Why:** you cannot move a rule to "a single place" without knowing how many places exist.
- **Measured value:** map of rules × sources (summary in `docs/DECISIONS.en.md` D2). Findings: `rules/registry.json` was read by nobody (it already said `scope=broker`); "overdue" had 5 different versions.

## 3. Run Cobro and the portal and look at the screen
- **Context:** the analysis was only about code and files.
- **Agents' proposal:** continue with static analysis.
- **Human intervention (action):** started Cobro and the portal, opened João Pedro da Costa Lima's page and brought back the screen and the JSON. Logged into the carrier portal.
- **Why:** a bug seen on screen is more convincing than a bug inferred from code, and it shows what the broker actually sees.
- **Measured value:** Birch's 709.89 on Alder's page; receipt RC-371499-03 (`evidence/overdue_versions.txt`, `python -I -X utf8 poc/checks/overdue_versions.py`) shows as overdue in the list and not overdue in the detail; Birch total 59,113.15 = 15,040.88 USD + 44,072.27 BRL added without exchange rate (`docs/DEMO.en.md` §1). The login proved that the portal separates the brokers: the leak is in Cobro, not in the source. Afterwards: cross-broker groups 7 → 0.

## 4. Choice of rule
- **Context:** a rule had to be chosen for the POC.
- **Agents' proposal:** they recommended identity, but offered "overdue" as a safer option.
- **Human intervention (strategy):** chose the customer key.
- **Why:** it is the rule that owed, overdue, notes and reminders depend on. It is also the challenge that matches the Staff level.
- **Measured value:** the same choice solved the missing-note ticket (orphan notes 2 → 0) and the leak (7 → 0). "Overdue" alone would not have touched either.

## 5. Accents and encoding
- **Context:** data from the US, Mexico and Brazil.
- **Agents' proposal:** standard normalization.
- **Human intervention (strategy):** compare names without accents.
- **Why:** the same person appears with and without accents in different sources.
- **Measured value:** combined with the encoding finding: without explicit UTF-8, the original code counted 58/59 customers on Windows and 57/58 in the container (`docs/DEMO.en.md`, "If something fails"). Today 0 names with "Ã" (test T15), same count in both environments.

## 6. Patterns from a previous project
- **Context:** the rule needed outputs that an operator could understand.
- **Agents' proposal:** a key that only answers "same / different".
- **Human intervention (prior practice):** brought patterns from a deterministic resolver used before: outcome "resolved / ambiguous / unresolved" with a reason; versioned and scoped key; stable id; aliases with provenance.
- **Why:** without reason and version, nobody can audit a merge.
- **Measured value:** every record has a reason (`records-v2-*.json`, e.g. `tax_id_fit` 94); stamp on every output; members that change id on refresh 6 → 1.

## 7. Scope
- **Context:** the map brought 10 work items (D1-D10).
- **Human intervention (strategy):** "do D1-D9 and revisit D10 if it fits".
- **Why:** close the core before opening a new front.
- **Measured value:** D10 item 1 fit, "do not contact" by stable id: blocks on 9 Nov 3 → 7, including Renata from the Birch 10 Nov ticket.

## 8. Same document with different people
- **Context:** a tax document appeared in records of different people.
- **Agents' proposal:** merge by document, as before.
- **Human intervention (two decisions):** first, for safety, mark as ambiguous and send to review. Then, after seeing the effect, chose to split only the conflicting record (option A), not the whole group.
- **Why:** splitting everyone also broke correct pairs (Hugo, the same person in two sources, was split).
- **Measured value:** the "split everyone" version gave 9 false splits in the original eval and 85/86 customers (`evidence/history/v2_split_all_13_1/evidence/replay_v2.md`). In the final version: 6.

## 9. "Are we resolving or only identifying ambiguities?" (highest value)
- **Context:** v2 looked done: 0 customers across brokers, green tests.
- **Agents' proposal:** consider the rule finished.
- **Human intervention (challenge):** asked for before × now in numbers and asked whether the rule was resolving or just pushing work to people.
- **Why:** a large review queue is operational cost, not a solution.
- **Measured value:** the answer showed that v2 sent 38 records (26% of 146) to review and resolved 102 of 146 (70%) on its own (`evidence/history/v2_split_all_13_1/evidence/replay_v2.json`), with 9 false splits in the original eval. That led to the document × name/date cross-check (the document format carries initials and birth date). Result: queue 38 → 0; customers 86 → 60 → 58; false merges in the extended eval 0.

## 10. See the cases before deciding
- **Context:** records without a document with name and date equal to a documented record.
- **Agents' proposal:** abstract rule options.
- **Human intervention (action):** asked for the case-by-case table and decided: name + date matching a documented record = resolved, document included as a derived field.
- **Why:** the decision stays auditable and the raw data is not changed.
- **Measured value:** `auto:name_birth_matches_documented_record` = 20 (2 Nov) and 21 (9 Nov) records; `inferred_tax_id` 25 and 26, with `from_member` and rule version. Source field never overwritten.

## 11. Address as evidence
- **Context:** question: do mail or address help identify?
- **Agents' proposal:** use equal address as a merge criterion.
- **Human intervention (question + decision):** asked for measurement first. The measurement showed that address identifies the household, not the person (father and son, mother and daughter at the same address). Decided: name + address merge only with no conflicting date; the rest becomes a household link.
- **Why:** address alone would recreate wrong merges.
- **Measured value:** Clara and Elena merged (60 → 58); households 10 (2 Nov) and 9 (9 Nov), 5 with the same name; false merges remain 0.

## 12. Review against Handle's site
- **Human intervention (action):** asked for a review of the solution against the platform's public pages.
- **Measured value:** the POC was positioned on layer 1's Customers object, and three gaps entered the six-month direction in order: "paid" only with carrier confirmation, household before the voice channel, phone/email only as support (`docs/DECISIONS.en.md` L1-L3).

## 13. Explicit record of judgment
- **Human intervention (strategy):** asked for this document and the origin / what it solves / impact / coverage / evolution pattern in every decision.
- **Value:** every decision has an owner and a traceable number (`docs/DECISIONS.en.md`, `docs/COBERTURA.en.md`).

---

## Summary

| # | Automatic proposal | Human decision | Effect |
|---|---|---|---|
| 2 | unify directly | map rules × sources first | dead registry and 5 versions of "overdue" found | (`evidence/overdue_versions.txt`)
| 3 | static analysis | run Cobro and portal | leak confirmed in Cobro; 7 → 0 |
| 4 | "overdue" as safe option | customer key | orphan notes 2 → 0 and 7 → 0 with one rule |
| 5 | standard normalization | no accents + UTF-8 | 58/59 vs 57/58 eliminated |
| 8 | split the whole group | split only the conflicting one | false splits 9 → 6 |
| 9 | rule finished | measure before × now | queue 38 → 0; 86 → 58 customers; false merges 0 |
| 10 | abstract options | case by case | 20/21 records resolved with provenance |
| 11 | address merges | address confirms | 60 → 58 with no wrong merge; 5 at-risk households visible |
| 12 | — | compare with the product | 3 prioritized gaps |
