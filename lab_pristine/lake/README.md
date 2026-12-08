Weekly broker figures from dated captures, CRM exports and desk records. Run from the lab folder:
`python3 lake/run.py weekly-customers.sql --as-of 2026-11-09` — customers across both broker books.
`python3 lake/run.py weekly-reminders.sql --as-of 2026-11-09` — allowed reminder drafts (default: Alder).
`python3 lake/run.py weekly-kpi.sql --as-of 2026-11-09` — owed balance (defaults: Alder, BRL).
Both capture dates are supported; use `--broker birch` and, for the balance, `--currency USD` as needed.
