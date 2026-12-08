# Aurora export guide

UTF-8 semicolon CSV, day/month/year dates, decimal commas, BRL currency. Identifiers are strings.
Every row has `corretora`, the broker account.

`pessoas.csv`: `ref`, `nome`, `documento`, `data_nascimento`, `email`, `telefone`, `endereco`, `tipo`.
Names put given names first. Empty fields were not supplied.

`apolices.csv`: `numero_apolice`, `tomador_ref`, `segurado_ref`, `pagador_ref`, `ramo`, `situacao`,
`inicio_vigencia`, `fim_vigencia`, `moeda`, `premio_total`.
`tomador_ref` identifies a different contracting party when supplied; otherwise it is `segurado_ref`.
`segurado_ref` identifies the insured. `pagador_ref` identifies a different payer when supplied.
`premio_total` is the contracted premium.

| Code | Meaning |
| --- | --- |
| PF | Person |
| PJ | Organization |
| ATIVA | Active policy |
| CANCELADA | Cancelled policy |
| AUTO | Motor |
| FROTA | Fleet |
| RESIDENCIAL | Home |
| VIDA | Life |
| ACIDENTES | Personal accident |
| EMPRESARIAL | Commercial |
| COLETIVO | Group |
| EM_ABERTO | Open charge |
| LIQUIDADO | Paid charge |
| EM_CONCILIACAO | Charge under reconciliation |
| CANCELADO | Cancelled charge |
| A DEFINIR | Amount not yet set |

`cobrancas.csv`: `numero_apolice`, `numero_parcela` (installment sequence), `id_cobranca` (charge reference),
`valor_parcela`, `moeda`, `status_cobranca`, `vencimento`, `data_pagamento`, `revisao`.
An empty `vencimento` or `data_pagamento` was not supplied. `revisao` is the charge revision.
A full export can omit an earlier receipt; absence alone does not explain why.
