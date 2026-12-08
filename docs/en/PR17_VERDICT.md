# PR-17 (Cima import): verdict

- **Verdict:** request changes. The 3 tests pass in both scenarios, but they only test the happy path (they do not compare ids before and after, and do not test RV/AJ or `1240.50`).
- **Reason:** the job rebuilds identity for the whole book (`resolve(records)`). In the original lab, 39 of 146 ids change and 2 Cima customers merge brokers alder and birch. On our v2 rule it is worse: without `rule`, `dn7.resolve` falls back to v1, so **146 of 146 ids change** and the book keeps the `customer.key@v2` stamp, which becomes false.
- **With our rule:** calling the active rule + the ledger (record of stable ids), with 3 lines changed only in the copy: 0 of 146 ids change, 0 cross-broker merges (`party_ref` is scoped by broker), 12 Cima records join existing customers, 18 Cima customers, and the rerun keeps the same ids.
- **What still fails even with the rule:** 6 of 12 RV/AJ charges dropped silently; `money('1240.50')` = 124050.0 and values as `float`; PAC `premium_parts` as raw text; FRT `BAIXA` becomes `cancelled` (per the README, the policy was replaced).
- **Command:** `python -I -B -X utf8 poc/checks/check_pr17_on_rule.py .scratch/pr17v2 .scratch/tmp` (log in `evidence/pr17_check.txt`).
- **Result:** changed ids A=39, B1=146, B2=0; cross-broker merges A=2, B1=2, B2=0; RV/AJ dropped = 6 in all three scenarios.
- **To be mergeable:** use `identity.load_rule()` + `book['ledger']` (the single rule), without copying identity logic; RV/AJ in quarantine with a visible count; `Decimal` and rejection of ambiguous formats; normalized PAC; FRT BAIXA mapped as the README says; tests for stable ids and the negative cases.
