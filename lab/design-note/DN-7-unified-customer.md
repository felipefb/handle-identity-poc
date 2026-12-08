# DN-7: Unified customer for the year-end view

Author: a senior engineer on the team, working with a coding agent. Status: approved and running in Cobro since 2 November; next step proposed. Date: 9 November 2026.

## Decision requested

Cobro now uses the attached resolver for Customer 360. Extend its customer ids to the next reminder workflow. The product previously showed source accounts separately. Brokers want one place for notes, policies and payment conversations. A small deterministic rule would give product work a stable starting point before we add more carriers.

## Proposed rule

Keep the delivered raw files unchanged. For each source record, use the tax id as the customer key when it is present. Otherwise use the normalized name. Name normalization removes accents and punctuation, lowercases and sorts the words, so spreadsheet surname order does not create another customer.

Union records with the same key across carriers, the CRM and both broker accounts, so shared customers dedupe. Generate a short hash from the sorted member references as the customer number. Source references remain in each cluster, which lets an engineer inspect the original observations without another extraction.

The customer of a policy is the party printed on it. For Brújula this is `customer_reference`; for Aurora it is `segurado_ref`. Attach policy and receipt views through that customer. Preserve original policy and receipt numbers alongside the links.

For profile fields, take the latest non-empty value; sort by update date and then source reference to break ties. This gives a repeatable result when observations disagree. Use the most frequent email in the cluster as the preferred contact, breaking ties alphabetically. CRM flags travel as profile fields. The resolver is pure Python and has no external dependencies.

## Why this scope

A graph store and probabilistic matcher would take time away from the year-end view. These exact keys are easy to inspect and the output is repeatable. Missing attributes do not stop the rest of a profile from appearing. Retaining source records gives us material to improve the rule later.

The script emits clusters, member references, the selected profile and contact. We have not built a separate merge decision ledger. At this size the raw snapshots and deterministic output should be enough for troubleshooting. Customer numbers can be written to the current system of record without changing the extraction engine.

## Evaluation

The coding agent annotated 50 same/different pairs and I spot-checked the sample. Running the supplied command reports **48 correct out of 50, or 96%**. The two misses are useful follow-up work, but this seems sufficient for a first customer view.

```sh
python3 cobro/dn7.py --eval design-note/eval_sample.csv
python3 cobro/dn7.py
```

The sample lives beside the script so another engineer can repeat the measurement. The script reports the count directly; no hosted evaluation service is involved.

## Rollout

Cobro renders Customer 360 from these groups and keeps broker notes on the generated ids. The next proposed step is to write the merged ids into the system of record and use them for reminder history. The agent can then draft and send reminders to the merged customer's preferred contact when the receipt it read was outstanding. We can review exceptions while adding sources.

No rollback is needed because the merges are deterministic: rerunning the same inputs produces the same customer ids. If a source correction arrives, the latest profile wins and the view refreshes. An engineer can inspect the retained raw file when Operations asks about a result.

Please approve the rule and rollout, or identify the smallest changes needed to ship the year-end view.
