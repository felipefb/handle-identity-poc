# DN-8: Layers and model

Draft by the platform engineer, 12 November 2026.

I would keep three layers: raw captures (`captures/` and `fixtures/`) as delivered;
formalized records (`cobro/pipeline.py`) with source and broker scope; and the product,
which holds screens, jobs and broker additions. Product writes should leave the captures alone.

A dataset graduates into an object type when it has a deterministic key, a named owner,
its rules in one maintained home and a named consumer. The receipts worklist is our first consumer.

## Object and link types

Party describes a person or organization. Policy describes the carrier agreement. Receipt
holds a charge and its currency. Contract groups the sections of a bundled agreement.

A customer's key is the DN-7 hash of its sorted member keys, so it survives a refresh.
`Policy.customer_id` is the customer relationship; no role link is needed.

The links are Party **holds** Policy, Contract **insures** Party, and Party **pays** Receipt.
Contract can include several lines; a charge is counted once even when its contract has several sections.

## Action types and rules

- **SendReminder** needs an open receipt, a positive amount, a contact, and a recipient whose name
  is not on the do-not-contact list. It records the selected receipt and delivery outcome.
- **MergeParties** needs compatible broker scope, supporting evidence and an operator's reason;
  it preserves the source members.
- **ApplyPayment** needs carrier settlement evidence, amount and currency; a broker report
  remains a separate assertion until confirmed.

A receipt is paid when Aurora reports either LIQUIDADO or EM_CONCILIACAO.
Overdue is maintained in `cobro/rules.json`; every screen reads it.
The product should record which action changed a view so the desk can explain it later.
