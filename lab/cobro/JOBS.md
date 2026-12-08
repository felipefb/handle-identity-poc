# Cobro jobs

The minute clock and operator commands share `--state`. Only `tick` runs scheduled work. All outside writes stay local.

| Job | Schedule | Intended guarantee |
| --- | --- | --- |
| `sync` | Each minute | A completed pass applies available carrier changes and customer key moves through its saved cursors. |
| `remind` | Once per local day, at the first tick between :00 and :15 of the configured hour | One draft per eligible customer in each run, grouping overdue receipts and holding collections paused by a customer note. |
| `dispatch` | Each minute | A claimed batch keeps exclusive delivery until it finishes. |
| `crm_push` | Each minute | Writes only to the broker's CRM sandbox; tries at most three times before yielding. |
| `summary` | First tick of each UTC date | A completed pass replaces each broker's latest KPI snapshot. |

`rules.json` sets each broker's time zone, hour and grace days. The initial clock is 2 November at 00:00 UTC. `clock --set` requires an offset and runs no jobs. `tick --minutes N` visits sync, dispatch, CRM, due reminder slots, then summary. Provider sends consume ten seconds on this clock. `run remind` respects the schedule window; `--now` bypasses it for a manual run.

`status --json` shows the latest returned outcome, health and detail per job, with `warning` before the first run. `/api/jobs` shows the same information. `/api/summary?broker=birch` reads saved KPIs. Summary writes and reads accept `--currency=USD` or `--currency=BRL`; omitting the filter uses the combined snapshot.

The broker's CRM sandbox belongs to the CRM vendor. It has no request keys. Large payments can answer late and are still recorded; a timeout does not cancel the vendor's processing. Its configuration is `lab/crm-sandbox.json`.

## Replaying a run — optional reference

Use a fresh `--state ./replay.sqlite` throughout. `interleave` runs a second job on a separate database connection at a checkpoint, then resumes the first. `--advance SECONDS` advances the shared clock there, before the second job, to model a slow send. `crash` stops at a checkpoint. Neither uses threads or sleeps.

```sh
python3 cobro/app.py interleave summary --at summary.after_broker --then summary --advance 5
python3 cobro/app.py crash summary --at summary.after_broker
```

Checkpoints: `sync.after_read`, `sync.after_cursor_commit`, `sync.after_change`, `sync.after_move`, `remind.after_read`, `remind.after_draft`, `dispatch.after_lease`, `dispatch.before_send`, `dispatch.after_send`, `crm_push.after_payment`, `summary.after_broker`. `:N` selects the N-th hit; default 1. Nested jobs receive no replay hook.

Exit codes: 0 completed; 2 invalid input or an unreached occurrence; 3 requested crash; 4 interleave refused inside an open transaction (use crash instead). Unknown checkpoint names are rejected before starting. For a valid but unreached occurrence, the first job's work has committed. Reopen the same state to inspect it.
