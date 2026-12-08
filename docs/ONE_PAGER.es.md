# Una página: identidad del cliente con una sola regla

Para: ingeniero(a) de nivel medio y persona de producto. Números de `evidence/replay_v2.md` (capturas del 2/11 y 9/11).

**Dónde encaja en Handle.** La plataforma tiene dos capas: la "Capa 01 System of Record" (Pólizas, Endosos, Parcialidades, Clientes, Pagos) y la "Capa 02 Agentes Verticales" (cotización, validación de pagos, cobranza multicanal). El propio sitio dice: "La segunda capa no funciona sin la primera"[^1]. La POC trabaja en la capa 1, en el objeto **Clientes**, del que dependen todos los agentes.

**Qué construí.** La regla "qué registros son el mismo cliente" (`customer.key`) vive en un solo lugar: parámetros en `lab/rules/registry.json` y código en `lab/rules/identity.py`. Cobro y las consultas de `lake/` (SQL semanal) importan el mismo módulo. Cada resultado lleva un **sello** (versión + hash de la regla, p. ej. `customer.key@v2#28d8795b`). Un **replay** (reprocesar las dos capturas con la regla anterior y la nueva) genera conteos antes/después. Una **verificación de regresión** (compara contra un resultado aprobado, el "golden") falla si algo cambia sin revisión.

| Resultado (9/11) | Antes | Después | Promesa del sitio[^1] |
|---|---|---|---|
| Clientes Cobro / lake | 58 / 65 | 58 / 58 | una sola fuente de verdad |
| Clientes que mezclan corredurías | 7 | 0 | "Aislamiento total por cliente" |
| Notas huérfanas tras el refresh | 2 | 0 (1 con alerta) | "Registro completo de cada acción" |
| Falsa unión / falsa separación (eval ampliado) | 21 / 12 | 0 / 1 | |
| Recordatorios bloqueados por "no contactar" | 3 | 7 | "puntos de control humanos" |

El mismo total (58) esconde una composición distinta: 58 → 65 (separar corredurías) → 69 (documento válido) → 74 (nombre exige fecha) → 60 (documento coincide con nombre/fecha) → 58 (nombre + dirección).

**Fundación vs producto.** *Fundación* (capa 1): capturas inmutables, regla de identidad, id estable, sello, replay y verificaciones. Responde "quién es quién" y "desde cuándo". *Producto* (Cobro, agentes): pantallas, borradores, aprobación humana. Lee de la fundación y no recalcula reglas. Las notas y el "no contactar" son datos de la correduría: un refresh nunca los borra; si pierden su destino, se vuelven alerta. Un valor `TBD` aparece como "desconocido", con el mismo espíritu del "no verificable" del agente de pagos[^2].

**Qué no construiría ahora.** Base de datos de grafos, ontología formal completa, API externa (el equipo prohíbe lecturas externas antes de medir la falsa unión, `context/situation.md:17`), unión aproximada por nombre ("fuzzy"), envío automático.

**Seis meses (unas 52 personas-semana; el backlog pide 91, `context/backlog.md`).**
1. Meses 1-2: id estable en Postgres con diario de uniones y deshacer; versionado de reglas y re-derivación.
2. **"Pagado" solo cuando la aseguradora confirma.** Hoy Cobro acepta "paid" del equipo, en contra de `context/definitions.md:8` y de la promesa "Nunca la da por pagada solo porque el cliente lo dijo"[^2]. Ticket Alder 10/11.
3. **Protección por hogar antes de activar el canal de voz.** 5 hogares con el mismo nombre en la misma dirección; las llamadas no tienen aprobación previa[^3].
4. Teléfono y correo solo como evidencia de apoyo, nunca para unir por sí solos.
5. Meses 3-6: nuevas aseguradoras (el sitio menciona GNP y Quálitas[^3]) pasando por el mismo replay + regresión. El PR-17 muestra el riesgo: cambian 39 ids (`evidence/pr17_check.txt`).
6. Fuera: grafo, ontología formal, API externa, hasta que la falsa unión esté medida y sea baja.

**Primera evidencia en la semana 2.** En la correduría piloto: Cobro = lake, 0 clientes entre corredurías, falsa unión medida con pares "distintos", reporte del refresh semanal (ids cambiados, notas con alerta). Todo sale de `make all`.

**Código, datos, configuración, memoria.** *Código* (`identity.py`): cómo interpretar la regla; cambia poco, con pruebas. *Configuración* (`registry.json`): los parámetros; cambia por PR revisado y el sello cambia con él. *Datos*: capturas (nunca reescritas), notas y "no contactar" (de la correduría), ledger de ids, eval y golden. *Memoria*: solo lo derivado y recalculable. Nada de lo que escribió la correduría vive solo en memoria.

Detalles: `docs/DECISIONS.es.md`, `docs/COBERTURA.es.md`, `docs/DECISOES_HUMANAS.es.md`.

[^1]: usehandle.ai/pt/plataforma, leído el 2026-12-08.
[^2]: usehandle.ai/pt/agentes/validacao-de-pagamentos, leído el 2026-12-08.
[^3]: usehandle.ai/pt/agentes/cobranca-multicanal, leído el 2026-12-08.
