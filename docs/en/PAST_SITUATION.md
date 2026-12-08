# Case Study — XP Inc. | Insurance Data Platform

Author's real case. No confidential details; approximate numbers. Total: 35 + 50 + 40 + 30 + 25 = 180 s.

### 1. Problem — 35 seconds
- Built an insurance data platform almost from scratch at XP Inc.
- Multiple insurance providers with different schemas, identifiers, and business rules.
- Recurring payment transactions could generate different identifiers, making it difficult to track the same policy over time.
- Fragmented customer, policy, revenue, payment, and cancellation information.
- Lack of a standardized and trusted source of data.

### 2. What We Built — 50 seconds
- Analyzed source systems, data structures, and provider-specific business rules.
- Designed a unified semantic model for customers, policies, products, payments, and cancellations.
- Implemented customer and policy identity resolution.
- Standardized ingestion, transformation, and financial reconciliation processes.
- Established integration standards for new insurance providers and adapted existing integrations.
- Centralized information into a reliable internal data platform.

### 3. How We Measured Success — 40 seconds

**Phase 1 — Data Standardization and Reliability**
- Financial reconciliation differences reduced from approximately 8% to 1%.
- Validated financial results against original insurance provider reports.
- Improved customer and policy matching, duplicate detection, and data completeness.
- Established consistent financial and operational business definitions.

**Phase 2 — Infrastructure Modernization**
- Introduced stronger automated data quality validations and monitoring.
- Improved data traceability, reprocessing, and error handling.
- Continued reducing residual inconsistencies through infrastructure modernization.
- Enabled revenue, cancellations, delinquency, and sales performance analytics.
- Supported operational automation based on standardized information.

### 4. What Failed — 30 seconds
- One challenge involved inconsistent identifiers across recurring payment transactions.
- Transaction-level identifiers could be incorrectly interpreted as unique policies, creating inconsistencies in policy counts.
- Financial totals could reconcile correctly while operational indicators remained inaccurate.
- Addressed the issue by separating transaction identity from policy identity and improving lifecycle validation rules.
- Learned that technical data quality alone does not guarantee business accuracy.

### 5. What I Would Do Differently — 25 seconds
- Use AI-assisted source profiling, schema mapping, and business rule documentation.
- Establish data contracts and automated quality controls earlier.
- Implement proactive anomaly detection and continuous monitoring.
- Maintain explicit, version-controlled business rules.
- Design the platform from the beginning to support intelligent agents and scalable automation.

### Key Takeaway
"Building a trusted data platform is not just about integrating systems. It's about establishing consistent customer identities, reliable financial information, and standardized business rules that enable analytics and intelligent automation."

### Connection to Handle
"My experience is closely related to Handle's challenges: consolidating insurance data from different providers, maintaining reliable customer and policy identities, ensuring financial accuracy, and creating a strong foundation for AI-driven operational automation."

### Bridge to the POC (optional, ~10 s)
| At XP | In the Handle POC |
|---|---|
| Transaction ids mistaken for policies; totals reconciled while counts were wrong | Cobro showed 58 customers before and after; the count was "right" while 7 customers mixed two brokers |
| Separated transaction identity from policy identity | Separated record identity (source member) from customer identity (stable id + redirect ledger); lost notes 3 → 0 |
| Explicit, version-controlled business rules | `customer.key` v1/v2 in `rules/registry.json`, stamped on every output, read by Cobro and lake |
| Data contracts and quality controls earlier | Replay over 2 and 9 Nov + regression check from day one; PR-17 shows the cost of not having them |
| Platform designed for agents | "The second layer does not work without the first": 9 reminders would go to the wrong recipient |
