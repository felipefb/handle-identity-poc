# Referencias

Agrupadas por la decisión de la POC que cada referencia respalda. Todas las URL de abajo aparecieron en una búsqueda web hecha al preparar este documento (diciembre de 2026). Ninguna fue inventada. Las conclusiones vienen de las páginas oficiales o de los fragmentos de la búsqueda. Cuando un punto viene de una fuente secundaria, la entrada lo indica.

## 1. Ontología: objetos, vínculos, acciones

| # | Referencia | Org / autor, año | Conclusión | Respalda |
|---|---|---|---|---|
| 1 | [Ontology overview](https://palantir.com/docs/foundry/ontology/overview/) | Palantir | Mapea datasets a tipos de objeto, propiedades, tipos de vínculo y tipos de acción. | Usar el vocabulario objeto/vínculo/acción para Cliente, Póliza, Parcialidad y Aseguradora. |
| 2 | [Ontology core concepts](https://palantir.com/docs/foundry/ontology/core-concepts/) | Palantir | Un tipo de acción es una transacción que cambia objetos o vínculos según una lógica definida. | Los cambios de estado pasan solo por acciones con nombre y precondiciones, nunca por edición directa. |
| 3 | [Action types overview](https://www.palantir.com/docs/foundry/action-types/overview/) | Palantir | Las acciones juntan validación (criterios de envío) y ediciones. | Poner la precondición del recordatorio en la acción, no en la pantalla. |
| 4 | [Object and link types reference](https://palantir.com/docs/foundry/object-link-types/type-reference/) | Palantir | Un tipo de vínculo es el esquema de una relación entre dos tipos de objeto. | Vínculos Cliente → Póliza → Parcialidad. |
| 5 | [Cube data modeling concepts](https://docs.cube.dev/docs/data-modeling/concepts) | Cube | Los cubos representan entidades de negocio, con medidas, dimensiones y vistas sobre ellas. | Forma alternativa de definir entidades y métricas una vez para todos los consumidores. |

## 2. Una regla en un solo lugar (capa semántica, definida una vez)

| # | Referencia | Org / autor, año | Conclusión | Respalda |
|---|---|---|---|---|
| 6 | [About MetricFlow](https://docs.getdbt.com/docs/build/about-metricflow) | dbt Labs | Las métricas se definen una vez en YAML y MetricFlow genera el SQL para cada consumidor. | Una sola definición de la regla que leen la app y el SQL de `lake/`. |
| 7 | [dbt Semantic Layer](https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-semantic-layer) | dbt Labs | Define métricas de forma central para que todas las herramientas coincidan. | Por qué "adeudado/vencido" no debe redefinirse en cada consumidor. |
| 8 | [Policy Language (Rego)](https://openpolicyagent.org/docs/policy-language) | Open Policy Agent | Lenguaje declarativo, inspirado en Datalog, que evalúa reglas sobre JSON. | Mantener las reglas como datos o declaraciones, no como `if` dispersos. También aplica al control de agentes (sección 6). |

## 3. Tiempo, capturas y replay

| # | Referencia | Org / autor, año | Conclusión | Respalda |
|---|---|---|---|---|
| 9 | [Bitemporal History](https://www.martinfowler.com/articles/bitemporal-history.html) | Martin Fowler, 2021 | Separa la historia real de la historia de registro. La historia de registro solo crece. Usar bitemporalidad solo cuando hace falta. | Marcar cada fila con `captured_at` y reprocesar 2/11 y 9/11 a la fecha de cada captura. |
| 10 | [Temporal Patterns](https://martinfowler.com/eaaDev/timeNarrative.html) | Martin Fowler | Patrones para responder "cuál era el valor en la fecha X". | Consultas "a la fecha de" sobre capturas de aseguradoras. |
| 11 | [Event Sourcing](https://martinfowler.com/eaaDev/EventSourcing.html) | Martin Fowler, 2005 | Guardar los cambios como secuencia de eventos para reconstruir el estado en cualquier momento. | Tratar las capturas como entradas inmutables y derivar el estado de ellas. |
| 12 | [Developing Time-Oriented Database Applications in SQL](https://smsf.cs.arizona.edu/~rts/tdbbook.pdf) | Richard T. Snodgrass, 1999 | El texto de referencia sobre tiempo válido y tiempo de transacción en SQL simple. La búsqueda no confirmó si esta copia alojada está autorizada por el autor. | Forma SQL de las consultas "a la fecha de" en el lake. |
| 13 | [Designing Data-Intensive Applications](https://www.oreilly.com/library/view/designing-data-intensive-applications/9781491903063/) | Martin Kleppmann, O'Reilly, 2017 | Datos derivados, reprocesamiento por lotes, idempotencia y los costos de "exactamente una vez". | Tratar el lake como dato derivado que se puede reconstruir desde las capturas crudas. |

## 4. Ingesta: resolución de entidades, dinero y contratos de datos

| # | Referencia | Org / autor, año | Conclusión | Respalda |
|---|---|---|---|---|
| 14 | [Fellegi-Sunter model (Splink topic guide)](https://moj-analytical-services.github.io/splink/topic_guides/theory/fellegi_sunter.html) | UK Ministry of Justice | La correspondencia probabilística combina evidencia por campo (factores de Bayes). | La regla de unión de clientes. Empezar con una llave determinística y escalar los casos ambiguos en vez de adivinar. |
| 15 | [Splink: open-source probabilistic record linkage at scale](https://www.gov.uk/government/publications/joined-up-data-in-government-the-future-of-data-linking-methods/splink-mojs-open-source-library-for-probabilistic-record-linkage-at-scale) | UK Government | Parámetros estimados con EM. Usado en vinculación en producción. | Muestra qué hacer si la llave determinística no alcanza. |
| 16 | [Python `decimal` module](https://docs.python.org/3/library/decimal.html) | Python Software Foundation | `quantize` con modo de redondeo explícito para dinero. No usar float. | Leer valores BRL "1.234,56" y USD como `Decimal`, con moneda explícita. |
| 17 | [Driving Data Quality with Data Contracts](https://www.oreilly.com/library/view/driving-data-quality/9781837635009/) | Andrew Jones, Packt, 2023 | Un contrato es una API entre productor y consumidor de datos. | Contratos por fuente (JSON del portal, CSV de exportación, CSV del CRM) validados en el borde. |
| 18 | [Data Contracts](https://martinfowler.com/articles/data-contracts.html) | martinfowler.com | Contratos de datos prácticos con ODCS. | Formato del archivo de contrato de cada fuente. |
| 19 | [Open Data Contract Standard](https://bitol-io.github.io/open-data-contract-standard/latest/standard) | Bitol / Linux Foundation AI & Data | Estándar YAML con esquema, reglas de calidad y SLA. | Esquema opcional para contratos. La POC usa solo la biblioteca estándar. |

## 5. Verificaciones de regresión y conteos antes/después

| # | Referencia | Org / autor, año | Conclusión | Respalda |
|---|---|---|---|---|
| 20 | [Add data tests to your DAG](https://docs.getdbt.com/docs/build/data-tests) | dbt Labs | Pruebas genéricas (`unique`, `not_null`, `relationships`, `accepted_values`). `unique` ignora NULL. | Verificaciones de invariantes sobre clientes unidos y parcialidades. |
| 21 | [Expectation (Great Expectations)](https://docs.greatexpectations.io/docs/terms/expectation) | Great Expectations | Las expectativas son afirmaciones sobre los datos, no código. Los checkpoints las ejecutan. | Plantear las verificaciones como expectativas declarativas que corren en cada replay. |
| 22 | [Characterization test](https://en.wikipedia.org/wiki/Characterization_test) | Wikipedia | Las pruebas "golden master" detectan cambios no deseados, pero no prueban que algo sea correcto. | Guardar conteos antes/después por captura y fallar ante cualquier diferencia no explicada. |
| 23 | [Regression, characterization and approval tests](https://dev.to/nicoespeon/what-s-the-difference-between-regression-tests-characterization-tests-and-approval-tests-2jf3) | Nicolas Carlo | Las pruebas de aprobación, de caracterización y de snapshot son la misma técnica. Los campos volátiles deben limpiarse. | Archivos de evidencia revisados y aprobados en `evidence/`. |

## 6. Control de las acciones de agentes de código

| # | Referencia | Org / autor, año | Conclusión | Respalda |
|---|---|---|---|---|
| 24 | [LLM06:2025 Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) | OWASP GenAI | Las causas son funcionalidad, permisos o autonomía en exceso. Las mitigaciones son mínimo privilegio y aprobación humana para acciones de alto impacto. | Modelo de amenazas para agentes que tocan datos de clientes y dinero. Verificación determinística antes de aceptar el cambio de un agente. |
| 25 | [LLM03:2026 Excessive Agency](https://genai.owasp.org/llm2026/llm032026-excessive-agency/) | OWASP GenAI, 2026 | Subió al puesto 3 en 2026, ahora enfocado en el mal uso de herramientas por agentes. | El mismo control aplica a los agentes actuales. |

## 7. Garantías de jobs en segundo plano (superposición, reintento, caída)

| # | Referencia | Org / autor, año | Conclusión | Respalda |
|---|---|---|---|---|
| 26 | [Distributed Periodic Scheduling with Cron](https://sre.google/sre-book/distributed-periodic-scheduling/) | Google SRE book, 2016 | Saltar una ejecución o correrla dos veces es una decisión de cada job. Registrar el estado antes de iniciar para conciliar tras una caída. | Política de superposición (saltar si ya corre) y recuperación de caídas en los jobs de replay y de recordatorios. |
| 27 | [Data Processing Pipelines](https://sre.google/sre-book/data-processing-pipelines/) | Google SRE book, 2016 | Modos de falla "thundering herd" (todos a la vez) y pipeline atascado. | Retraso aleatorio y espera creciente en los reintentos de jobs. |
| 28 | [Designing robust and predictable APIs with idempotency](https://stripe.com/blog/idempotency) | Stripe, 2017 | Las llaves de idempotencia hacen seguros los reintentos. | Llave determinística por (job, capture_date, rule_version) para que las reejecuciones no dupliquen recordatorios. |
| 29 | [Idempotent requests](https://docs.stripe.com/api/idempotent_requests) | Stripe | El primer resultado se guarda y se devuelve en cualquier reintento con la misma llave. | Guardar resultados de jobs por llave de idempotencia. |
| 30 | [Implementing Stripe-like idempotency keys in Postgres](https://brandur.org/idempotency-keys) | Brandur Leach | Fases atómicas y puntos de recuperación en una base relacional. | Pasos de job seguros ante caídas en SQLite o Postgres. |
| 31 | [Pattern: Transactional outbox](https://microservices.io/patterns/data/transactional-outbox) | Chris Richardson | Escribir estado y mensajes salientes en la misma transacción. Da entrega "al menos una vez", así que los consumidores deben ser idempotentes. | Un recordatorio nunca queda "enviado pero no registrado". |
| 32 | [Retry policies](https://docs.temporal.io/encyclopedia/retry-policies) | Temporal | Las Activities reintentan con espera exponencial por defecto. Los Workflows no reintentan por defecto. | Diseño de la política de reintentos. Reintentos acotados para pasos con efectos externos. |
| 33 | [Why making every Activity idempotent doesn't make your Workflow idempotent](https://temporal.io/blog/idempotent-workflows-temporal) | Temporal | La idempotencia debe valer de punta a punta, no solo por paso. | Probar la idempotencia del replay completo (correr dos veces, salida idéntica). |
| 34 | [How to implement a database job queue using SKIP LOCKED](https://vladmihalcea.com/database-job-queue-skip-locked) | Vlad Mihalcea | `FOR UPDATE SKIP LOCKED` permite que los workers tomen jobs sin superponerse. | Evitar superposición si el sistema pasa del candado en archivo a Postgres. |
