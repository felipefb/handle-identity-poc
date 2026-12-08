# Guion de demostración (12-15 minutos)

Para que cualquier persona lo siga. Cabe en los bloques 1-6 y 8 de `docs/es/PRESENTATION.md`. Números de `evidence/` o de la salida de los propios comandos.

Comandos desde la raíz del repositorio, en PowerShell. Puertos como parámetro:

```powershell
$PORTAL_PORT = 8780     # portal de la aseguradora (Brújula)
$COBRO_PORT  = 8781     # Cobro nuevo
$ORIG_PORT   = 8782     # Cobro original, solo para el paso 1
```

Los README del lab usan otros puertos por defecto. No uses el 8765 en esta máquina.

---

## 0. Preparación (antes de empezar, ~2 min)

```powershell
python --version                       # 3.11 o más nuevo
$env:HANDLE_TMP = "$PWD\.scratch\tmp"
.\run.ps1 all
```
**Esperado:** `OK identity check`, `Ran 41 tests ... OK`, trace impreso, exit 0.
Revisa que los puertos estén libres: `netstat -ano | findstr ":8780 :8781 :8782"`. Sin líneas = libre. En Windows un segundo servidor abre el mismo puerto sin error y las peticiones van al proceso anterior.

Abrir en pestañas: `evidence/replay_v2.md` (en el waterfall) y `lab/rules/registry.json`.

**Qué decir:** "Todo lo que voy a mostrar sale de este comando; nada se calcula a mano."

## 1. El problema en el Cobro original (~2 min)

El original está en `lab_pristine/` y no se puede modificar. Usa un estado aparte y no escribas bytecode ahí:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
python -X utf8 lab_pristine/cobro/app.py refresh --as-of 2026-11-09 --state .scratch\tmp\cobro_original.sqlite
python -X utf8 lab_pristine/cobro/app.py --port $ORIG_PORT --state .scratch\tmp\cobro_original.sqlite
```

Abrir `http://localhost:8782/customers/customer-5dfce41240f6?broker=alder` (id de João Pedro da Costa Lima el 9/11, v1).
**Señalar:** el recibo `RC-371499-03` de 709.89 USD es de **Birch** y aparece en la página de **Alder**. Saldo en pantalla 709.89.
Extra: `http://localhost:8782/api/receipts?broker=birch` → total 59,113.15 en el libro del 2/11 (estado inicial de Cobro) = 15,040.88 USD + 44,072.27 BRL sumados sin tipo de cambio.
**Número a mostrar:** 7 clientes mezclan corredurías en ambas fechas (`evidence/replay_v1.md`, "Grupos cross-broker").

**Qué decir:** "El portal separa las corredurías. El que las mezcla es Cobro. Una correduría ve datos de otra."

Detener el servidor (Ctrl+C).

## 2. El lugar único de la regla (~1,5 min)

Mostrar `lab/rules/registry.json`, entrada `customer.key`: `active`, `versions.v1`, `versions.v2` (`scope`, `name_fallback.requires_birth_date`, `tax_id_fit`, `address`).

```powershell
Select-String -Path lab/cobro/*.py, lab/lake/run.py -Pattern "identity"
```
**Señalar:** Cobro (`dn7.py`, `pipeline.py`) y lake (`run.py`) importan el mismo `lab/rules/identity.py`. No hay una segunda copia.

**Qué decir:** "El parámetro es configuración; la interpretación es código. Los dos consumidores leen el mismo lugar."

## 3. Replay en las dos fechas (~2 min)

```powershell
.\run.ps1 replay
```
Abrir `evidence/replay_v2.md`.
**Señalar:**
- Sello `customer.key@v2#28d8795b`.
- Cobro / lake: 9/11 antes 58 / 65, después 58 / 58. El 2/11: 57 / 64 → 58 / 58.
- Waterfall 9/11: 58 → 65 → 69 → 74 → 60 → 58.
- Grupos entre corredurías 7 → 0.

**Qué decir:** "El total es igual, la composición no. El conteo no mide calidad; el waterfall muestra quién cambió en cada paso."

## 4. El refresh del 9/11 (~1,5 min)

```powershell
python -X utf8 poc/checks/check_cobro_web.py
```
**Esperado:** 5 líneas `OK`, incluida la NOTE-103 en la franja de alerta.
**Señalar en `replay_v1.md` × `replay_v2.md`:** notas ok/redir/huérfanas/alertadas 3/1/2/0 → 4/4/0/1; miembros que cambian de id 6 → 1.

Opcional, con servidor (sin `-I` en Windows):
```powershell
python -X utf8 lab/cobro/app.py --port $COBRO_PORT --state poc/state/cobro.sqlite
```
Hacer refresh al 9/11 en la pantalla y mostrar la franja "Notes without a customer".

**Qué decir:** "Ticket de Alder 9/11: la nota ya no desaparece. Si pierde su destino, aparece como alerta."

## 5. Rastrear el 709.89 hasta la fuente (~1,5 min)

```powershell
python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 --rule-version v1
python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 --rule-version v2
```
**Señalar:**
- v1: un cliente con `brokers=['alder','birch']`; recibo `brujula:birch:P-1296:RC-371499-03 709.89 USD <- captures/2026-11-09/brujula/birch/receipts.json records[2]`.
- v2: dos clientes. Alder saldo 249.75; Birch 2340.53 BRL + 709.89 USD, mezcla de monedas señalada. `inferred_tax_id=CL780624F` con `from_member` y motivo.
- El trace da el índice en el JSON; la línea del archivo es la 26 (`Select-String -Path lab/captures/2026-11-09/brujula/birch/receipts.json -Pattern 709.89`).

**Qué decir:** "De la pantalla al archivo de la aseguradora, con la versión de la regla que decidió."

## 6. Impacto en las acciones (~1 min)

`evidence/replay_v2.md`, tabla "Impacto nos lembretes".
**Señalar:** destinatario cambiado 9 por fecha (2/11: 5 + 4; 9/11: 4 + 5). Bloqueados por "no contactar" 9/11: 3 → 7 (alder 1 → 2, birch 2 → 5). Enviables 9/11: 27 → 22.

**Qué decir:** "Bloquear más es el efecto correcto: Renata, del ticket Birch 10/11, ahora queda bloqueada por el id estable."

## 7. Edición en vivo (~2,5 min)

Predecir en voz alta: "Si el nombre deja de exigir fecha, 58 pasa a 54 en ambas fechas, Cobro y lake iguales, y el check falla."

1. En `lab/rules/registry.json`, cambiar `versions.v2.name_fallback.requires_birth_date` de `true` a `false`.
2. Correr:
   ```powershell
   .\run.ps1 replay
   .\run.ps1 check
   ```
3. **Esperado:** Cobro 54/54, lake 54/54; sello `customer.key@v2#92be8a5c`; check con exit 1 y `28 problem(s)`; grupos solo por nombre 1 → 3 (Sofía Castillo Mora, Teresa Mendoza Solís, Rodrigo Ferreira). Los dos Carlos Medina Torres siguen separados. Los hogares también bajan (10 → 8, 9 → 7; mismo nombre 5 → 3).
4. Volver a `true`, correr `.\run.ps1 replay` y `.\run.ps1 check` → `OK identity check`.

**Qué decir:** "Una línea de configuración cambia el sello, y el golden impide que entre sin revisión."

## 8. Verificación del PR-17 (~1 min)

```powershell
.\run.ps1 pr17
```
Comparar con `evidence/pr17_check.txt`.
**Señalar:** ids existentes cambiados: A (lab original + PR) 39; B1 (nuestra regla + PR sin adaptar) 146; B2 (con la regla activa y el ledger) 0. Uniones entre corredurías 2 / 2 / 0. Cobros RV/AJ descartados: 6 en los tres.

**Qué decir:** "Veredicto: pedir cambios. Cada aseguradora nueva es un PR como este."

## 9. Contenedor sin red (~1 min, o mostrar grabado)

```powershell
# only if `docker` is not on PATH: add Docker Desktop's resources\bin folder to $env:PATH
docker build -t handle-identity .
docker run --rm --network none handle-identity
```
El build necesita red una vez (imagen base). El run no usa red.
**Esperado:** la misma salida del paso 0 (`OK identity check`, 41 pruebas OK; registrado en `evidence/docker_run.txt`).

**Qué decir:** "Corre sin red; el mismo comando para cualquier ingeniero."

---

## Si algo falla

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| La página abre pero muestra datos viejos | otro proceso en el mismo puerto | `netstat -ano \| findstr :8781`; terminar el PID anterior o cambiar `$COBRO_PORT` |
| Cobro no encuentra archivos | se corrió con `-I` en Windows | correr con `python -X utf8`, sin `-I` |
| Conteo 58/59 en lugar de 57/58 en el original | falta UTF-8 | agregar `-X utf8` |
| `exit 75` en el replay | candado `.lock` de una ejecución anterior | confirmar que no hay replay corriendo y borrar `evidence/identity/.lock` |
| Check en rojo fuera de la edición en vivo | `registry.json` no se restauró | volver `requires_birth_date` a `true`; replay; check |
| Docker no encontrado | PATH sin el CLI | agregar Docker Desktop's `resources\bin` folder al PATH; Docker Desktop abierto |
| Sin tiempo o sin red | — | mostrar `evidence/replay_v1.md`, `replay_v2.md` y `pr17_check.txt`: son la salida grabada de los mismos comandos |

Terminar siempre con la regla restaurada y `.\run.ps1 check` en verde.
