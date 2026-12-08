# RUNBOOK — regra `customer.key` (identidade do cliente)

> Também em inglês (`RUNBOOK.en.md`) e espanhol (`RUNBOOK.es.md`).

## 1. O único lugar para mudar a regra

Arquivo `lab/rules/registry.json`, entrada `"id": "customer.key"`:

- `active`: qual versão vale (`v1` = comportamento antigo do DN-7, `v2` = regra nova).
- `versions.v2.*`: os parâmetros. Os mais úteis numa conversa:
  - `name_fallback.requires_birth_date`: só junta registros sem documento se nome **e** data de nascimento baterem.
  - `scope`: `broker` (corretoras nunca se juntam) ou `global`.
  - `tax_id.placeholders`, `tax_id.validate_check`: o que conta como documento válido.
  - `tax_id_fit` (adendo 13.3): confere o documento com o nome e a data de nascimento. O formato do documento do exercício é: 2 letras = inicial de cada sobrenome, 6 dígitos = nascimento `AAMMDD` (`lab/source-notes/tax-id-format.md`).
    - `on_initials_mismatch`: `drop_tax_flag` (as iniciais não batem: o documento é de outra pessoa; o registro sai do grupo e entra no relatório de qualidade `tax_id_not_owned`) ou `keep`.
    - `on_date_mismatch`: `reassign_or_review` (iniciais batem e data não: se existe outro documento da mesma corretora que bate por completo, o registro vai para ele; se não existe, vai para a fila de revisão), `review` ou `keep`.
    - `on_missing_date_initials_fit`: `join_if_same_name` (sem data, iniciais batem e o nome normalizado é igual ao do dono: junta) ou `review`.
    - `infer_tax_from_name_birth`: registro sem documento com mesmo nome e data de um registro cujo documento bate entra no grupo. O documento vira o campo derivado `inferred_tax_id` (com `from_member` e `rule_version`). O campo bruto da fonte nunca é alterado.
    - `surname_particles`, `single_surname_letter`, `organization_kinds`: como as iniciais são calculadas.
  - `address` (adendo 13.5): o endereço **confirma, nunca junta sozinho**. Campos de origem: Brújula `address`, Aurora `endereco` (CRM não tem). Normalização `address_norm.v1`: sem acento, minúsculas, espaços e pontuação colapsados.
    - `name_address_match`: registro sem documento próprio (sem documento, documento inválido ou `tax_id_not_owned`) com nome **e** endereço normalizados iguais aos de um registro da mesma corretora cujo documento bate por completo, e sem data de nascimento conflitante (ausente pode; presente tem que ser igual) → entra nesse cliente, reason `name_address_match`, `inferred_tax_id` com `via=name_address_match`. Precisa de exatamente um documento candidato. Casos: Clara (BI-18195 → AM860504Q) e Elena (AL-30461 → NG850519U); a flag `tax_id_not_owned` continua.
    - `households`: gera `evidence/households_<data>.json` (vínculo de domicílio, não identidade).
    - `enabled: false` desliga o bloco inteiro.

O código que interpreta esses parâmetros fica em `lab/rules/identity.py`. Cobro (`lab/cobro/dn7.py`, `pipeline.py`) e lake (`lab/lake/run.py` + `*.sql`) importam esse mesmo módulo. Não existe uma segunda cópia da regra.

Cada saída carrega um **selo** (`rule_version`), por exemplo `customer.key@v2#28d8795b`. O hash muda sempre que qualquer parâmetro muda, mesmo que o rótulo continue `v2`.

## 2. Comandos

| Alvo | Windows | Linux / container |
|---|---|---|
| tudo | `.\run.ps1 all` | `make all` ou `./run.sh all` |
| replay (antes/depois) | `.\run.ps1 replay` | `make replay` |
| regressão contra o golden | `.\run.ps1 check` | `make check` |
| testes | `.\run.ps1 test` | `make test` |
| rastrear um valor | `.\run.ps1 trace` (variáveis `CUSTOMER`, `AS_OF`, `RULE_VERSION`) | `make trace CUSTOMER="Joao Pedro da Costa Lima"` |
| checagem do PR-17 | `.\run.ps1 pr17` | `make pr17` |

No Windows, `run.ps1` define `TMP`/`TEMP` como `.scratch\tmp` (inside the repo folder), ou como o valor de `HANDLE_TMP`.

Container (sem rede):
```sh
docker build -t handle-identity .
docker run --rm --network none handle-identity
```

Saídas:
- `evidence/replay_v1.{json,md}` e `evidence/replay_v2.{json,md}`: contagens antes/depois por data de captura.
- `evidence/review_queue_<data>.json`: só a regra 6 do 13.3 (iniciais batem, data conflita e não há documento alternativo). Nos dados do lab fica vazia (era 38 antes do 13.3).
- `evidence/quality_flags_<data>.json`: relatório de qualidade da fonte (`tax_id_not_owned`, `tax_id_reassigned`). Não é fila de revisão: são documentos errados na origem para a corretora corrigir.
- `evidence/households_<data>.json`: clientes **distintos** da mesma corretora com o mesmo endereço normalizado (nunca cruza corretoras). `same_name_household=true` quando dois deles têm o mesmo nome normalizado (risco de lembrete para o parente errado; a proteção do lembrete é evolução, não está implementada). Em 2/11: 10 domicílios, 5 com mesmo nome; em 9/11: 9 e 5.
- `replay_v2.md` também traz: outcome por registro (v1 × v2), impacto nos lembretes (permitidos, bloqueados por não contatar/pausa, destinatário alterado, revisão) e a decomposição passo a passo (waterfall) da contagem de clientes. A lista completa de membros por passo está em `replay_v2.json` → `waterfall`; o outcome de cada registro está em `evidence/identity/records-<versão>-<data>.json`.
- `evidence/identity/`: grupos, alertas, notas, rascunhos, eval e `run.json` com hashes e chave de idempotência.
- `poc/state/identity/v2/ledger-<data>.json`: ledger de ids estáveis e redirecionamentos.

## 3. Editar a regra ao vivo (menos de 10 minutos)

1. Abra `lab/rules/registry.json` e troque `versions.v2.name_fallback.requires_birth_date` de `true` para `false`.
2. Rode `.\run.ps1 replay` e depois `.\run.ps1 check`. Leva uns 8 segundos.
3. Resultado esperado (medido em 2026-12-08):
   - Clientes caem de 58 para 54 nas duas datas (2/11 e 9/11), **iguais no Cobro e no lake**.
   - O selo muda para `customer.key@v2#92be8a5c`.
   - O check falha com exit 1 (28 diferenças). Três grupos passam a ser juntados só por nome, sem data: Sofía Castillo Mora (alder, 3 registros), Teresa Mendoza Solís (birch, 2) e Rodrigo Ferreira (birch, 3). Os grupos só por nome vão de 1 para 3. Os dois Carlos Medina Torres **continuam separados**, porque agora cada um herda um documento pela regra 2 do 13.3. Clara e Elena continuam juntadas por nome+endereço (`name_address_match` tem prioridade sobre o fallback por nome).
   - Para conferir a previsão antes de editar: o replay grava `waterfall` com os membros afetados por passo.
4. Volte para `true` e o check fica verde de novo.
5. Para aceitar uma mudança de propósito, depois da revisão humana: `python -I -X utf8 poc/checks/check_identity.py evidence/identity/summary.json poc/checks/expected_identity.json --write-golden`.

## 4. Cobro web

- Portas: `PORTAL_PORT=8780`, `COBRO_PORT=8781`. As portas originais do README do lab são outras; nesta máquina a 8765 está ocupada.
- No Windows, rode **sem** `-I` (com `-I` o Cobro perde o diretório do script) e com o estado fora de `lab/`:
  `python -X utf8 lab/cobro/app.py --port 8781 --state poc/state/cobro.sqlite`
- Antes de subir, confira se a porta está livre: `netstat -ano | findstr :8781`. No Windows um segundo servidor pode abrir a mesma porta sem dar erro, e as requisições vão para o processo antigo.
- Check sem abrir porta: `python -X utf8 poc/checks/check_cobro_web.py`. Ele faz o refresh para 9/11 e confere que as notas seguem o id estável e que a NOTE-103 aparece na faixa de alerta.

## 5. Rastrear um valor

`python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 --rule-version v1` mostra:
- o saldo exibido pelo Cobro;
- os recibos e as apólices;
- os registros membros, com arquivo e linha de captura;
- a chave calculada e o selo da regra.

Em v1, os 709.89 USD da Birch aparecem num cliente que também tem registros da Alder. Em v2 ficam separados por corretora: um cliente por corretora (antes do 13.3 eram 4). O registro Brújula sem documento mostra `inferred_tax_id=CL780624F`, de qual registro veio e o motivo (`name_birth_matches_documented_record`). Valores como `TBD` ou `A DEFINIR` aparecem como "desconhecido": o Cobro mostra 0.00 nesses casos.
