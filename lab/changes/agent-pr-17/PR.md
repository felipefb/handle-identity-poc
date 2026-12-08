# Add Cima to the nightly import

## Summary

Cima is ready for the next broker pilot. This change imports its account export through the existing job runner and makes its contracts and charges available in the same customer and receipt views as the other carriers. No service or dependency is added.

The adapter normalizes decimal-comma amounts, account-scoped references, product families and payment states. Package sections retain their separate premium parts. Imports are transactional and use stable receipt keys, so rerunning the export does not duplicate receipts. The nightly pass runs before the daily summary; `run cima_import` is also available for Operations.

## Test plan — passed

From the lab folder, after applying the patch:

```sh
git apply changes/agent-pr-17/patch.diff
python3 -m unittest discover -s tests -p test_cima_import.py
python3 cobro/app.py run cima_import --state ./cima-demo.sqlite
python3 cobro/app.py status --json --state ./cima-demo.sqlite
```

Three tests passed: amounts and product mappings, published payment states, and importing the full 12-contract sample twice. The local job completed with health `ok`, its receipts have customer links, and the repeat retained the same receipt count. No network request was made.

## Scope

Cima only. Existing carrier readers, approval rules and the CRM integration are unchanged. The `files/` directory contains the resulting versions of changed files for convenient reading; apply `patch.diff` from the lab root to run them.
