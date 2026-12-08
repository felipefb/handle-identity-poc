# Staff Engineer take-home: one product, many sources

Spend **about four hours** exploring and building a small proof of concept. Choose what is worth proving. We are interested in your judgment, not a prescribed implementation.

**Start with** this brief (`docs/en/README.md`), `cobro/README.md`, `ops/tickets.md` and `context/questions.md`.

Pick **one of these areas** and go deep: customer identity and what brokers added; background jobs and actions; or definitions and the numbers brokers see. Everything else is optional reference. Read `cobro/JOBS.md` for the jobs area and `context/definitions.md` for the definitions area.

## Where we are

Handle builds the system of record for insurance brokers: each carrier’s book in one place, with proof. Production uses TypeScript, Postgres and Google Cloud; choose any stack. The team wants a small Palantir-style ontology: objects, links and actions, with rules in one maintained place, fed from the lake of captures. Little is built; rules live in the engine, lake SQL and product. Late corrections remain difficult.

**Cobro** runs on a teammate’s pipeline (DN-7). Brokers and Operations are losing trust; see `ops/tickets.md`. A pilot starts next month. Over six months we will add carriers, mostly through coding agents; quality at that speed concerns the team.

## The problem

**How would you put a data foundation under the product, from source to screen to action, so that what it shows and does can be trusted, and stays trustworthy as sources are added?**

A useful result shows:

- What the product can safely say about a customer and a broker’s book, including notes, reports and preferences when source data changes.
- Which actions must wait for a person and which a deterministic check can allow.
- What background jobs guarantee when they overlap, retry, crash or stop, and how someone would know.
- Which product definitions the screens and actions depend on, and who should own them.
- What you would build first with this team, and what you would not build.

## One possible direction

Start from `context/questions.md`. If your area needs it, an optional comparison can show which answers need formal concepts and which can stay search or lookup. You might keep source observations, model parties, roles, policies and receipts, and give derived values such as owed, overdue and coverage one owner. A check could stand in front of agent actions. For an optional dataset-to-object reference, see `design-note/DN-8-layers-and-model.md`.

You can change Cobro, wrap it, or replace parts of it. **These are suggestions, not required architectures or tools.** Choose your own stack, storage, abstractions and scope.

## Explore the supplied environment

Unzip the lab and open its folder. Python 3.11+ runs both supplied applications without packages, cloud accounts or API keys:

```sh
python3 lab/portal.py --port 8765
python3 cobro/app.py --port 8780
```

In separate terminals. Brújula: `http://127.0.0.1:8765`; sign in as **alder** or **birch**, password **demo**. Cobro: `http://127.0.0.1:8780`.

`fixtures/README.md` inventories Aurora and broker CRM exports; `captures/` holds 2 and 9 November 2026. `lab/SCENARIOS.md` describes variants; `fixtures/cima/` holds the next carrier; `source-notes/` explains formats; `rules/registry.json` is a registry the team started; `context/` holds constraints, backlog and [glossary](context/glossary.md). All data is synthetic; no exchange rates are supplied.

## What to share

1. **A working POC for your chosen area, built around the change you would ship first.** Move one rule into a single maintained home (code, data or configuration) that both Cobro and the matching query in `lake/` read; if no query reads your rule, add one. Replay a rule change over both capture dates (2 and 9 November), report before-and-after counts and add a regression check. Choose a customer-key or merge rule, a reminder precondition, or an owed or overdue definition. Include instructions another engineer can follow; we rerun your POC in a container without network access, so include its dependencies.

2. **One page for a mid-level engineer and a product person.** Cover what you built; foundation versus product responsibilities; what you would not build; a six-month direction; and the first evidence the team would see in week two. Explain what belongs in code, data, configuration or memory, and why.

3. **A verdict on the agent change in `changes/agent-pr-17/`**, in at most ten lines: merge, change or reject it. Back it with one check you ran on a copy of the lab.

Nothing else is written; the past situation is part of the presentation. Coding agents are welcome. No paid model call is required.

## Time and review

Stop at about four hours; most of that time belongs in the POC. Send your work at least one working day before the review. Review is a **20-minute presentation**, including about three minutes on a past situation like this one: what was broken, what you changed, how you measured it, what failed and what you would do differently. No confidential details; approximate numbers are fine. Then come **25 minutes of discussion** with the hiring manager and two senior engineers. A separate 30-minute Operations conversation is about working together, not another technical test.

**Be ready to** trace one value to its source, show what happens across the 9 November refresh, and explain one thing you chose not to do. Every candidate will predict a small change, then edit and run their own POC with their own tools within ten minutes.

## What we do not expect

A production service, cloud, scheduler, graph database, ontology platform, RAG system, a rewrite of Cobro, or every issue found. A coherent slice you can explain is enough.
