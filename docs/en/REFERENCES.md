# References

Grouped by the POC decision each reference supports. Every URL below came up in a web search run while preparing this document (December 2026). None were made up. Takeaways come from the official pages or their search snippets. Where a point comes from a secondary source, the entry says so.

## 1. Ontology: objects, links, actions

| # | Reference | Org / author, year | Takeaway | Supports |
|---|---|---|---|---|
| 1 | [Ontology overview](https://palantir.com/docs/foundry/ontology/overview/) | Palantir | Maps datasets to object types, properties, link types and action types. | Using the object/link/action vocabulary for Customer, Policy, Installment and Carrier. |
| 2 | [Ontology core concepts](https://palantir.com/docs/foundry/ontology/core-concepts/) | Palantir | An action type is a transaction that changes objects or links according to defined logic. | State changes go only through named actions with preconditions, never direct edits. |
| 3 | [Action types overview](https://www.palantir.com/docs/foundry/action-types/overview/) | Palantir | Actions bundle validation (submission criteria) with edits. | Putting the reminder precondition on the action, not in the UI. |
| 4 | [Object and link types reference](https://palantir.com/docs/foundry/object-link-types/type-reference/) | Palantir | A link type is the schema of a relationship between two object types. | Customer to Policy to Installment links. |
| 5 | [Cube data modeling concepts](https://docs.cube.dev/docs/data-modeling/concepts) | Cube | Cubes represent business entities, with measures, dimensions and views over them. | An alternative way to define entities and metrics once for every consumer. |

## 2. One rule in one home (semantic layer, defined once)

| # | Reference | Org / author, year | Takeaway | Supports |
|---|---|---|---|---|
| 6 | [About MetricFlow](https://docs.getdbt.com/docs/build/about-metricflow) | dbt Labs | Metrics are defined once in YAML and MetricFlow generates the SQL for every consumer. | A single rule definition that both the app and the `lake/` SQL read. |
| 7 | [dbt Semantic Layer](https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-semantic-layer) | dbt Labs | Defines metrics centrally so that all downstream tools agree. | Why "owed/overdue" must not be redefined in each consumer. |
| 8 | [Policy Language (Rego)](https://openpolicyagent.org/docs/policy-language) | Open Policy Agent | A declarative, Datalog-inspired language that evaluates rules over JSON. | Keeping rules as data or declarations rather than scattered `if` statements. Also relevant to agent gating (section 6). |

## 3. Time, captures and replay

| # | Reference | Org / author, year | Takeaway | Supports |
|---|---|---|---|---|
| 9 | [Bitemporal History](https://www.martinfowler.com/articles/bitemporal-history.html) | Martin Fowler, 2021 | Separates actual history from record history. Record history stays append-only. Use bitemporality only when needed. | Tagging every row with `captured_at` and replaying 2 Nov and 9 Nov as of each capture. |
| 10 | [Temporal Patterns](https://martinfowler.com/eaaDev/timeNarrative.html) | Martin Fowler | Patterns for answering "what was the value on date X". | "As-of" queries over carrier captures. |
| 11 | [Event Sourcing](https://martinfowler.com/eaaDev/EventSourcing.html) | Martin Fowler, 2005 | Store changes as a sequence of events so you can rebuild state for any point in time. | Treating captures as immutable inputs and deriving state from them. |
| 12 | [Developing Time-Oriented Database Applications in SQL](https://smsf.cs.arizona.edu/~rts/tdbbook.pdf) | Richard T. Snodgrass, 1999 | The standard text on valid time and transaction time in plain SQL. The search did not confirm whether this hosted copy is authorized by the author. | SQL shape of the as-of queries in the lake. |
| 13 | [Designing Data-Intensive Applications](https://www.oreilly.com/library/view/designing-data-intensive-applications/9781491903063/) | Martin Kleppmann, O'Reilly, 2017 | Derived data, batch reprocessing, idempotence and exactly-once trade-offs. | Treating the lake as derived data that can be rebuilt from raw captures. |

## 4. Ingestion: entity resolution, money and data contracts

| # | Reference | Org / author, year | Takeaway | Supports |
|---|---|---|---|---|
| 14 | [Fellegi-Sunter model (Splink topic guide)](https://moj-analytical-services.github.io/splink/topic_guides/theory/fellegi_sunter.html) | UK Ministry of Justice | Probabilistic matching combines per-field evidence (Bayes factors). | The customer merge rule. Start with a deterministic key and escalate ambiguous matches instead of guessing. |
| 15 | [Splink: open-source probabilistic record linkage at scale](https://www.gov.uk/government/publications/joined-up-data-in-government-the-future-of-data-linking-methods/splink-mojs-open-source-library-for-probabilistic-record-linkage-at-scale) | UK Government | Parameters estimated with EM. Used in production linkage. | Shows what to do if the deterministic key turns out to be insufficient. |
| 16 | [Python `decimal` module](https://docs.python.org/3/library/decimal.html) | Python Software Foundation | `quantize` with an explicit rounding mode for money. Do not use floats. | Parsing BRL "1.234,56" and USD values into `Decimal`, with explicit currency. |
| 17 | [Driving Data Quality with Data Contracts](https://www.oreilly.com/library/view/driving-data-quality/9781837635009/) | Andrew Jones, Packt, 2023 | A contract is an API between data producer and consumer. | Per-source contracts (portal JSON, CSV export, CRM CSV) checked at the edge. |
| 18 | [Data Contracts](https://martinfowler.com/articles/data-contracts.html) | martinfowler.com | Practical data contracts using ODCS. | Contract file format for each carrier source. |
| 19 | [Open Data Contract Standard](https://bitol-io.github.io/open-data-contract-standard/latest/standard) | Bitol / Linux Foundation AI & Data | A YAML standard covering schema, quality rules and SLA. | Optional schema for contracts. The POC stays stdlib-only. |

## 5. Regression checks and before/after counts

| # | Reference | Org / author, year | Takeaway | Supports |
|---|---|---|---|---|
| 20 | [Add data tests to your DAG](https://docs.getdbt.com/docs/build/data-tests) | dbt Labs | Generic tests (`unique`, `not_null`, `relationships`, `accepted_values`). `unique` ignores NULLs. | Invariant checks on merged customers and installments. |
| 21 | [Expectation (Great Expectations)](https://docs.greatexpectations.io/docs/terms/expectation) | Great Expectations | Expectations are assertions about data, not code. Checkpoints run them. | Framing checks as declarative expectations run on every replay. |
| 22 | [Characterization test](https://en.wikipedia.org/wiki/Characterization_test) | Wikipedia | Golden master tests detect unwanted changes but do not prove correctness. | Snapshotting before/after counts per capture and failing on any unexplained diff. |
| 23 | [Regression, characterization and approval tests](https://dev.to/nicoespeon/what-s-the-difference-between-regression-tests-characterization-tests-and-approval-tests-2jf3) | Nicolas Carlo | Approval, characterization and snapshot testing are the same technique. Volatile fields must be scrubbed. | Reviewed and approved evidence files in `evidence/`. |

## 6. Gating coding-agent actions

| # | Reference | Org / author, year | Takeaway | Supports |
|---|---|---|---|---|
| 24 | [LLM06:2025 Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) | OWASP GenAI | Root causes are excessive functionality, permissions or autonomy. Mitigations are least privilege and human approval for high-impact actions. | Threat model for agents touching customer and money data. Deterministic checks before accepting an agent's change. |
| 25 | [LLM03:2026 Excessive Agency](https://genai.owasp.org/llm2026/llm032026-excessive-agency/) | OWASP GenAI, 2026 | Moved up to #3 in 2026, now framed around agentic tool misuse. | The same gating applies to current agent setups. |

## 7. Background job guarantees (overlap, retry, crash)

| # | Reference | Org / author, year | Takeaway | Supports |
|---|---|---|---|---|
| 26 | [Distributed Periodic Scheduling with Cron](https://sre.google/sre-book/distributed-periodic-scheduling/) | Google SRE book, 2016 | Skipping a run versus running it twice is a per-job decision. Record state before launching so a crash can be reconciled. | Overlap policy (skip if running) and crash recovery for the replay and reminder jobs. |
| 27 | [Data Processing Pipelines](https://sre.google/sre-book/data-processing-pipelines/) | Google SRE book, 2016 | Thundering-herd and pipeline-stall failure modes. | Jitter and backoff on job retries. |
| 28 | [Designing robust and predictable APIs with idempotency](https://stripe.com/blog/idempotency) | Stripe, 2017 | Idempotency keys make retries safe. | Deterministic key per (job, capture_date, rule_version) so retried runs do not duplicate reminders. |
| 29 | [Idempotent requests](https://docs.stripe.com/api/idempotent_requests) | Stripe | The first result is stored and returned for any retry with the same key. | Persisting job results keyed by idempotency key. |
| 30 | [Implementing Stripe-like idempotency keys in Postgres](https://brandur.org/idempotency-keys) | Brandur Leach | Atomic phases and recovery points in a relational database. | Crash-safe job steps in SQLite or Postgres. |
| 31 | [Pattern: Transactional outbox](https://microservices.io/patterns/data/transactional-outbox) | Chris Richardson | Write state and outgoing messages in one transaction. Gives at-least-once delivery, so consumers must be idempotent. | Reminder emission is never "sent but not recorded". |
| 32 | [Retry policies](https://docs.temporal.io/encyclopedia/retry-policies) | Temporal | Activities retry with exponential backoff by default. Workflows do not retry by default. | Retry policy design. Bounded retries for side-effecting steps. |
| 33 | [Why making every Activity idempotent doesn't make your Workflow idempotent](https://temporal.io/blog/idempotent-workflows-temporal) | Temporal | Idempotency has to hold end to end, not only per step. | Testing the whole replay for idempotency (run twice, expect identical output). |
| 34 | [How to implement a database job queue using SKIP LOCKED](https://vladmihalcea.com/database-job-queue-skip-locked) | Vlad Mihalcea | `FOR UPDATE SKIP LOCKED` lets workers claim jobs without overlapping. | Overlap prevention if the system moves from a file lock to Postgres. |
