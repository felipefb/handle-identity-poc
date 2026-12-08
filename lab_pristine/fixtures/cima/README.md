# Cima: partial export field guide

This carrier arrives next month. Using it is optional. Each JSON line is a contract, including its parties and charges.
The file contains both account books. All amounts use decimal commas and their own denomination field.

`account` selects the broker account. `contract` is Cima's local contract number. `party_ref` is local to that account.
`effective_from` and `effective_until` are ISO dates. `written_premium` is the contracted premium.

| Code | Carrier meaning |
| --- | --- |
| TOMADOR | Party contracting the cover |
| SEGURADO | Party covered |
| PAGADOR | Party responsible for paying the charges |
| AUT | Private vehicle cover |
| FRT | A fleet schedule |
| PES | Personal protection |
| MULT | Multi-risk cover; `object_kind` SHOP is commercial premises, DWELLING is home cover |
| PAC | Casa e Auto package: private vehicle and dwelling sections under one contract |
| VIGENTE | Cover in force |
| SUSPENSO | Cover temporarily suspended |
| BAIXA | For FRT, this schedule was closed under a replacement fleet schedule; for other products, cover ended |
| AGUARDANDO | Charge awaiting payment |
| LIQUIDADA | Charge settled |

The carrier has not yet explained the charge codes `RV` and `AJ`. They appear in the sample as supplied.

For PAC, `premium_parts` lists the sections: `cover` uses the codes above, `object_kind` identifies the
insured object, and `written_premium` is that section’s premium in the contract’s denomination. The parts
sum to the contract’s written premium. Charges belong to the whole contract, not separately to each section.
