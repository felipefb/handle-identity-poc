# Decisões (formato ADR curto)

ADR = registro curto de uma decisão de arquitetura: contexto, escolha e consequência. Cada item segue cinco partes: origem, o que resolve, impacto medido, quanto a POC atende e evolução.

Convenções:
- Números de `evidence/replay_v1.md` / `evidence/replay_v2.md`, salvo indicação. "2/11" e "9/11" são as duas capturas.
- "Ref #n" aponta para `docs/pt/REFERENCES.md`.
- "Bullets do enunciado" = os 5 itens de "A useful result shows" em `docs/staff-engineer-takehome/README.md`: (B1) o que o produto pode dizer; (B2) ações que esperam uma pessoa; (B3) garantias dos jobs; (B4) definições e donos; (B5) o que construir primeiro. "Entregas" = (E1) POC, (E2) uma página, (E3) veredito do PR-17.
- Arquivos citados como `arquivo:linha` são relativos a `lab/`.
- "Site" = páginas públicas da Handle lidas em 2026-12-08 (notas de rodapé no fim).

## Como a POC conversa com o produto da Handle

A plataforma tem a "Camada 01 System of Record" (Apólices, Endossos, Parcelas, Clientes, Pagamentos; fontes: portais, e-mail, WhatsApp, ligações, CRM, ERP, Excel) e a "Camada 02 Agentes Verticais" (Cotação Linhas Pessoais, Cotação Linhas Comerciais, Validação de Pagamentos, Cobrança Multicanal). "A segunda camada não funciona sem a primeira"[^1].

| Promessa do site | Peça da POC | Número |
|---|---|---|
| Objeto Clientes da camada 1[^1] | `customer.key` numa casa só (D2-D6) | Cobro = lake 58/58 |
| "Isolamento total por cliente"[^1] | escopo por corretora (D2) | grupos entre corretoras 7 → 0 |
| "Registro completo de cada ação do agente"[^1] | selo da regra + proveniência (`inferred_tax_id` com `from_member`), trace até arquivo | `customer.key@v2#28d8795b` |
| "pontos de controle humanos que você define"[^1] | parâmetros no `registry.json` + fila de revisão + golden | fila 0; check falha em mudança não revisada |
| Parcela ausente vira "não verificável"[^2] | `TBD` / `A DEFINIR` mostrados como "desconhecido" no trace | (Cobro original mostra 0.00) |
| Onboarding de muitas seguradoras (GNP, Quálitas citadas[^3]) | PR-17: importação nova passa pelo replay | 39 ids trocam sem a regra; 0 com a regra |

---

## D1. Normalização de texto (nomes)

- **Origem:** no Windows, sem UTF-8 explícito, o código original lê "JoÃ£o" e conta 58/59 clientes em vez de 57/58 (reproduzível rodando `lab_pristine/cobro/app.py` sem `-X utf8`; ver "Se algo falhar" em `docs/pt/DEMO.md`). Pergunta 7 de `context/questions.md` (grafias de Ana Paula). Prática anterior: um resolvedor determinístico que usei antes versionava a normalização como regra própria.
- **O que resolve:** o mesmo nome escrito com acento, sem acento ou em ordem "SOBRENOME, Nome" (CRM) gera a mesma chave. Regra `name_norm.v2`: UTF-8 explícito, sem acento, minúsculas, palavras ordenadas, partículas mantidas.
- **Impacto medido:** sem número próprio no replay. O teste T15 garante 0 nomes com "Ã"; v1 e v2 normalizam os 146 nomes igual (testes T2 e T15 em `poc/tests/test_identity.py`; `make test`).
- **Quanto a POC atende:** feito para os nomes do lab. Contribui para B1 e E1.
- **Evolução:** sufixos de empresa MX ("sa de cv") numa `name_norm.v3`; cada versão nova passa pelo replay.

## D2. Escopo da chave por corretora

- **Origem:** `rules/registry.json:2-6` já dizia `scope=broker`, mas ninguém lia. O Cobro juntava sem corretora (57 clientes em 2/11) e o lake com corretora (64). Caso João Pedro da Costa Lima: 709.89 da Birch na página da Alder (`make trace`; `docs/pt/DEMO.md` §5). Regra do negócio: uma corretora nunca pode saber o que outra tem (`context/situation.md:13`). Ref #6, #7 (definir uma vez, todos os consumidores leem).
- **O que resolve:** vazamento entre corretoras e a discordância Cobro x lake.
- **Impacto medido:** grupos entre corretoras 7 → 0 nas duas datas. Cobro/lake 57/64 → 58/58 (2/11) e 58/65 → 58/58 (9/11). Passo do waterfall: +7 clientes, 37 membros afetados.
- **Quanto a POC atende:** feito. Um módulo, três consumidores (Cobro, `weekly-customers.sql`, `weekly-reminders.sql`). B1 parcial (identidade sim; devido/atrasado não), B4 parcial (só esta definição), E1 feito.
- **Evolução:** escopo por corretora vira restrição no Postgres (chave inclui `broker_id`), não só convenção no código.

## D3. Documento fiscal válido

- **Origem:** grupo do documento coringa `XX000000L` com 11 registros (`evidence/replay_v2.md`, "Maior grupo" antes; `poc/tests/test_identity.py`); `source-notes/tax-id-format.md` define o dígito verificador. Ref #17 (contrato na borda), #20 (testes de dados).
- **O que resolve:** documento coringa ou com dígito errado juntava pessoas diferentes. Agora conta como "sem documento" e gera alerta.
- **Impacto medido:** passo do waterfall +4 clientes, 12 membros. Maior grupo 11 → 5.
- **Quanto a POC atende:** feito para o formato do lab. E1.
- **Evolução:** um validador por país/fonte no contrato de cada fonte, com contagem de rejeitados visível.

## D4. Junção só por nome exige data de nascimento

- **Origem:** os dois Carlos Medina Torres (1960 e 1991) viravam um cliente; o "não contatar" de um bloqueava o outro (`lab/captures/`; `poc/tests/test_identity.py`). Ref #14 (começar com chave determinística e escalar o ambíguo).
- **O que resolve:** homônimos deixam de ser juntados.
- **Impacto medido:** passo do waterfall +5 clientes, 8 membros, 6 sem data. Grupos unidos só por nome: 5 → 1.
- **Quanto a POC atende:** feito. É o parâmetro da edição ao vivo (`docs/pt/RUNBOOK.md` §3).
- **Evolução:** usar evidência extra só com avaliação (ex.: mesma apólice). Ver "o que não fizemos" em `docs/pt/PRESENTATION.md`.

## D5. Casos ambíguos não juntam

- **Origem:** Ref #14 (escalar em vez de adivinhar), Ref #24 (aprovação humana para ação de alto impacto). Prática anterior: o resolvedor determinístico que usei antes devolvia "resolvido / ambíguo / não resolvido" com motivo.
- **O que resolve:** a regra nunca escolhe sozinha entre duas pessoas possíveis.
- **Impacto medido:** fila de revisão = 0 nas duas datas (`evidence/review_queue_2026-11-0{2,9}.json`). Era 38 antes do 13.3 (versão intermediária guardada em `evidence/history/v2_split_all_13_1/evidence/replay_v2.md`).
- **Quanto a POC atende:** parcial. O resultado e a fila existem; não há tela de revisão. B2 parcial.
- **Evolução:** tela de revisão com ação `MergeParties` (DN-8), motivo do operador e registro no diário.

## D6. Id estável e redirecionamento

- **Origem:** ticket 9/11 Alder "a nota sumiu" (`ops/tickets.md:3-4`); o id era hash dos membros (`cobro/dn7.py:23`). Ref #9, #11 (capturas imutáveis, estado derivado), #13. Prática anterior: id opaco atribuído uma vez, no resolvedor determinístico que usei antes.
- **O que resolve:** o id do cliente não muda quando um membro muda. Notas e rascunhos seguem o redirecionamento; sem destino, viram alerta.
- **Impacto medido (9/11):** membros com id diferente da data anterior 6 → 1. Notas ok/redir/órfãs/alertadas 3/1/2/0 → 4/4/0/1. Rascunhos órfãos 1 → 0 (10 alertados).
- **Quanto a POC atende:** feito no lab, ledger em arquivo (`poc/state/identity/v2/`). B1 feito para notas; B3 parcial.
- **Evolução:** id opaco gravado uma vez numa tabela Postgres; "não contatar" e histórico também por id.

## D7. Histórico de junções

- **Origem:** Ref #9 (histórico de registro só cresce), Ref #22 (golden). Prática anterior: diário de junções com desfazer.
- **O que resolve:** saber, a cada refresh, quais ids mudaram e por quê.
- **Impacto medido:** o replay grava `waterfall` e `records-<versão>-<data>.json` com o motivo de cada registro (`evidence/replay_v2.json`).
- **Quanto a POC atende:** parcial. Há log; não há desfazer.
- **Evolução:** diário de junções append-only (só acrescenta) com desfazer, antes do Customer 360.

## D8. Registro final (nome/e-mail exibidos)

- **Origem:** prática anterior de sobrevivência por autoridade da fonte. Ref #17.
- **O que resolve:** nada novo. Mantido: o mais recente vence; vazio não sobrescreve.
- **Impacto medido:** não medido.
- **Quanto a POC atende:** não feito, por escolha.
- **Evolução:** autoridade por fonte e campo, conflito bloqueia em vez de sobrescrever.

## D9. Avaliação com pares "diferentes"

- **Origem:** o eval do DN-7 tem 50 pares, todos "mesma pessoa" (`design-note/eval_sample.csv`; `design-note/DN-7-unified-customer.md:27`); a regra da equipe proíbe leitura externa antes de medir falsa junção (`context/situation.md:17`). Ref #20-23.
- **O que resolve:** medir falsa junção e falsa separação separadas.
- **Impacto medido:** eval ampliado falsa junção/separação 21/12 → 0/1. Eval original: separação 2 → 6 (piora conhecida; rótulos do eval original seguem o documento).
- **Quanto a POC atende:** feito como teste de regressão (`make check`). B5 (primeira evidência).
- **Evolução:** conjunto rotulado por Operações, amostra de 1 em 5 rascunhos (`context/situation.md:15`).

## 13.3 Conferência documento x nome/data

- **Origem:** `source-notes/tax-id-format.md` (2 letras = iniciais dos sobrenomes; 6 dígitos = nascimento). Documentos reutilizados por pessoas diferentes (`evidence/quality_flags_2026-11-09.json`). Ref #14.
- **O que resolve:** documento que não "encaixa" na pessoa não junta. Registro sem documento recebe `inferred_tax_id` (campo derivado, com origem e versão); o campo bruto nunca muda.
- **Impacto medido:** passo do waterfall 73 → 60 (2/11) e 74 → 60 (9/11). 9/11: `tax_id_fit` 94, `tax_id_reassigned_by_fit` 3, `inferred_tax_id` 26. Relatório de qualidade: 3 `tax_id_not_owned` + 3 `tax_id_reassigned` (`evidence/quality_flags_2026-11-09.json`).
- **Quanto a POC atende:** feito. A regra 6 (ambíguo) não tem caso no lab; testada com dado reduzido.
- **Evolução:** relatório de qualidade enviado à corretora; validação cruzada por país.

## 13.5 Endereço confirma, nunca junta sozinho; domicílio

- **Origem:** Clara e Elena sem data e com documento alheio. Ref #1, #4 (link entre objetos).
- **O que resolve:** nome + endereço iguais a um dono com documento válido juntam; datas conflitantes nunca juntam.
- **Impacto medido:** passo 60 → 58 nas duas datas, 6 membros. Domicílios 10 (2/11) e 9 (9/11), 5 com mesmo nome (`evidence/households_2026-11-0{2,9}.json`).
- **Quanto a POC atende:** feito para identidade. Proteção de lembrete por domicílio: não feita.
- **Evolução:** link `Household` na ontologia; lembrete para domicílio com mesmo nome vai para revisão.

## PR-17 (importação Cima)

- **Origem:** `changes/agent-pr-17/`. Ref #24, #25 (checagem determinística antes de aceitar mudança de agente), #16 (`Decimal`).
- **O que resolve:** impedir que uma nova seguradora mude a identidade dos clientes existentes.
- **Impacto medido:** 39 registros existentes trocam de id; 2 clientes juntam corretoras; 6 de 12 cobranças descartadas (`evidence/pr17_check.txt`).
- **Quanto a POC atende:** E3 feito; veredito em `docs/pt/PR17_VERDICT.md`.
- **Evolução:** toda importação nova roda replay + regressão de identidade antes do merge. O site fala em muitas seguradoras (GNP, Quálitas[^3]); cada uma é um PR-17 em potencial.

---

## Lacunas priorizadas (não feitas; ordem da direção de seis meses)

### L1. "Pago" só quando a seguradora confirma
- **Origem:** ticket Alder 10/11 ("o recibo que marquei como pago", `ops/tickets.md:9-10`). `context/definitions.md:8`: pago é o estado liquidado na seguradora; conciliação não é pago. O Cobro aceita `{"status":"paid"}` da equipe (`cobro/README.md:26`). O site promete: "Nunca a dá como paga só porque o cliente disse"[^2].
- **O que resolve:** saldo que a equipe não consegue explicar; promessa do agente de pagamentos.
- **Impacto medido:** não medido. Próximo passo: contar recibos com relato "paid" sem confirmação na captura.
- **Quanto a POC atende:** não feito (fora da regra escolhida). B1 e B4 continuam parciais.
- **Evolução:** relato da equipe vira evidência ("informado pago"), não estado. Estado "pago" só da captura da seguradora; sem captura, "não verificável".

### L2. Proteção de domicílio antes do canal de voz
- **Origem:** `evidence/households_2026-11-0{2,9}.json`: 5 domicílios com dois clientes de mesmo nome no mesmo endereço. No agente de cobrança, e-mail/WhatsApp/SMS podem ser rascunho para aprovação, mas ligação não tem aprovação prévia; escala após 5 tentativas[^3]. Ref #24 (aprovação humana para ação de alto impacto).
- **O que resolve:** cobrar o parente errado numa ligação que ninguém revisa.
- **Impacto medido:** 5 domicílios em risco nas duas datas. Rascunhos afetados: [verificar: não medido].
- **Quanto a POC atende:** parcial. O vínculo de domicílio existe; a regra de ação não.
- **Evolução:** domicílio com mesmo nome bloqueia ligação automática e manda para revisão.

### L3. Telefone e e-mail como evidência de apoio
- **Origem:** as fontes do site incluem e-mail, WhatsApp e ligações[^1]. O endereço mostrou que um dado de contato identifica o domicílio, não a pessoa (13.5).
- **O que resolve:** evita juntar pai e filho que dividem telefone ou e-mail.
- **Impacto medido:** não medido.
- **Quanto a POC atende:** não feito.
- **Evolução:** mesma regra do endereço: confirma, nunca junta sozinho; medir no eval ampliado antes de ligar.

[^1]: usehandle.ai/pt/plataforma, lido em 2026-12-08.
[^2]: usehandle.ai/pt/agentes/validacao-de-pagamentos, lido em 2026-12-08.
[^3]: usehandle.ai/pt/agentes/cobranca-multicanal, lido em 2026-12-08.
