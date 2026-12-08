# Referências

Agrupadas pela decisão da POC que cada referência apoia. Todas as URLs abaixo apareceram numa busca na web feita ao preparar este documento (dezembro de 2026). Nenhuma foi inventada. As conclusões vêm das páginas oficiais ou dos trechos da busca. Quando um ponto vem de fonte secundária, a entrada diz isso.

## 1. Ontologia: objetos, vínculos, ações

| # | Referência | Org / autor, ano | Conclusão | Apoia |
|---|---|---|---|---|
| 1 | [Ontology overview](https://palantir.com/docs/foundry/ontology/overview/) | Palantir | Mapeia datasets para tipos de objeto, propriedades, tipos de vínculo e tipos de ação. | Usar o vocabulário objeto/vínculo/ação para Cliente, Apólice, Parcela e Seguradora. |
| 2 | [Ontology core concepts](https://palantir.com/docs/foundry/ontology/core-concepts/) | Palantir | Um tipo de ação é uma transação que muda objetos ou vínculos segundo uma lógica definida. | Mudanças de estado só por ações nomeadas com pré-condições, nunca edição direta. |
| 3 | [Action types overview](https://www.palantir.com/docs/foundry/action-types/overview/) | Palantir | Ações juntam validação (critérios de envio) e edições. | Colocar a pré-condição do lembrete na ação, não na tela. |
| 4 | [Object and link types reference](https://palantir.com/docs/foundry/object-link-types/type-reference/) | Palantir | Um tipo de vínculo é o esquema de uma relação entre dois tipos de objeto. | Vínculos Cliente → Apólice → Parcela. |
| 5 | [Cube data modeling concepts](https://docs.cube.dev/docs/data-modeling/concepts) | Cube | Cubos representam entidades de negócio, com medidas, dimensões e visões sobre elas. | Forma alternativa de definir entidades e métricas uma vez para todos os consumidores. |

## 2. Uma regra numa casa só (camada semântica, definida uma vez)

| # | Referência | Org / autor, ano | Conclusão | Apoia |
|---|---|---|---|---|
| 6 | [About MetricFlow](https://docs.getdbt.com/docs/build/about-metricflow) | dbt Labs | Métricas são definidas uma vez em YAML e o MetricFlow gera o SQL para cada consumidor. | Uma única definição de regra lida pelo app e pelo SQL do `lake/`. |
| 7 | [dbt Semantic Layer](https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-semantic-layer) | dbt Labs | Define métricas de forma central para que todas as ferramentas concordem. | Por que "devido/atrasado" não pode ser redefinido em cada consumidor. |
| 8 | [Policy Language (Rego)](https://openpolicyagent.org/docs/policy-language) | Open Policy Agent | Linguagem declarativa, inspirada em Datalog, que avalia regras sobre JSON. | Manter regras como dados ou declarações, não como `if` espalhados. Também vale para controlar agentes (seção 6). |

## 3. Tempo, capturas e replay

| # | Referência | Org / autor, ano | Conclusão | Apoia |
|---|---|---|---|---|
| 9 | [Bitemporal History](https://www.martinfowler.com/articles/bitemporal-history.html) | Martin Fowler, 2021 | Separa o histórico real do histórico de registro. O histórico de registro só cresce. Usar bitemporalidade só quando necessário. | Marcar cada linha com `captured_at` e reprocessar 2/11 e 9/11 na data de cada captura. |
| 10 | [Temporal Patterns](https://martinfowler.com/eaaDev/timeNarrative.html) | Martin Fowler | Padrões para responder "qual era o valor na data X". | Consultas "na data de" sobre capturas das seguradoras. |
| 11 | [Event Sourcing](https://martinfowler.com/eaaDev/EventSourcing.html) | Martin Fowler, 2005 | Guardar mudanças como sequência de eventos para reconstruir o estado em qualquer momento. | Tratar capturas como entradas imutáveis e derivar o estado delas. |
| 12 | [Developing Time-Oriented Database Applications in SQL](https://smsf.cs.arizona.edu/~rts/tdbbook.pdf) | Richard T. Snodgrass, 1999 | O texto de referência sobre tempo válido e tempo de transação em SQL simples. A busca não confirmou se esta cópia hospedada é autorizada pelo autor. | Forma SQL das consultas "na data de" no lake. |
| 13 | [Designing Data-Intensive Applications](https://www.oreilly.com/library/view/designing-data-intensive-applications/9781491903063/) | Martin Kleppmann, O'Reilly, 2017 | Dados derivados, reprocessamento em lote, idempotência e os custos de "exatamente uma vez". | Tratar o lake como dado derivado que pode ser reconstruído das capturas brutas. |

## 4. Ingestão: resolução de entidades, dinheiro e contratos de dados

| # | Referência | Org / autor, ano | Conclusão | Apoia |
|---|---|---|---|---|
| 14 | [Fellegi-Sunter model (Splink topic guide)](https://moj-analytical-services.github.io/splink/topic_guides/theory/fellegi_sunter.html) | UK Ministry of Justice | A correspondência probabilística combina evidências por campo (fatores de Bayes). | A regra de junção de clientes. Começar com uma chave determinística e escalar casos ambíguos em vez de adivinhar. |
| 15 | [Splink: open-source probabilistic record linkage at scale](https://www.gov.uk/government/publications/joined-up-data-in-government-the-future-of-data-linking-methods/splink-mojs-open-source-library-for-probabilistic-record-linkage-at-scale) | UK Government | Parâmetros estimados com EM. Usado em vinculação em produção. | Mostra o que fazer se a chave determinística não bastar. |
| 16 | [Python `decimal` module](https://docs.python.org/3/library/decimal.html) | Python Software Foundation | `quantize` com modo de arredondamento explícito para dinheiro. Não usar float. | Ler valores BRL "1.234,56" e USD como `Decimal`, com moeda explícita. |
| 17 | [Driving Data Quality with Data Contracts](https://www.oreilly.com/library/view/driving-data-quality/9781837635009/) | Andrew Jones, Packt, 2023 | Um contrato é uma API entre produtor e consumidor de dados. | Contratos por fonte (JSON do portal, CSV de exportação, CSV do CRM) checados na borda. |
| 18 | [Data Contracts](https://martinfowler.com/articles/data-contracts.html) | martinfowler.com | Contratos de dados práticos usando ODCS. | Formato do arquivo de contrato de cada fonte. |
| 19 | [Open Data Contract Standard](https://bitol-io.github.io/open-data-contract-standard/latest/standard) | Bitol / Linux Foundation AI & Data | Padrão YAML com esquema, regras de qualidade e SLA. | Esquema opcional para contratos. A POC fica só com a biblioteca padrão. |

## 5. Checagens de regressão e contagens antes/depois

| # | Referência | Org / autor, ano | Conclusão | Apoia |
|---|---|---|---|---|
| 20 | [Add data tests to your DAG](https://docs.getdbt.com/docs/build/data-tests) | dbt Labs | Testes genéricos (`unique`, `not_null`, `relationships`, `accepted_values`). `unique` ignora NULL. | Checagens de invariantes sobre clientes juntados e parcelas. |
| 21 | [Expectation (Great Expectations)](https://docs.greatexpectations.io/docs/terms/expectation) | Great Expectations | Expectativas são afirmações sobre dados, não código. Checkpoints as executam. | Tratar checagens como expectativas declarativas rodadas em cada replay. |
| 22 | [Characterization test](https://en.wikipedia.org/wiki/Characterization_test) | Wikipedia | Testes "golden master" detectam mudanças indesejadas, mas não provam correção. | Guardar contagens antes/depois por captura e falhar em qualquer diferença não explicada. |
| 23 | [Regression, characterization and approval tests](https://dev.to/nicoespeon/what-s-the-difference-between-regression-tests-characterization-tests-and-approval-tests-2jf3) | Nicolas Carlo | Testes de aprovação, de caracterização e de snapshot são a mesma técnica. Campos voláteis precisam ser removidos. | Arquivos de evidência revisados e aprovados em `evidence/`. |

## 6. Controle das ações de agentes de código

| # | Referência | Org / autor, ano | Conclusão | Apoia |
|---|---|---|---|---|
| 24 | [LLM06:2025 Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) | OWASP GenAI | As causas são funcionalidade, permissões ou autonomia em excesso. As mitigações são privilégio mínimo e aprovação humana para ações de alto impacto. | Modelo de ameaça para agentes que mexem em dados de clientes e dinheiro. Checagem determinística antes de aceitar a mudança de um agente. |
| 25 | [LLM03:2026 Excessive Agency](https://genai.owasp.org/llm2026/llm032026-excessive-agency/) | OWASP GenAI, 2026 | Subiu para a 3ª posição em 2026, agora focado no mau uso de ferramentas por agentes. | O mesmo controle vale para os agentes atuais. |

## 7. Garantias de jobs em segundo plano (sobreposição, retry, crash)

| # | Referência | Org / autor, ano | Conclusão | Apoia |
|---|---|---|---|---|
| 26 | [Distributed Periodic Scheduling with Cron](https://sre.google/sre-book/distributed-periodic-scheduling/) | Google SRE book, 2016 | Pular uma execução ou rodar duas vezes é decisão de cada job. Registrar o estado antes de iniciar para conciliar após um crash. | Política de sobreposição (pular se já roda) e recuperação de crash nos jobs de replay e de lembretes. |
| 27 | [Data Processing Pipelines](https://sre.google/sre-book/data-processing-pipelines/) | Google SRE book, 2016 | Modos de falha "thundering herd" (todos ao mesmo tempo) e pipeline travado. | Atraso aleatório e espera crescente nos retries de jobs. |
| 28 | [Designing robust and predictable APIs with idempotency](https://stripe.com/blog/idempotency) | Stripe, 2017 | Chaves de idempotência tornam retries seguros. | Chave determinística por (job, capture_date, rule_version) para que reexecuções não dupliquem lembretes. |
| 29 | [Idempotent requests](https://docs.stripe.com/api/idempotent_requests) | Stripe | O primeiro resultado é guardado e devolvido em qualquer retry com a mesma chave. | Guardar resultados de jobs pela chave de idempotência. |
| 30 | [Implementing Stripe-like idempotency keys in Postgres](https://brandur.org/idempotency-keys) | Brandur Leach | Fases atômicas e pontos de recuperação num banco relacional. | Passos de job seguros contra crash em SQLite ou Postgres. |
| 31 | [Pattern: Transactional outbox](https://microservices.io/patterns/data/transactional-outbox) | Chris Richardson | Gravar estado e mensagens de saída na mesma transação. Garante entrega "pelo menos uma vez", então os consumidores precisam ser idempotentes. | Lembrete nunca fica "enviado mas não registrado". |
| 32 | [Retry policies](https://docs.temporal.io/encyclopedia/retry-policies) | Temporal | Activities repetem com espera exponencial por padrão. Workflows não repetem por padrão. | Desenho da política de retry. Retries limitados para passos com efeito externo. |
| 33 | [Why making every Activity idempotent doesn't make your Workflow idempotent](https://temporal.io/blog/idempotent-workflows-temporal) | Temporal | A idempotência precisa valer de ponta a ponta, não só por passo. | Testar a idempotência do replay inteiro (rodar duas vezes, saída idêntica). |
| 34 | [How to implement a database job queue using SKIP LOCKED](https://vladmihalcea.com/database-job-queue-skip-locked) | Vlad Mihalcea | `FOR UPDATE SKIP LOCKED` deixa workers pegarem jobs sem sobreposição. | Evitar sobreposição se o sistema trocar a trava em arquivo por Postgres. |
