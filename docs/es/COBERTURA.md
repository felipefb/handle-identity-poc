# Cobertura del enunciado

Fuente: `docs/staff-engineer-takehome/README.md`. Estado: **hecho**, **parcial** o **no hecho**. Comandos desde la raíz del repositorio (Windows: `.\run.ps1 <objetivo>`; Linux/contenedor: `make <objetivo>`).

## Entregables

| Requisito | Estado | Evidencia / comando |
|---|---|---|
| POC: una regla en un solo lugar | hecho | `lab/rules/registry.json` (`customer.key`) + `lab/rules/identity.py`; `docs/es/RUNBOOK.md` §1 |
| Cobro lee la regla | hecho | `lab/cobro/dn7.py`, `lab/cobro/pipeline.py` importan `identity.py` |
| La consulta de `lake/` lee la regla | hecho | `lab/lake/run.py` + `weekly-customers.sql`, `weekly-reminders.sql`; Cobro = lake = 58/58 (`evidence/replay_v2.md`) |
| Replay en las dos fechas con antes/después | hecho | `make replay` → `evidence/replay_v1.md`, `evidence/replay_v2.md` |
| Verificación de regresión | hecho | `make check` (golden `poc/checks/expected_identity.json`); `make test` |
| Instrucciones para otro ingeniero | hecho | `docs/es/RUNBOOK.md` (también `.pt.md`, `.en.md`) |
| Corre en contenedor sin red | hecho | `docker build -t handle-identity .` y `docker run --rm --network none handle-identity`: 41 pruebas OK, exit 0. Salida completa en `evidence/docker_run.txt`. |
| Una página | hecho | `docs/es/ONE_PAGER.md` |
| Veredicto del PR-17 + una verificación | hecho | `docs/es/PR17_VERDICT.md`; `make pr17`; `evidence/pr17_check.txt` |
| Entrega 1 día hábil antes de la revisión | no hecho (pendiente) | correo de entrega, fuera del repositorio |

## "A useful result shows"

| Ítem | Estado | Evidencia / comando |
|---|---|---|
| Qué puede decir el producto sobre un cliente y la cartera, incluidas notas, reportes y preferencias cuando la fuente cambia | parcial | Identidad y notas: hecho (notas 9/11 4 ok, 4 redirigidas, 0 huérfanas, 1 alertada, `evidence/replay_v2.md`); `python -X utf8 poc/checks/check_cobro_web.py`. Reportes y adeudado: no hecho |
| Acciones que esperan a una persona vs acciones que una verificación permite | parcial | Control de "no contactar" por id estable (bloqueos 9/11: 3 → 7, `evidence/replay_v2.md`); cola de revisión `evidence/review_queue_*.json`; `docs/es/DECISIONS.md` D5 y L2 |
| Garantías de los jobs (superposición, reintento, caída, parada) y cómo saberlo | parcial | Solo el job de replay: candado `.lock` (salida 75), escritura atómica, llave de idempotencia en `evidence/identity/run.json` (`docs/es/DEMO.md`, "Si algo falla"). Jobs de Cobro (`sync`, `remind`): no hecho |
| Definiciones detrás de pantallas y acciones, y quién es dueño | parcial | `customer.key` con dueño y versión; otras definiciones (adeudado, vencido, pagado) en `docs/es/DECISIONS.md` L1 y `docs/es/DECISOES_HUMANAS.md` §2 |
| Qué construir primero y qué no construir | hecho | `docs/es/ONE_PAGER.md` |

## "Be ready to"

| Ítem | Estado | Evidencia / comando |
|---|---|---|
| Rastrear un valor hasta la fuente | hecho | `make trace CUSTOMER="Joao Pedro da Costa Lima"` (o `python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 --rule-version v1`) |
| Mostrar qué pasa en el refresh del 9/11 | hecho | `evidence/replay_v1.md` vs `replay_v2.md` (ids cambiados 6 → 1); `poc/checks/check_cobro_web.py` |
| Explicar algo que elegimos no hacer | hecho | `docs/es/PRESENTATION.md` bloque 7 |
| Predecir un cambio pequeño, editarlo y correrlo en 10 minutos | hecho | `docs/es/RUNBOOK.md` §3 (58 → 54, sello `#92be8a5c`, el check falla con 28 diferencias; medido el 2026-12-08) |
| Situación pasada (3 min) | hecho | `docs/es/PAST_SITUATION.md` (caso real del autor, 180 s) |
| Guion de demostración | hecho | `docs/es/DEMO.md` |

## Promesas públicas de Handle (sitio leído el 2026-12-08)

| Promesa | Estado en la POC | Evidencia / comando |
|---|---|---|
| Capa 1 (System of Record), objeto Clientes, base de los agentes[^1] | hecho para identidad | `lab/rules/identity.py`; Cobro = lake 58/58 (`evidence/replay_v2.md`) |
| "Aislamiento total por cliente"[^1] | hecho | grupos entre corredurías 7 → 0 (`evidence/replay_v2.md`) |
| "Registro completo de cada acción del agente"[^1] | parcial | sello en toda salida; `make trace`; falta el diario de uniones con deshacer |
| "puntos de control humanos que tú defines"[^1] | parcial | `registry.json` + `make check` + `evidence/review_queue_*.json`; sin pantalla de revisión |
| Pagos: "Nunca la da por pagada solo porque el cliente lo dijo"; parcialidad ausente "no verificable"[^2] | no hecho (solo visualización) | el trace muestra `TBD` como desconocido; Cobro acepta "paid" del equipo (`lab/cobro/README.md:26`). Brecha L1 en `docs/es/DECISIONS.md` |
| Cobranza: llamada sin aprobación previa; escala tras 5 intentos[^3] | no hecho | 5 hogares con el mismo nombre (`evidence/households_2026-11-0{2,9}.json`). Brecha L2 |
| Muchas aseguradoras (se citan GNP y Quálitas)[^3] | hecho como verificación | `make pr17` → 39 / 146 / 0 ids cambiados (`evidence/pr17_check.txt`) |

## Juicio humano

| Ítem | Estado | Evidencia |
|---|---|---|
| Dónde la decisión humana cambió la solución | hecho | `docs/es/DECISOES_HUMANAS.md` |

[^1]: usehandle.ai/pt/plataforma, leído el 2026-12-08.
[^2]: usehandle.ai/pt/agentes/validacao-de-pagamentos, leído el 2026-12-08.
[^3]: usehandle.ai/pt/agentes/cobranca-multicanal, leído el 2026-12-08.
