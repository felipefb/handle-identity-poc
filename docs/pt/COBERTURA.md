# Cobertura do enunciado

Fonte: `docs/staff-engineer-takehome/README.md`. Status: **feito**, **parcial** ou **não feito**. Comandos a partir da raiz do repositório (Windows: `.\run.ps1 <alvo>`; Linux/container: `make <alvo>`).

## Entregas

| Requisito | Status | Evidência / comando |
|---|---|---|
| POC: uma regra numa casa única | feito | `lab/rules/registry.json` (`customer.key`) + `lab/rules/identity.py`; `docs/pt/RUNBOOK.md` §1 |
| Cobro lê a regra | feito | `lab/cobro/dn7.py`, `lab/cobro/pipeline.py` importam `identity.py` |
| Query do `lake/` lê a regra | feito | `lab/lake/run.py` + `weekly-customers.sql`, `weekly-reminders.sql`; Cobro = lake = 58/58 (`evidence/replay_v2.md`) |
| Replay nas duas datas com antes/depois | feito | `make replay` → `evidence/replay_v1.md`, `evidence/replay_v2.md` |
| Checagem de regressão | feito | `make check` (golden `poc/checks/expected_identity.json`); `make test` |
| Instruções para outro engenheiro | feito | `docs/pt/RUNBOOK.md` (também `.en.md`, `.es.md`) |
| Roda em container sem rede | feito | `docker build -t handle-identity .` e `docker run --rm --network none handle-identity`: 41 testes OK, exit 0. Saída completa em `evidence/docker_run.txt`. |
| Uma página | feito | `docs/pt/ONE_PAGER.md` |
| Veredito do PR-17 + uma checagem | feito | `docs/pt/PR17_VERDICT.md`; `make pr17`; `evidence/pr17_check.txt` |
| Entrega 1 dia útil antes da revisão | não feito (pendente) | e-mail de entrega, fora do repositório |

## "A useful result shows"

| Item | Status | Evidência / comando |
|---|---|---|
| O que o produto pode dizer sobre um cliente e a carteira, incluindo notas, relatórios e preferências quando a fonte muda | parcial | Identidade e notas: feito (notas 9/11 4 ok, 4 redirecionadas, 0 órfãs, 1 alertada, `evidence/replay_v2.md`); `python -X utf8 poc/checks/check_cobro_web.py`. Relatórios e devido: não feito |
| Ações que esperam uma pessoa x ações que uma checagem permite | parcial | Gate de "não contatar" por id estável (bloqueios 9/11: 3 → 7, `evidence/replay_v2.md`); fila de revisão `evidence/review_queue_*.json`; `docs/pt/DECISIONS.md` D5 e L2 |
| Garantias dos jobs (sobreposição, retry, crash, parada) e como saber | parcial | Só o job de replay: trava `.lock` (saída 75), escrita atômica, chave de idempotência em `evidence/identity/run.json` (`docs/pt/DEMO.md`, "Se algo falhar"). Jobs do Cobro (`sync`, `remind`): não feito |
| Definições das telas e ações, e quem é dono | parcial | `customer.key` com dono e versão; outras definições (devido, atrasado, pago) em `docs/pt/DECISIONS.md` L1 e `docs/pt/DECISOES_HUMANAS.md` §2 |
| O que construir primeiro e o que não construir | feito | `docs/pt/ONE_PAGER.md` |

## "Be ready to"

| Item | Status | Evidência / comando |
|---|---|---|
| Rastrear um valor até a fonte | feito | `make trace CUSTOMER="Joao Pedro da Costa Lima"` (ou `python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 --rule-version v1`) |
| Mostrar o que acontece no refresh de 9/11 | feito | `evidence/replay_v1.md` x `replay_v2.md` (ids alterados 6 → 1); `poc/checks/check_cobro_web.py` |
| Explicar uma coisa que escolhemos não fazer | feito | `docs/pt/PRESENTATION.md` bloco 7 |
| Prever uma pequena mudança, editar e rodar em 10 minutos | feito | `docs/pt/RUNBOOK.md` §3 (58 → 54, selo `#92be8a5c`, check falha com 28 diferenças; medido em 2026-12-08) |
| Situação passada (3 min) | feito | `docs/pt/PAST_SITUATION.md` (caso real do autor, 180 s) |
| Roteiro de demonstração | feito | `docs/pt/DEMO.md` |

## Promessas públicas da Handle (site lido em 2026-12-08)

| Promessa | Status na POC | Evidência / comando |
|---|---|---|
| Camada 1 (System of Record), objeto Clientes, base dos agentes[^1] | feito para identidade | `lab/rules/identity.py`; Cobro = lake 58/58 (`evidence/replay_v2.md`) |
| "Isolamento total por cliente"[^1] | feito | grupos entre corretoras 7 → 0 (`evidence/replay_v2.md`) |
| "Registro completo de cada ação do agente"[^1] | parcial | selo em toda saída; `make trace`; falta diário de junções com desfazer |
| "pontos de controle humanos que você define"[^1] | parcial | `registry.json` + `make check` + `evidence/review_queue_*.json`; sem tela de revisão |
| Pagamento: "Nunca a dá como paga só porque o cliente disse"; parcela ausente "não verificável"[^2] | não feito (só exibição) | trace mostra `TBD` como desconhecido; o Cobro aceita "paid" da equipe (`lab/cobro/README.md:26`). Lacuna L1 em `docs/pt/DECISIONS.md` |
| Cobrança: ligação sem aprovação prévia; escala após 5 tentativas[^3] | não feito | 5 domicílios com mesmo nome (`evidence/households_2026-11-0{2,9}.json`). Lacuna L2 |
| Muitas seguradoras (GNP, Quálitas citadas)[^3] | feito como checagem | `make pr17` → 39 / 146 / 0 ids alterados (`evidence/pr17_check.txt`) |

## Julgamento humano

| Item | Status | Evidência |
|---|---|---|
| Onde a decisão humana mudou a solução | feito | `docs/pt/DECISOES_HUMANAS.md` |

[^1]: usehandle.ai/pt/plataforma, lido em 2026-12-08.
[^2]: usehandle.ai/pt/agentes/validacao-de-pagamentos, lido em 2026-12-08.
[^3]: usehandle.ai/pt/agentes/cobranca-multicanal, lido em 2026-12-08.
