# Decisiones (formato ADR corto)

ADR = registro corto de una decisión de arquitectura: contexto, elección y consecuencia. Cada ítem tiene cinco partes: origen, qué resuelve, impacto medido, cuánto cubre la POC y evolución.

Convenciones:
- Números de `evidence/replay_v1.md` / `evidence/replay_v2.md`, salvo indicación. "2/11" y "9/11" son las dos capturas.
- "Ref #n" apunta a `docs/REFERENCES.es.md`.
- "Puntos del enunciado" = los 5 ítems de "A useful result shows" en `docs/staff-engineer-takehome/README.md`: (B1) qué puede decir el producto; (B2) acciones que esperan a una persona; (B3) garantías de los jobs; (B4) definiciones y dueños; (B5) qué construir primero. "Entregables" = (E1) POC, (E2) una página, (E3) veredicto del PR-17.
- Los archivos citados como `archivo:línea` son relativos a `lab/`.
- "Sitio" = páginas públicas de Handle leídas el 2026-12-08 (notas al pie al final).

## Cómo se relaciona la POC con el producto de Handle

La plataforma tiene la "Capa 01 System of Record" (Pólizas, Endosos, Parcialidades, Clientes, Pagos; fuentes: portales, correo, WhatsApp, llamadas, CRM, ERP, Excel) y la "Capa 02 Agentes Verticales" (Cotización Líneas Personales, Cotización Líneas Comerciales, Validación de Pagos, Cobranza Multicanal). "La segunda capa no funciona sin la primera"[^1].

| Promesa del sitio | Pieza de la POC | Número |
|---|---|---|
| Objeto Clientes de la capa 1[^1] | `customer.key` en un solo lugar (D2-D6) | Cobro = lake 58/58 |
| "Aislamiento total por cliente"[^1] | alcance por correduría (D2) | grupos entre corredurías 7 → 0 |
| "Registro completo de cada acción del agente"[^1] | sello de la regla + procedencia (`inferred_tax_id` con `from_member`), trace hasta el archivo | `customer.key@v2#28d8795b` |
| "puntos de control humanos que tú defines"[^1] | parámetros en `registry.json` + cola de revisión + golden | cola 0; el check falla ante un cambio no revisado |
| Parcialidad ausente se vuelve "no verificable"[^2] | `TBD` / `A DEFINIR` mostrados como "desconocido" en el trace | (el Cobro original muestra 0.00) |
| Onboarding de muchas aseguradoras (se citan GNP y Quálitas[^3]) | PR-17: la nueva importación pasa por el replay | cambian 39 ids sin la regla; 0 con la regla |

---

## D1. Normalización de texto (nombres)

- **Origen:** en Windows, sin UTF-8 explícito, el código original lee "JoÃ£o" y cuenta 58/59 clientes en lugar de 57/58 (reproducible corriendo `lab_pristine/cobro/app.py` sin `-X utf8`; ver "Si algo falla" en `docs/DEMO.es.md`). Pregunta 7 de `context/questions.md` (grafías de Ana Paula). Práctica previa: un resolvedor determinístico que usé antes versionaba la normalización como regla propia.
- **Qué resuelve:** el mismo nombre escrito con acento, sin acento o en orden "APELLIDO, Nombre" (CRM) genera la misma llave. Regla `name_norm.v2`: UTF-8 explícito, sin acentos, minúsculas, palabras ordenadas, partículas conservadas.
- **Impacto medido:** sin número propio en el replay. La prueba T15 garantiza 0 nombres con "Ã"; v1 y v2 normalizan igual los 146 nombres (pruebas T2 y T15 en `poc/tests/test_identity.py`; `make test`).
- **Cobertura de la POC:** hecho para los nombres del lab. Contribuye a B1 y E1.
- **Evolución:** sufijos de empresa MX ("sa de cv") en una `name_norm.v3`; cada versión nueva pasa por el replay.

## D2. Alcance de la llave por correduría

- **Origen:** `rules/registry.json:2-6` ya decía `scope=broker`, pero nadie lo leía. Cobro unía sin correduría (57 clientes el 2/11) y el lake con correduría (64). Caso João Pedro da Costa Lima: 709.89 de Birch en la página de Alder (`make trace`; `docs/DEMO.es.md` §5). Regla de negocio: una correduría nunca puede saber lo que tiene otra (`context/situation.md:13`). Ref #6, #7 (definir una vez, todos los consumidores la leen).
- **Qué resuelve:** la fuga entre corredurías y el desacuerdo Cobro vs lake.
- **Impacto medido:** grupos entre corredurías 7 → 0 en ambas fechas. Cobro/lake 57/64 → 58/58 (2/11) y 58/65 → 58/58 (9/11). Paso del waterfall: +7 clientes, 37 miembros afectados.
- **Cobertura de la POC:** hecho. Un módulo, tres consumidores (Cobro, `weekly-customers.sql`, `weekly-reminders.sql`). B1 parcial (identidad sí; adeudado/vencido no), B4 parcial (solo esta definición), E1 hecho.
- **Evolución:** el alcance por correduría pasa a ser una restricción en Postgres (la llave incluye `broker_id`), no solo una convención en el código.

## D3. Documento fiscal válido

- **Origen:** grupo del documento comodín `XX000000L` con 11 registros (`evidence/replay_v2.md`, "Maior grupo" antes; `poc/tests/test_identity.py`); `source-notes/tax-id-format.md` define el dígito verificador. Ref #17 (contrato en el borde), #20 (pruebas de datos).
- **Qué resuelve:** un documento comodín o con dígito incorrecto unía a personas distintas. Ahora cuenta como "sin documento" y genera una alerta.
- **Impacto medido:** paso del waterfall +4 clientes, 12 miembros. Grupo más grande 11 → 5.
- **Cobertura de la POC:** hecho para el formato del lab. E1.
- **Evolución:** un validador por país/fuente en el contrato de cada fuente, con conteo visible de rechazados.

## D4. Unión solo por nombre exige fecha de nacimiento

- **Origen:** los dos Carlos Medina Torres (1960 y 1991) se volvían un cliente; el "no contactar" de uno bloqueaba al otro (`lab/captures/`; `poc/tests/test_identity.py`). Ref #14 (empezar con llave determinística y escalar lo ambiguo).
- **Qué resuelve:** los homónimos dejan de unirse.
- **Impacto medido:** paso del waterfall +5 clientes, 8 miembros, 6 sin fecha. Grupos unidos solo por nombre: 5 → 1.
- **Cobertura de la POC:** hecho. Es el parámetro de la edición en vivo (`docs/RUNBOOK.es.md` §3).
- **Evolución:** usar evidencia extra solo con evaluación (p. ej., misma póliza). Ver "lo que no hicimos" en `docs/PRESENTATION.es.md`.

## D5. Los casos ambiguos no se unen

- **Origen:** Ref #14 (escalar en vez de adivinar), Ref #24 (aprobación humana para acciones de alto impacto). Práctica previa: el resolvedor determinístico que usé antes devolvía "resuelto / ambiguo / no resuelto" con motivo.
- **Qué resuelve:** la regla nunca elige sola entre dos personas posibles.
- **Impacto medido:** cola de revisión = 0 en ambas fechas (`evidence/review_queue_2026-11-0{2,9}.json`). Era 38 antes del 13.3 (versión intermedia guardada en `evidence/history/v2_split_all_13_1/evidence/replay_v2.md`).
- **Cobertura de la POC:** parcial. El resultado y la cola existen; no hay pantalla de revisión. B2 parcial.
- **Evolución:** pantalla de revisión con la acción `MergeParties` (DN-8), motivo del operador y registro en el diario.

## D6. Id estable y redirección

- **Origen:** ticket 9/11 Alder "la nota desapareció" (`ops/tickets.md:3-4`); el id era un hash de los miembros (`cobro/dn7.py:23`). Ref #9, #11 (capturas inmutables, estado derivado), #13. Práctica previa: id opaco asignado una vez, en el resolvedor determinístico que usé antes.
- **Qué resuelve:** el id del cliente no cambia cuando cambia un miembro. Notas y borradores siguen la redirección; sin destino, se vuelven alertas.
- **Impacto medido (9/11):** miembros con id distinto al de la fecha anterior 6 → 1. Notas ok/redir/huérfanas/alertadas 3/1/2/0 → 4/4/0/1. Borradores huérfanos 1 → 0 (10 alertados).
- **Cobertura de la POC:** hecho en el lab, ledger en archivo (`poc/state/identity/v2/`). B1 hecho para notas; B3 parcial.
- **Evolución:** id opaco grabado una vez en una tabla de Postgres; "no contactar" e historial también por id.

## D7. Historial de uniones

- **Origen:** Ref #9 (el historial de registro solo crece), Ref #22 (golden). Práctica previa: diario de uniones con deshacer.
- **Qué resuelve:** saber, en cada refresh, qué ids cambiaron y por qué.
- **Impacto medido:** el replay graba `waterfall` y `records-<versión>-<fecha>.json` con el motivo de cada registro (`evidence/replay_v2.json`).
- **Cobertura de la POC:** parcial. Hay log; no hay deshacer.
- **Evolución:** diario de uniones append-only (solo agrega) con deshacer, antes del Customer 360.

## D8. Registro final (nombre/correo mostrados)

- **Origen:** práctica previa de supervivencia por autoridad de la fuente. Ref #17.
- **Qué resuelve:** nada nuevo. Se mantiene: el más reciente gana; un vacío no sobrescribe.
- **Impacto medido:** no medido.
- **Cobertura de la POC:** no hecho, por elección.
- **Evolución:** autoridad por fuente y campo; un conflicto bloquea en vez de sobrescribir.

## D9. Evaluación con pares "distintos"

- **Origen:** el eval del DN-7 tiene 50 pares, todos "misma persona" (`design-note/eval_sample.csv`; `design-note/DN-7-unified-customer.md:27`); la regla del equipo prohíbe lecturas externas antes de medir la falsa unión (`context/situation.md:17`). Ref #20-23.
- **Qué resuelve:** medir falsa unión y falsa separación por separado.
- **Impacto medido:** eval ampliado falsa unión/separación 21/12 → 0/1. Eval original: separación 2 → 6 (empeoramiento conocido; las etiquetas del eval original siguen el documento).
- **Cobertura de la POC:** hecho como prueba de regresión (`make check`). B5 (primera evidencia).
- **Evolución:** conjunto etiquetado por Operaciones, muestra de 1 de cada 5 borradores (`context/situation.md:15`).

## 13.3 Cruce documento vs nombre/fecha

- **Origen:** `source-notes/tax-id-format.md` (2 letras = iniciales de los apellidos; 6 dígitos = nacimiento). Documentos reutilizados por personas distintas (`evidence/quality_flags_2026-11-09.json`). Ref #14.
- **Qué resuelve:** un documento que no "encaja" con la persona no une. Un registro sin documento recibe `inferred_tax_id` (campo derivado, con origen y versión); el campo crudo nunca cambia.
- **Impacto medido:** paso del waterfall 73 → 60 (2/11) y 74 → 60 (9/11). 9/11: `tax_id_fit` 94, `tax_id_reassigned_by_fit` 3, `inferred_tax_id` 26. Reporte de calidad: 3 `tax_id_not_owned` + 3 `tax_id_reassigned` (`evidence/quality_flags_2026-11-09.json`).
- **Cobertura de la POC:** hecho. La regla 6 (ambiguo) no tiene caso en el lab; probada con datos reducidos.
- **Evolución:** reporte de calidad enviado a la correduría; validación cruzada por país.

## 13.5 La dirección confirma, nunca une sola; hogar

- **Origen:** Clara y Elena sin fecha y con documento ajeno. Ref #1, #4 (vínculo entre objetos).
- **Qué resuelve:** nombre + dirección iguales a un dueño con documento válido se unen; fechas en conflicto nunca se unen.
- **Impacto medido:** paso 60 → 58 en ambas fechas, 6 miembros. Hogares 10 (2/11) y 9 (9/11), 5 con el mismo nombre (`evidence/households_2026-11-0{2,9}.json`).
- **Cobertura de la POC:** hecho para identidad. Protección de recordatorios por hogar: no hecha.
- **Evolución:** vínculo `Household` en la ontología; un recordatorio para un hogar con el mismo nombre va a revisión.

## PR-17 (importación Cima)

- **Origen:** `changes/agent-pr-17/`. Ref #24, #25 (verificación determinística antes de aceptar el cambio de un agente), #16 (`Decimal`).
- **Qué resuelve:** impedir que una aseguradora nueva cambie la identidad de los clientes existentes.
- **Impacto medido:** 39 registros existentes cambian de id; 2 clientes unen corredurías; 6 de 12 cobros descartados (`evidence/pr17_check.txt`).
- **Cobertura de la POC:** E3 hecho; veredicto en `docs/PR17_VERDICT.es.md`.
- **Evolución:** toda importación nueva corre replay + regresión de identidad antes del merge. El sitio habla de muchas aseguradoras (GNP, Quálitas[^3]); cada una es un PR-17 en potencia.

---

## Brechas priorizadas (no hechas; orden de la dirección a seis meses)

### L1. "Pagado" solo cuando la aseguradora confirma
- **Origen:** ticket Alder 10/11 ("el recibo que marqué como pagado", `ops/tickets.md:9-10`). `context/definitions.md:8`: pagado es el estado liquidado en la aseguradora; la conciliación no es pago. Cobro acepta `{"status":"paid"}` del equipo (`cobro/README.md:26`). El sitio promete: "Nunca la da por pagada solo porque el cliente lo dijo"[^2].
- **Qué resuelve:** un saldo que el equipo no logra explicar; la promesa del agente de pagos.
- **Impacto medido:** no medido. Siguiente paso: contar recibos reportados "paid" sin confirmación en la captura.
- **Cobertura de la POC:** no hecho (fuera de la regla elegida). B1 y B4 siguen parciales.
- **Evolución:** el reporte del equipo se vuelve evidencia ("reportado pagado"), no estado. Estado "pagado" solo desde la captura de la aseguradora; sin captura, "no verificable".

### L2. Protección por hogar antes del canal de voz
- **Origen:** `evidence/households_2026-11-0{2,9}.json`: 5 hogares con dos clientes del mismo nombre en la misma dirección. En el agente de cobranza, correo/WhatsApp/SMS pueden ser borradores para aprobación, pero la llamada no tiene aprobación previa; escala tras 5 intentos[^3]. Ref #24 (aprobación humana para acciones de alto impacto).
- **Qué resuelve:** cobrarle al familiar equivocado en una llamada que nadie revisa.
- **Impacto medido:** 5 hogares en riesgo en ambas fechas. Borradores afectados: [por verificar: no medido].
- **Cobertura de la POC:** parcial. El vínculo de hogar existe; la regla de acción no.
- **Evolución:** un hogar con el mismo nombre bloquea la llamada automática y la manda a revisión.

### L3. Teléfono y correo como evidencia de apoyo
- **Origen:** las fuentes del sitio incluyen correo, WhatsApp y llamadas[^1]. La dirección mostró que un dato de contacto identifica al hogar, no a la persona (13.5).
- **Qué resuelve:** evita unir a padre e hijo que comparten teléfono o correo.
- **Impacto medido:** no medido.
- **Cobertura de la POC:** no hecho.
- **Evolución:** misma regla que la dirección: confirma, nunca une sola; medir en el eval ampliado antes de activarla.

[^1]: usehandle.ai/pt/plataforma, leído el 2026-12-08.
[^2]: usehandle.ai/pt/agentes/validacao-de-pagamentos, leído el 2026-12-08.
[^3]: usehandle.ai/pt/agentes/cobranca-multicanal, leído el 2026-12-08.
