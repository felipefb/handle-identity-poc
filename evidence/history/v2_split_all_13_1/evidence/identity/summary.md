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
| Eval ampliado falso merge/split/ausente | - | 18/1/0 | - | 18/1/0 |
| Membros com id diferente da data anterior | - | None | - | 6 |

# Replay customer.key v2

Selo: `customer.key@v2#ea7c1d7d`. "Antes" = codigo original (`lab_pristine`), "depois" = codigo novo com esta versao da regra.

| Metrica | 2026-11-02 antes | 2026-11-02 depois | 2026-11-09 antes | 2026-11-09 depois |
|---|---|---|---|---|
| Clientes Cobro | 57 | 85 | 58 | 86 |
| Clientes lake weekly-customers | 64 | 85 | 65 | 86 |
| Lake weekly-reminders drafts_allowed alder/birch | 13/13 | 13/13 | 14/16 | 14/17 |
| Grupos cross-broker | 7 | 0 | 7 | 0 |
| Maior grupo | 11 | 4 | 11 | 4 |
| Grupos unidos so por nome (>=2) | - | 5 | - | 5 |
| Fila de revisao (ambiguous) | - | 37 | - | 38 |
| Notas ok/redir/orfas/mal ligadas/alertadas | - | 4/4/0/0/0 | - | 4/4/0/0/1 |
| Rascunhos ok/orfaos/mal ligados/alertados | - | 16/0/0/9 | - | 15/0/0/10 |
| Eval original falso merge/split | - | 0/9 | - | 0/9 |
| Eval ampliado falso merge/split/ausente | - | 0/1/0 | - | 0/1/0 |
| Membros com id diferente da data anterior | - | None | - | 2 |

