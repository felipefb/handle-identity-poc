# Payments squad definitions

Payments squad, v0.3, last reviewed 2026-09.

- **Customer:** the policyholder (tomador), who contracts the policy. The insured and payer are separate roles.
- **Owed:** open carrier receipts in their own currency, net of credit notes, within the selected broker's book. No exchange rates are supplied.
- **Overdue:** an open receipt whose due date plus the broker's grace days in `rules.json` is earlier than the date being considered.
- **Paid:** the carrier's settled state; reconciliation is not paid. The payment date is the carrier's payment date.
- **Team reports:** reports sit beside carrier status and never change that status or the owed amount.
- **Coverage:** carrier-held policies divided by distinct CRM policies for the broker, identified by carrier and policy number.

## Next discussion

If your area needs it, one optional comparison is formal concepts against search or lookup on
`questions.md`. Use supplied records to measure correct and unsupported answers, freshness
and cost (local timings or operation counts are enough). Explain the smallest set of concepts and rules
the team would maintain. Formal or informal is your choice; say what the team will maintain. No search service or separate comparison is required.
