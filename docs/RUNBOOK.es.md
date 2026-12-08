# RUNBOOK — regla `customer.key` (identidad del cliente)

> También en portugués (`RUNBOOK.pt.md`) e inglés (`RUNBOOK.en.md`).

## 1. El único lugar para cambiar la regla

Archivo `lab/rules/registry.json`, entrada `"id": "customer.key"`:

- `active`: qué versión aplica (`v1` = comportamiento anterior del DN-7, `v2` = regla nueva).
- `versions.v2.*`: los parámetros. Los más útiles en una conversación:
  - `name_fallback.requires_birth_date`: los registros sin documento solo se unen si coinciden nombre **y** fecha de nacimiento.
  - `scope`: `broker` (las corredurías nunca se unen) o `global`.
  - `tax_id.placeholders`, `tax_id.validate_check`: qué cuenta como documento válido.
  - `tax_id_fit` (adendo 13.3): cruza el documento con el nombre y la fecha de nacimiento. El formato del documento del ejercicio es: 2 letras = inicial de cada apellido, 6 dígitos = nacimiento `AAMMDD` (`lab/source-notes/tax-id-format.md`).
    - `on_initials_mismatch`: `drop_tax_flag` (las iniciales no coinciden: el documento es de otra persona; el registro sale del grupo y entra al reporte de calidad `tax_id_not_owned`) o `keep`.
    - `on_date_mismatch`: `reassign_or_review` (las iniciales coinciden y la fecha no: si existe otro documento de la misma correduría que coincide por completo, el registro pasa a él; si no existe, va a la cola de revisión), `review` o `keep`.
    - `on_missing_date_initials_fit`: `join_if_same_name` (sin fecha, las iniciales coinciden y el nombre normalizado es igual al del dueño: se une) o `review`.
    - `infer_tax_from_name_birth`: un registro sin documento con el mismo nombre y fecha que un registro cuyo documento coincide entra al grupo. El documento pasa a ser el campo derivado `inferred_tax_id` (con `from_member` y `rule_version`). El campo crudo de la fuente nunca se modifica.
    - `surname_particles`, `single_surname_letter`, `organization_kinds`: cómo se calculan las iniciales.
  - `address` (adendo 13.5): la dirección **confirma, nunca une sola**. Campos de origen: Brújula `address`, Aurora `endereco` (el CRM no tiene). Normalización `address_norm.v1`: sin acentos, minúsculas, espacios y puntuación colapsados.
    - `name_address_match`: un registro sin documento propio (sin documento, documento inválido o `tax_id_not_owned`) con nombre **y** dirección normalizados iguales a los de un registro de la misma correduría cuyo documento coincide por completo, y sin fecha de nacimiento en conflicto (ausente se permite; presente debe ser igual) → entra a ese cliente, reason `name_address_match`, `inferred_tax_id` con `via=name_address_match`. Requiere exactamente un documento candidato. Casos: Clara (BI-18195 → AM860504Q) y Elena (AL-30461 → NG850519U); la marca `tax_id_not_owned` se mantiene.
    - `households`: genera `evidence/households_<fecha>.json` (vínculo de hogar, no identidad).
    - `enabled: false` desactiva todo el bloque.

El código que interpreta estos parámetros está en `lab/rules/identity.py`. Cobro (`lab/cobro/dn7.py`, `pipeline.py`) y el lake (`lab/lake/run.py` + `*.sql`) importan ese mismo módulo. No existe una segunda copia de la regla.

Cada salida lleva un **sello** (`rule_version`), por ejemplo `customer.key@v2#28d8795b`. El hash cambia siempre que cambia cualquier parámetro, aunque la etiqueta siga siendo `v2`.

## 2. Comandos

| Objetivo | Windows | Linux / contenedor |
|---|---|---|
| todo | `.\run.ps1 all` | `make all` o `./run.sh all` |
| replay (antes/después) | `.\run.ps1 replay` | `make replay` |
| regresión contra el golden | `.\run.ps1 check` | `make check` |
| pruebas | `.\run.ps1 test` | `make test` |
| rastrear un valor | `.\run.ps1 trace` (variables `CUSTOMER`, `AS_OF`, `RULE_VERSION`) | `make trace CUSTOMER="Joao Pedro da Costa Lima"` |
| verificación del PR-17 | `.\run.ps1 pr17` | `make pr17` |

En Windows, `run.ps1` define `TMP`/`TEMP` como `.scratch\tmp` (inside the repo folder), o como el valor de `HANDLE_TMP`.

Contenedor (sin red):
```sh
docker build -t handle-identity .
docker run --rm --network none handle-identity
```

Salidas:
- `evidence/replay_v1.{json,md}` y `evidence/replay_v2.{json,md}`: conteos antes/después por fecha de captura.
- `evidence/review_queue_<fecha>.json`: solo la regla 6 del 13.3 (las iniciales coinciden, la fecha está en conflicto y no hay documento alternativo). Con los datos del lab queda vacía (era 38 antes del 13.3).
- `evidence/quality_flags_<fecha>.json`: reporte de calidad de la fuente (`tax_id_not_owned`, `tax_id_reassigned`). No es cola de revisión: son documentos erróneos en el origen para que la correduría los corrija.
- `evidence/households_<fecha>.json`: clientes **distintos** de la misma correduría con la misma dirección normalizada (nunca cruza corredurías). `same_name_household=true` cuando dos de ellos tienen el mismo nombre normalizado (riesgo de recordatorio al familiar equivocado; la protección del recordatorio es evolución, no está implementada). El 2/11: 10 hogares, 5 con el mismo nombre; el 9/11: 9 y 5.
- `replay_v2.md` también trae: resultado por registro (v1 × v2), impacto en los recordatorios (permitidos, bloqueados por no contactar/pausa, destinatario cambiado, revisión) y la descomposición paso a paso (waterfall) del conteo de clientes. La lista completa de miembros por paso está en `replay_v2.json` → `waterfall`; el resultado de cada registro está en `evidence/identity/records-<versión>-<fecha>.json`.
- `evidence/identity/`: grupos, alertas, notas, borradores, eval y `run.json` con hashes y llave de idempotencia.
- `poc/state/identity/v2/ledger-<fecha>.json`: ledger de ids estables y redirecciones.

## 3. Editar la regla en vivo (menos de 10 minutos)

1. Abre `lab/rules/registry.json` y cambia `versions.v2.name_fallback.requires_birth_date` de `true` a `false`.
2. Corre `.\run.ps1 replay` y después `.\run.ps1 check`. Tarda unos 8 segundos.
3. Resultado esperado (medido el 2026-12-08):
   - Los clientes bajan de 58 a 54 en ambas fechas (2/11 y 9/11), **iguales en Cobro y en el lake**.
   - El sello cambia a `customer.key@v2#92be8a5c`.
   - El check falla con exit 1 (28 diferencias). Tres grupos pasan a unirse solo por nombre, sin fecha: Sofía Castillo Mora (alder, 3 registros), Teresa Mendoza Solís (birch, 2) y Rodrigo Ferreira (birch, 3). Los grupos solo por nombre van de 1 a 3. Los dos Carlos Medina Torres **siguen separados**, porque ahora cada uno hereda un documento por la regla 2 del 13.3. Clara y Elena siguen unidas por nombre+dirección (`name_address_match` tiene prioridad sobre el fallback por nombre).
   - Para revisar la predicción antes de editar: el replay graba `waterfall` con los miembros afectados por paso.
4. Vuelve a `true` y el check queda en verde otra vez.
5. Para aceptar un cambio a propósito, después de la revisión humana: `python -I -X utf8 poc/checks/check_identity.py evidence/identity/summary.json poc/checks/expected_identity.json --write-golden`.

## 4. Cobro web

- Puertos: `PORTAL_PORT=8780`, `COBRO_PORT=8781`. Los puertos originales del README del lab son otros; en esta máquina el 8765 está ocupado.
- En Windows, corre **sin** `-I` (con `-I` Cobro pierde el directorio del script) y con el estado fuera de `lab/`:
  `python -X utf8 lab/cobro/app.py --port 8781 --state poc/state/cobro.sqlite`
- Antes de levantarlo, revisa que el puerto esté libre: `netstat -ano | findstr :8781`. En Windows un segundo servidor puede abrir el mismo puerto sin error, y las peticiones van al proceso anterior.
- Verificación sin abrir puerto: `python -X utf8 poc/checks/check_cobro_web.py`. Hace el refresh al 9/11 y confirma que las notas siguen el id estable y que la NOTE-103 aparece en la franja de alerta.

## 5. Rastrear un valor

`python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 --rule-version v1` muestra:
- el saldo que muestra Cobro;
- los recibos y las pólizas;
- los registros miembros, con archivo y línea de captura;
- la llave calculada y el sello de la regla.

En v1, los 709.89 USD de Birch aparecen en un cliente que también tiene registros de Alder. En v2 quedan separados por correduría: un cliente por correduría (antes del 13.3 eran 4). El registro de Brújula sin documento muestra `inferred_tax_id=CL780624F`, de qué registro vino y el motivo (`name_birth_matches_documented_record`). Valores como `TBD` o `A DEFINIR` aparecen como "desconocido": Cobro muestra 0.00 en esos casos.
