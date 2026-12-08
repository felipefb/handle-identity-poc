# Replay customer.key v2

Selo: `customer.key@v2#28d8795b`. "Antes" = codigo original (`lab_pristine`), "depois" = codigo novo com esta versao da regra.

| Metrica | 2026-11-02 antes | 2026-11-02 depois | 2026-11-09 antes | 2026-11-09 depois |
|---|---|---|---|---|
| Clientes Cobro | 57 | 58 | 58 | 58 |
| Clientes lake weekly-customers | 64 | 58 | 65 | 58 |
| Lake weekly-reminders drafts_allowed alder/birch | 13/13 | 13/11 | 14/16 | 14/15 |
| Grupos cross-broker | 7 | 0 | 7 | 0 |
| Maior grupo | 11 | 5 | 11 | 5 |
| Grupos unidos so por nome (>=2) | - | 1 | - | 1 |
| Fila de revisao (ambiguous) | - | 0 | - | 0 |
| Notas ok/redir/orfas/mal ligadas/alertadas | - | 4/4/0/0/0 | - | 4/4/0/0/1 |
| Rascunhos ok/orfaos/mal ligados/alertados | - | 16/0/0/9 | - | 15/0/0/10 |
| Eval original falso merge/split | - | 0/6 | - | 0/6 |
| Eval ampliado falso merge/split/ausente | - | 0/1/0 | - | 0/1/0 |
| Membros com id diferente da data anterior | - | None | - | 1 |
| Domicilios (mesma corretora, mesmo endereco, clientes distintos) | - | 10 | - | 9 |
| Domicilios com mesmo nome (same_name_household) | - | 5 | - | 5 |

## Outcome por registro (antes = v1, que reproduz o codigo original; depois = v2)

Automatico = agrupado sem humano (por motivo). Separado com flag = documento nao pertence ao registro (`tax_id_not_owned`, relatorio de qualidade, nao fila). Revisao = fila humana.

| Categoria | 2026-11-02 antes | 2026-11-02 depois | 2026-11-09 antes | 2026-11-09 depois |
|---|---|---|---|---|
| **automatic** | 146 | 140 | 146 | 140 |
| **split_with_quality_flag** | 0 | 0 | 0 | 0 |
| **review** | 0 | 0 | 0 | 0 |
| **unresolved** | 0 | 6 | 0 | 6 |
| **inferred_tax_id** | 0 | 25 | 0 | 26 |
| auto:name_address_match | 0 | 2 | 0 | 2 |
| auto:name_birth_date | 0 | 7 | 0 | 6 |
| auto:name_birth_matches_documented_record | 0 | 20 | 0 | 21 |
| auto:name_matches_tax_group | 9 | 0 | 10 | 0 |
| auto:name_only | 8 | 0 | 8 | 0 |
| auto:tax_id_fit | 0 | 94 | 0 | 94 |
| auto:tax_id_initials_fit_no_date | 0 | 14 | 0 | 14 |
| auto:tax_id_reassigned_by_fit | 0 | 3 | 0 | 3 |
| auto:tax_ok | 129 | 0 | 128 | 0 |
| flags de qualidade | - | {'tax_id_not_owned': 3, 'tax_id_reassigned': 3} | - | {'tax_id_not_owned': 3, 'tax_id_reassigned': 3} |

## Impacto nos lembretes (v1 x v2)

Permitidos = elegiveis menos pausa (igual ao lake `drafts_allowed`). Bloqueado DNC = o gate do Cobro recusa. Destinatario alterado = contato diferente do que v1 usaria para os mesmos recibos. Revisao = algum membro esta na fila.

| Data | Corretora | Elegiveis v1/v2 | Pausa | Permitidos | Bloqueados DNC | Destinatario alterado | Revisao | Enviaveis |
|---|---|---|---|---|---|---|---|---|
| 2026-11-02 | alder | 13/13 | 0/0 | 13/13 | 0/0 | 0/5 | 0/0 | 13/13 |
| 2026-11-02 | birch | 13/11 | 0/0 | 13/11 | 1/3 | 0/4 | 0/0 | 12/8 |
| 2026-11-09 | alder | 14/14 | 0/0 | 14/14 | 1/2 | 0/4 | 0/0 | 13/12 |
| 2026-11-09 | birch | 16/15 | 0/0 | 16/15 | 2/5 | 0/5 | 0/0 | 14/10 |

## Decomposicao (waterfall) 2026-11-02: 146 registros, 22 sem data de nascimento

| Passo | Clientes | Delta | Membros afetados | Afetados sem data | Exemplos |
|---|---|---|---|---|---|
| baseline DN-7 (= v1) | 57 |  | 0 | 0 |  |
| escopo por corretora | 64 | 7 | 37 | 6 | aurora/alder/CLI-561732, aurora/alder/CLI-675726, aurora/alder/CLI-690108, aurora/alder/CLI-763599, aurora/alder/CLI-926906, aurora/alder/CLI-993752 ... |
| documento valido (placeholder/digito errado = sem documento) | 68 | 4 | 12 | 0 | aurora/alder/CLI-561732, aurora/alder/CLI-675726, aurora/alder/CLI-690108, aurora/birch/CLI-168006, aurora/birch/CLI-297365, aurora/birch/CLI-385437 ... |
| fallback por nome exige data de nascimento | 73 | 5 | 8 | 6 | aurora/alder/CLI-917602, aurora/birch/CLI-702899, brujula/alder/AL-50939, brujula/alder/AL-64524, brujula/alder/AL-93262, brujula/birch/BI-17679 ... |
| conferencia documento x nome/data (13.3) | 60 | -13 | 72 | 8 | aurora/alder/CLI-147603, aurora/alder/CLI-324848, aurora/alder/CLI-405838, aurora/alder/CLI-561732, aurora/alder/CLI-620288, aurora/alder/CLI-652492 ... |
| + nome+endereço (13.5) | 58 | -2 | 6 | 2 | aurora/alder/CLI-226122, aurora/birch/CLI-632100, brujula/alder/AL-30461, brujula/birch/BI-18195, crm/alder/C-3817, crm/birch/C-8152 |

Lista completa de membros por passo: `replay_v2.json` -> `waterfall`.

## Decomposicao (waterfall) 2026-11-09: 146 registros, 22 sem data de nascimento

| Passo | Clientes | Delta | Membros afetados | Afetados sem data | Exemplos |
|---|---|---|---|---|---|
| baseline DN-7 (= v1) | 58 |  | 0 | 0 |  |
| escopo por corretora | 65 | 7 | 37 | 6 | aurora/alder/CLI-561732, aurora/alder/CLI-675726, aurora/alder/CLI-690108, aurora/alder/CLI-763599, aurora/alder/CLI-926906, aurora/alder/CLI-993752 ... |
| documento valido (placeholder/digito errado = sem documento) | 69 | 4 | 12 | 0 | aurora/alder/CLI-561732, aurora/alder/CLI-675726, aurora/alder/CLI-690108, aurora/birch/CLI-168006, aurora/birch/CLI-297365, aurora/birch/CLI-385437 ... |
| fallback por nome exige data de nascimento | 74 | 5 | 8 | 6 | aurora/alder/CLI-917602, aurora/birch/CLI-702899, brujula/alder/AL-50939, brujula/alder/AL-64524, brujula/alder/AL-93262, brujula/birch/BI-17679 ... |
| conferencia documento x nome/data (13.3) | 60 | -14 | 75 | 8 | aurora/alder/CLI-147603, aurora/alder/CLI-324848, aurora/alder/CLI-405838, aurora/alder/CLI-561732, aurora/alder/CLI-620288, aurora/alder/CLI-652492 ... |
| + nome+endereço (13.5) | 58 | -2 | 6 | 2 | aurora/alder/CLI-226122, aurora/birch/CLI-632100, brujula/alder/AL-30461, brujula/birch/BI-18195, crm/alder/C-3817, crm/birch/C-8152 |

Lista completa de membros por passo: `replay_v2.json` -> `waterfall`.
