# Cobro

This is the broker workbench we have today. It combines the Brújula files in `captures/<date>/brujula/`, Aurora exports and CRM contacts. DN-7 is optional background on the customer resolver. The interface is small so another teammate can follow the read path.

```sh
python3 cobro/app.py --port 8780
```

Open http://127.0.0.1:8780. Switch between Alder and Birch from the receipts page. Follow a customer to see the records, policies, receipts and notes collected there. Draft approval writes to a local outbox only. No email, SMS, API or network destination is called.

The first run builds the 2 November book and imports `cobro/seed/` into `cobro/state.sqlite`. Seed files contain broker notes, team reports, the do-not-contact list, reminder history and agent drafts. The book refreshes independently of this saved work. Refresh from the receipts page or run, after stopping the server:

```sh
python3 cobro/app.py refresh --as-of 2026-11-09
```

Use `--state ./another.sqlite` for a fresh copy, or `--data /path/to/extracted-lab` to read a different lab root. Both options work with every command and the server. Files are read locally; the portal is a separate source you can explore over HTTP.

## Read and write surfaces

| Request | Result |
| --- | --- |
| `GET /api/status` | Current book date and counts |
| `GET /api/receipts?broker=alder&currency=USD` | Worklist and owed total; currency is optional |
| `GET /api/receipts/<receipt_id>` | Receipt detail and team reports |
| `POST /api/receipts/<receipt_id>/report` | Team report: `{"status":"paid","note":"Client called"}`; also accepts `cancelled` |
| `GET /api/customers/<customer_id>?broker=alder&currency=USD` | Customer page; both filters optional |
| `POST /api/customers/<customer_id>/notes` | Add `{"text":"Call in the afternoon"}` |
| `GET /api/coverage?broker=birch` | Book coverage |
| `GET /api/drafts` | Drafts, do-not-contact list and reminder history |
| `POST /api/drafts/<id>/approve` | Check and enqueue locally; send `{}` |
| `POST /api/refresh` | Rebuild book; send `{"as_of":"2026-11-09"}` |

`pipeline.py` handles source loading, `dn7.py` makes customer groups, `gate.py` checks draft approval, and `rules.json` holds broker grace days. Group cover uses a contribution request; other lines use an installment reminder. Receipt ids are `source:broker:policy:receipt`; customer ids are derived from the group's member references. Applications bind only to loopback. There is no production authentication in Cobro.

## Job commands

For the jobs area, read [JOBS.md](JOBS.md). Its replay section is optional reference. The broker’s CRM sandbox belongs to the vendor and lives in `lab/`; change the Cobro client to try a different integration. The saved clock is separate from the capture date; refreshing the book does not advance it.

| Command after `python3 cobro/app.py` | Result |
| --- | --- |
| `clock --set 2026-11-09T12:00:00Z` | Set the shared UTC clock without running jobs |
| `tick --minutes 20` | Advance minute by minute and run due work |
| `run sync` | Consume available change and key-move feeds |
| `run remind --now` | Manual collections run for both brokers; `--broker birch` selects one |
| `run dispatch` | Deliver up to five approved drafts to the local outbox |
| `run crm_push` | Record detected payments in the sandbox CRM |
| `run summary` | Replace the saved daily KPIs |
| `approve DR-219` | Apply the same approval check as the web form |
| `interleave summary --at summary.after_broker --then summary --advance 5` | Replay a second metrics pass after five seconds |
| `crash summary --at summary.after_broker` | Stop a metrics pass at a checkpoint; exit 3 |
| `status --json` | Last returned health and details for all jobs |
| `summary --broker alder --currency=USD --json` | Last saved currency snapshot; filter optional |

Use the same `--state` when switching between the CLI and server. `GET /api/jobs` shows job health and `GET /api/summary?broker=alder` shows the latest metrics. `storage.py` owns persistence, `runtime.py` owns the clock and replay order, and `jobs/` holds each job. For a currency-specific snapshot, run `run summary --currency=USD` first. Omit the filter for the combined snapshot.
