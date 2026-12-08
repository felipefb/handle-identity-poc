# RUNBOOK — `customer.key` rule (customer identity)

> Also in Portuguese (`RUNBOOK.pt.md`) and Spanish (`RUNBOOK.es.md`).

## 1. The only place to change the rule

File `lab/rules/registry.json`, entry `"id": "customer.key"`:

- `active`: which version applies (`v1` = old DN-7 behavior, `v2` = new rule).
- `versions.v2.*`: the parameters. The most useful in a conversation:
  - `name_fallback.requires_birth_date`: records without a document only merge if name **and** birth date match.
  - `scope`: `broker` (brokers never merge) or `global`.
  - `tax_id.placeholders`, `tax_id.validate_check`: what counts as a valid document.
  - `tax_id_fit` (addendum 13.3): checks the document against the name and birth date. The exercise's document format is: 2 letters = initial of each surname, 6 digits = birth date `YYMMDD` (`lab/source-notes/tax-id-format.md`).
    - `on_initials_mismatch`: `drop_tax_flag` (the initials do not match: the document belongs to someone else; the record leaves the group and goes into the `tax_id_not_owned` quality report) or `keep`.
    - `on_date_mismatch`: `reassign_or_review` (initials match and date does not: if there is another document from the same broker that fully matches, the record moves to it; if not, it goes to the review queue), `review` or `keep`.
    - `on_missing_date_initials_fit`: `join_if_same_name` (no date, initials match and the normalized name equals the owner's: merge) or `review`.
    - `infer_tax_from_name_birth`: a record without a document with the same name and date as a record whose document matches joins the group. The document becomes the derived field `inferred_tax_id` (with `from_member` and `rule_version`). The raw source field is never changed.
    - `surname_particles`, `single_surname_letter`, `organization_kinds`: how the initials are computed.
  - `address` (addendum 13.5): the address **confirms, never merges alone**. Source fields: Brújula `address`, Aurora `endereco` (CRM has none). Normalization `address_norm.v1`: no accents, lowercase, whitespace and punctuation collapsed.
    - `name_address_match`: a record without its own document (no document, invalid document or `tax_id_not_owned`) whose normalized name **and** address equal those of a same-broker record whose document fully matches, and with no conflicting birth date (missing is fine; present must be equal) → joins that customer, reason `name_address_match`, `inferred_tax_id` with `via=name_address_match`. Requires exactly one candidate document. Cases: Clara (BI-18195 → AM860504Q) and Elena (AL-30461 → NG850519U); the `tax_id_not_owned` flag remains.
    - `households`: produces `evidence/households_<date>.json` (household link, not identity).
    - `enabled: false` turns off the whole block.

The code that interprets these parameters is in `lab/rules/identity.py`. Cobro (`lab/cobro/dn7.py`, `pipeline.py`) and the lake (`lab/lake/run.py` + `*.sql`) import this same module. There is no second copy of the rule.

Every output carries a **stamp** (`rule_version`), for example `customer.key@v2#28d8795b`. The hash changes whenever any parameter changes, even if the label stays `v2`.

## 2. Commands

| Target | Windows | Linux / container |
|---|---|---|
| everything | `.\run.ps1 all` | `make all` or `./run.sh all` |
| replay (before/after) | `.\run.ps1 replay` | `make replay` |
| regression against the golden | `.\run.ps1 check` | `make check` |
| tests | `.\run.ps1 test` | `make test` |
| trace a value | `.\run.ps1 trace` (variables `CUSTOMER`, `AS_OF`, `RULE_VERSION`) | `make trace CUSTOMER="Joao Pedro da Costa Lima"` |
| PR-17 check | `.\run.ps1 pr17` | `make pr17` |

On Windows, `run.ps1` sets `TMP`/`TEMP` to `.scratch\tmp` (inside the repo folder), or to the value of `HANDLE_TMP`.

Container (no network):
```sh
docker build -t handle-identity .
docker run --rm --network none handle-identity
```

Outputs:
- `evidence/replay_v1.{json,md}` and `evidence/replay_v2.{json,md}`: before/after counts per capture date.
- `evidence/review_queue_<date>.json`: only rule 6 of 13.3 (initials match, date conflicts and there is no alternative document). On the lab data it is empty (it was 38 before 13.3).
- `evidence/quality_flags_<date>.json`: source quality report (`tax_id_not_owned`, `tax_id_reassigned`). Not a review queue: these are wrong documents at the source for the broker to fix.
- `evidence/households_<date>.json`: **distinct** customers of the same broker with the same normalized address (never crosses brokers). `same_name_household=true` when two of them have the same normalized name (risk of a reminder to the wrong relative; reminder protection is future work, not implemented). On 2 Nov: 10 households, 5 with the same name; on 9 Nov: 9 and 5.
- `replay_v2.md` also includes: outcome per record (v1 × v2), impact on reminders (allowed, blocked by do-not-contact/pause, changed recipient, review) and the step-by-step breakdown (waterfall) of the customer count. The full member list per step is in `replay_v2.json` → `waterfall`; each record's outcome is in `evidence/identity/records-<version>-<date>.json`.
- `evidence/identity/`: groups, alerts, notes, drafts, eval and `run.json` with hashes and idempotency key.
- `poc/state/identity/v2/ledger-<date>.json`: ledger of stable ids and redirects.

## 3. Edit the rule live (under 10 minutes)

1. Open `lab/rules/registry.json` and switch `versions.v2.name_fallback.requires_birth_date` from `true` to `false`.
2. Run `.\run.ps1 replay` and then `.\run.ps1 check`. It takes about 8 seconds.
3. Expected result (measured on 2026-12-08):
   - Customers drop from 58 to 54 on both dates (2 Nov and 9 Nov), **equal in Cobro and the lake**.
   - The stamp changes to `customer.key@v2#92be8a5c`.
   - The check fails with exit 1 (28 differences). Three groups become merged by name only, without a date: Sofía Castillo Mora (alder, 3 records), Teresa Mendoza Solís (birch, 2) and Rodrigo Ferreira (birch, 3). Name-only groups go from 1 to 3. The two Carlos Medina Torres **stay separate**, because each now inherits a document through rule 2 of 13.3. Clara and Elena stay merged by name+address (`name_address_match` takes priority over the name fallback).
   - To check the prediction before editing: the replay writes `waterfall` with the members affected per step.
4. Switch back to `true` and the check is green again.
5. To accept a change on purpose, after human review: `python -I -X utf8 poc/checks/check_identity.py evidence/identity/summary.json poc/checks/expected_identity.json --write-golden`.

## 4. Cobro web

- Ports: `PORTAL_PORT=8780`, `COBRO_PORT=8781`. The original ports in the lab README are different; on this machine 8765 is taken.
- On Windows, run **without** `-I` (with `-I` Cobro loses the script directory) and with the state outside `lab/`:
  `python -X utf8 lab/cobro/app.py --port 8781 --state poc/state/cobro.sqlite`
- Before starting, check the port is free: `netstat -ano | findstr :8781`. On Windows a second server can open the same port without an error, and requests go to the old process.
- Check without opening a port: `python -X utf8 poc/checks/check_cobro_web.py`. It refreshes to 9 Nov and checks that notes follow the stable id and that NOTE-103 shows in the alert band.

## 5. Trace a value

`python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 --rule-version v1` shows:
- the balance displayed by Cobro;
- the receipts and policies;
- the member records, with capture file and line;
- the computed key and the rule stamp.

In v1, Birch's 709.89 USD shows in a customer that also has Alder records. In v2 they are separated by broker: one customer per broker (before 13.3 there were 4). The Brújula record without a document shows `inferred_tax_id=CL780624F`, which record it came from and the reason (`name_birth_matches_documented_record`). Values like `TBD` or `A DEFINIR` show as "unknown": Cobro shows 0.00 in these cases.
