# Demo script (12-15 minutes)

For anyone to follow. Fits in blocks 1-6 and 8 of `docs/en/PRESENTATION.md`. Numbers from `evidence/` or from the output of the commands themselves.

Commands from the repository root, in PowerShell. Ports as parameters:

```powershell
$PORTAL_PORT = 8780     # carrier portal (Brújula)
$COBRO_PORT  = 8781     # new Cobro
$ORIG_PORT   = 8782     # original Cobro, only for step 1
```

The lab READMEs use other ports by default. Do not use 8765 on this machine.

---

## 0. Preparation (before starting, ~2 min)

```powershell
python --version                       # 3.11 or newer
$env:HANDLE_TMP = "$PWD\.scratch\tmp"
.\run.ps1 all
```
**Expected:** `OK identity check`, `Ran 41 tests ... OK`, trace printed, exit 0.
Check that the ports are free: `netstat -ano | findstr ":8780 :8781 :8782"`. No lines = free. On Windows a second server opens the same port without an error and requests go to the old process.

Open in tabs: `evidence/replay_v2.md` (at the waterfall) and `lab/rules/registry.json`.

**What to say:** "Everything I will show comes out of this command; nothing is calculated by hand."

## 1. The problem in the original Cobro (~2 min)

The original lives in `lab_pristine/` and must not be changed. Use a separate state and do not write bytecode there:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
python -X utf8 lab_pristine/cobro/app.py refresh --as-of 2026-11-09 --state .scratch\tmp\cobro_original.sqlite
python -X utf8 lab_pristine/cobro/app.py --port $ORIG_PORT --state .scratch\tmp\cobro_original.sqlite
```

Open `http://localhost:8782/customers/customer-5dfce41240f6?broker=alder` (João Pedro da Costa Lima's id on 9 Nov, v1).
**Point out:** receipt `RC-371499-03` of 709.89 USD belongs to **Birch** and shows on **Alder's** page. Screen balance 709.89.
Extra: `http://localhost:8782/api/receipts?broker=birch` → total 59,113.15 in the 2 Nov book (Cobro's initial state) = 15,040.88 USD + 44,072.27 BRL added without exchange rate.
**Number to show:** 7 customers mix brokers on both dates (`evidence/replay_v1.md`, "Grupos cross-broker").

**What to say:** "The portal separates the brokers. Cobro is what mixes them. One broker sees another's data."

Stop the server (Ctrl+C).

## 2. The rule's single home (~1.5 min)

Show `lab/rules/registry.json`, entry `customer.key`: `active`, `versions.v1`, `versions.v2` (`scope`, `name_fallback.requires_birth_date`, `tax_id_fit`, `address`).

```powershell
Select-String -Path lab/cobro/*.py, lab/lake/run.py -Pattern "identity"
```
**Point out:** Cobro (`dn7.py`, `pipeline.py`) and lake (`run.py`) import the same `lab/rules/identity.py`. There is no second copy.

**What to say:** "Parameters are configuration; interpretation is code. Both consumers read the same place."

## 3. Replay over both dates (~2 min)

```powershell
.\run.ps1 replay
```
Open `evidence/replay_v2.md`.
**Point out:**
- Stamp `customer.key@v2#28d8795b`.
- Cobro / lake: 9 Nov before 58 / 65, after 58 / 58. On 2 Nov: 57 / 64 → 58 / 58.
- Waterfall 9 Nov: 58 → 65 → 69 → 74 → 60 → 58.
- Cross-broker groups 7 → 0.

**What to say:** "The total is the same, the composition is not. The count does not measure quality; the waterfall shows who changed at each step."

## 4. The 9 Nov refresh (~1.5 min)

```powershell
python -X utf8 poc/checks/check_cobro_web.py
```
**Expected:** 5 `OK` lines, including NOTE-103 in the alert band.
**Point out in `replay_v1.md` × `replay_v2.md`:** notes ok/redir/orphan/alerted 3/1/2/0 → 4/4/0/1; members that change id 6 → 1.

Optional, with the server (without `-I` on Windows):
```powershell
python -X utf8 lab/cobro/app.py --port $COBRO_PORT --state poc/state/cobro.sqlite
```
Refresh to 9 Nov on the screen and show the "Notes without a customer" band.

**What to say:** "Alder ticket 9 Nov: the note no longer disappears. If it loses its target, it shows as an alert."

## 5. Trace the 709.89 back to the source (~1.5 min)

```powershell
python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 --rule-version v1
python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 --rule-version v2
```
**Point out:**
- v1: one customer with `brokers=['alder','birch']`; receipt `brujula:birch:P-1296:RC-371499-03 709.89 USD <- captures/2026-11-09/brujula/birch/receipts.json records[2]`.
- v2: two customers. Alder balance 249.75; Birch 2340.53 BRL + 709.89 USD, currency mix flagged. `inferred_tax_id=CL780624F` with `from_member` and reason.
- The trace gives the JSON index; the file line is 26 (`Select-String -Path lab/captures/2026-11-09/brujula/birch/receipts.json -Pattern 709.89`).

**What to say:** "From the screen to the carrier's file, with the rule version that decided."

## 6. Impact on actions (~1 min)

`evidence/replay_v2.md`, table "Impacto nos lembretes".
**Point out:** changed recipient 9 per date (2 Nov: 5 + 4; 9 Nov: 4 + 5). Blocked by "do not contact" 9 Nov: 3 → 7 (alder 1 → 2, birch 2 → 5). Sendable 9 Nov: 27 → 22.

**What to say:** "Blocking more is the right effect: Renata, from the Birch 10 Nov ticket, is now blocked by the stable id."

## 7. Live edit (~2.5 min)

Predict out loud: "If the name no longer requires a date, 58 becomes 54 on both dates, Cobro and lake equal, and the check fails."

1. In `lab/rules/registry.json`, switch `versions.v2.name_fallback.requires_birth_date` from `true` to `false`.
2. Run:
   ```powershell
   .\run.ps1 replay
   .\run.ps1 check
   ```
3. **Expected:** Cobro 54/54, lake 54/54; stamp `customer.key@v2#92be8a5c`; check with exit 1 and `28 problem(s)`; name-only groups 1 → 3 (Sofía Castillo Mora, Teresa Mendoza Solís, Rodrigo Ferreira). The two Carlos Medina Torres stay separate. Households also drop (10 → 8, 9 → 7; same name 5 → 3).
4. Switch back to `true`, run `.\run.ps1 replay` and `.\run.ps1 check` → `OK identity check`.

**What to say:** "One configuration line changes the stamp, and the golden stops it from going in without review."

## 8. PR-17 check (~1 min)

```powershell
.\run.ps1 pr17
```
Compare with `evidence/pr17_check.txt`.
**Point out:** existing ids changed: A (original lab + PR) 39; B1 (our rule + PR without adaptation) 146; B2 (with the active rule and the ledger) 0. Cross-broker merges 2 / 2 / 0. RV/AJ charges dropped: 6 in all three.

**What to say:** "Verdict: request changes. Every new carrier is a PR like this one."

## 9. Container without network (~1 min, or show recorded)

```powershell
# only if `docker` is not on PATH: add Docker Desktop's resources\bin folder to $env:PATH
docker build -t handle-identity .
docker run --rm --network none handle-identity
```
The build needs network once (base image). The run does not use network.
**Expected:** the same output as step 0 (`OK identity check`, 41 tests OK; recorded in `evidence/docker_run.txt`).

**What to say:** "It runs without network; the same command for any engineer."

---

## If something fails

| Symptom | Likely cause | What to do |
|---|---|---|
| Page opens but shows old data | another process on the same port | `netstat -ano \| findstr :8781`; kill the old PID or change `$COBRO_PORT` |
| Cobro cannot find files | ran with `-I` on Windows | run with `python -X utf8`, without `-I` |
| Count 58/59 instead of 57/58 in the original | UTF-8 missing | add `-X utf8` |
| `exit 75` on replay | `.lock` from a previous run | make sure no replay is running and delete `evidence/identity/.lock` |
| Red check outside the live edit | `registry.json` was not restored | set `requires_birth_date` back to `true`; replay; check |
| Docker not found | CLI not on PATH | add Docker Desktop's `resources\bin` folder to PATH; Docker Desktop open |
| No time or no network | — | show `evidence/replay_v1.md`, `replay_v2.md` and `pr17_check.txt`: they are the recorded output of the same commands |

Always finish with the rule restored and `.\run.ps1 check` green.
