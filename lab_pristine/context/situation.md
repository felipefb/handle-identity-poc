# Situation

Five engineers and a lead work in two groups: extraction and product. There is no platform team. Support and carrier breakage take about 60% of engineering time. About 40% is available for new work, or roughly 52 person-weeks over six months including the lead's contribution. Estimates in the draft backlog are total team effort, not elapsed weeks.

The integration engine already emits typed observations. It keeps an append-only ledger and source evidence. The system-of-record product consumes these observations. A data-quality loop runs in the warehouse. These systems exist; this exercise does not ask you to replace them.

Production runs on TypeScript, Postgres and Google Cloud. Raw captures land before the engine formalizes them;
the product consumes the resulting records. Most rules still live in code, so changing one often touches
several places. Late carrier corrections are not handled well yet. Many changes are written by coding
agents, and the team needs quality checks it can maintain at that pace. The lab uses Python for convenience,
not as a stack requirement.

Broker notes, do-not-contact flags and reminder history hang on the customer id today. Each broker is a separate customer of ours. One broker must never learn through us what another broker holds.

Operations can normally check about one draft in five. The first action under consideration is a payment reminder; no agent sends one today. The stated year-end target is “90% of the book covered.”

A standing team rule bars external reads until the false-merge rate is measured.

The attached export includes two carrier sources and the broker's CRM. The CRM also has rows for carriers outside those exports. The snapshots are dated 2 and 9 November 2026. They are delivered observations, not queries against live carriers.

A pilot broker starts using Cobro next month. Over the following six months we expect many more carriers, mostly onboarded through agents. The current applications are supplied so you can trace the product behavior without rebuilding the integration engine.
