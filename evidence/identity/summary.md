# Replay customer.key v1

Selo: `customer.key@v1#b7bfe05e`. "Antes" = codigo original (`lab_pristine`), "depois" = codigo novo com esta versao da regra.

| Metrica | 2026-11-02 antes | 2026-11-02 depois | 2026-11-09 antes | 2026-11-09 depois |
|---|---|---|---|---|
| Clientes Cobro | 57 | 57 | 58 | 58 |
| Clientes lake weekly-customers | 64 | 57 | 65 | 58 |
| Lake weekly-reminders drafts_allowed alder/birch | 13/13 | 13/13 | 14/16 | 14/16 |
| Grupos cross-broker | 7 | 7 | 7 | 7 |
| Maior grupo | 11 | 11 | 11 | 11 |
| Grupos unidos so por nome (>=2) | - | 5 | - | 5 |
| Fila de revisao (ambiguous) | - | 0 | - | 0 |
| Notas ok/redir/orfas/mal ligadas/alertadas | - | 4/0/0/0/0 | - | 3/1/2/0/0 |
| Rascunhos ok/orfaos/mal ligados/alertados | - | 25/0/0/0 | - | 24/1/0/0 |
| Eval original falso merge/split | - | 0/2 | - | 0/2 |
| Eval ampliado falso merge/split/ausente | - | 21/12/0 | - | 21/12/0 |
| Membros com id diferente da data anterior | - | None | - | 6 |
| Domicilios (mesma corretora, mesmo endereco, clientes distintos) | - | - | - | - |
| Domicilios com mesmo nome (same_name_household) | - | - | - | - |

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

