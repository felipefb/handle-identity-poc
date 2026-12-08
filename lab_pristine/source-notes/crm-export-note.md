# Broker CRM export note

The spreadsheet export is comma-separated UTF-8 CSV, one directory per broker. These are broker-entered observations, not confirmations from a carrier.

`contacts.csv`: `contact_id`, `full_name`, `tax_id`, `birth_date`, `email`, `phone`, `company_name`, `type`, `do_not_contact`, `updated_at`. Names often use “SURNAME SURNAME, Given”; some rows retain given names first. Birth dates use day/month/year. `type` is `person` or `company` when known. `do_not_contact` is `Y`, `N` or blank; `updated_at` is the date the broker last edited the row.

`policies.csv`: `contact_id`, `carrier`, `policy_number`, `relationship`, `note`, `premium`, `currency`. The spreadsheet strips leading zeros from policy numbers. `relationship` is `client`, `insured`, `payer` or blank, entered by the broker. A CRM relationship is not a carrier confirmation of contractual roles.

`activities.csv`: `activity_id`, `date`, `contact_id`, `carrier`, `policy_number`, `receipt_ref`, `type`, `text`. Dates use ISO format. Types are `call`, `email`, `note` and `payment_claim`. A payment claim records what the client told the broker. `receipt_ref` points to the carrier receipt within that broker account. Policy numbers have the same spreadsheet formatting issue as the policy book.

Premium and currency are what the broker entered; some cells are blank and some differ from the carrier. Do not infer a currency conversion.
