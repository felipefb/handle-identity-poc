# Brújula export help

Each JSON file contains `carrier`, `broker`, `source_as_of` and `records`. `source_as_of` is the date the export was obtained. All money is USD. Amounts are decimal strings, except `TBD`, which means the amount is not established.

Customer rows: `customer_reference` identifies the carrier account record; `name`, `tax_id`, `birth_date`, `email`, `phone`, `address` and `kind` are captured attributes. Names put given names first. `kind` is `person` or `company` when supplied. A field may be missing or null. A record reference can change after account maintenance.

Policy rows: `policy_number`; `customer_reference` is the party that contracted the policy, or policyholder. `insured_name` is free text supplied only when the insured differs. `line_of_business`, `status`, `term_start`, `term_end`, `premium` and `currency` describe that contract. `active` and `cancelled` are the policy states in this export. Lines are `motor`, `fleet`, `home`, `health`, `accident`, `commercial` and `group`.

Receipt rows: `receipt_number` belongs to `policy_number`. `amount`, `currency`, `status`, `due_date` and `revision` describe the charge. `outstanding` means open; `paid` means paid; `cancelled` means cancelled. A status change raises the revision; a higher revision replaces the previous observation of that receipt. The export date does not mean every row changed on that date. A state can change in either direction.

References are local to the broker account. Matching reference strings from separate accounts do not identify the same record.

`premium` is the contracted policy total in the stated currency, not the amount currently owed. The capture log at `captures/<date>/status.json` lists each carrier and broker result: `ok`, `failed` with a reason, or `code_required`. Its `source_as_of` is the date of the available source capture, distinct from the attempted run date. A later folder can contain the last available records.

Some receipts include a carrier-printed `grace_end` and a `paid_on` date. An absent cell does not supply a date. Incremental receipt updates and customer assignments are also supplied in `fixtures/feed/`, ordered by `seq` and available at the stated UTC time.
