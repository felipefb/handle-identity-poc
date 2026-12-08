# Roteiro de demonstração (12-15 minutos)

Para qualquer pessoa seguir. Cabe nos blocos 1-6 e 8 de `docs/PRESENTATION.pt.md`. Números de `evidence/` ou da saída dos próprios comandos.

Comandos a partir da raiz do repositório, em PowerShell. Portas como parâmetro:

```powershell
$PORTAL_PORT = 8780     # portal da seguradora (Brújula)
$COBRO_PORT  = 8781     # Cobro novo
$ORIG_PORT   = 8782     # Cobro original, só para o passo 1
```

Os READMEs do lab usam outras portas por padrão. Não use 8765 nesta máquina.

---

## 0. Preparação (antes de começar, ~2 min)

```powershell
python --version                       # 3.11 ou mais novo
$env:HANDLE_TMP = "$PWD\.scratch\tmp"
.\run.ps1 all
```
**Esperado:** `OK identity check`, `Ran 41 tests ... OK`, trace impresso, exit 0.
Confira as portas livres: `netstat -ano | findstr ":8780 :8781 :8782"`. Sem linhas = livre. No Windows um segundo servidor abre a mesma porta sem erro e as requisições vão ao processo antigo.

Abrir em abas: `evidence/replay_v2.md` (no waterfall) e `lab/rules/registry.json`.

**O que dizer:** "Tudo que vou mostrar sai deste comando; nada é calculado à mão."

## 1. O problema no Cobro original (~2 min)

O original fica em `lab_pristine/` e não pode ser alterado. Use um estado separado e não grave bytecode lá:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
python -X utf8 lab_pristine/cobro/app.py refresh --as-of 2026-11-09 --state .scratch\tmp\cobro_original.sqlite
python -X utf8 lab_pristine/cobro/app.py --port $ORIG_PORT --state .scratch\tmp\cobro_original.sqlite
```

Abrir `http://localhost:8782/customers/customer-5dfce41240f6?broker=alder` (id do João Pedro da Costa Lima em 9/11, v1).
**Apontar:** o recibo `RC-371499-03` de 709.89 USD é da **Birch** e aparece na página da **Alder**. Saldo da tela 709.89.
Extra: `http://localhost:8782/api/receipts?broker=birch` → total 59,113.15 no livro de 2/11 (estado inicial do Cobro) = 15,040.88 USD + 44,072.27 BRL somados sem câmbio.
**Número para mostrar:** 7 clientes misturam corretoras nas duas datas (`evidence/replay_v1.md`, "Grupos cross-broker").

**O que dizer:** "O portal separa as corretoras. Quem mistura é o Cobro. Uma corretora vê dado da outra."

Parar o servidor (Ctrl+C).

## 2. A casa única da regra (~1,5 min)

Mostrar `lab/rules/registry.json`, entrada `customer.key`: `active`, `versions.v1`, `versions.v2` (`scope`, `name_fallback.requires_birth_date`, `tax_id_fit`, `address`).

```powershell
Select-String -Path lab/cobro/*.py, lab/lake/run.py -Pattern "identity"
```
**Apontar:** Cobro (`dn7.py`, `pipeline.py`) e lake (`run.py`) importam o mesmo `lab/rules/identity.py`. Não há segunda cópia.

**O que dizer:** "Parâmetro é configuração; interpretação é código. Os dois consumidores leem o mesmo lugar."

## 3. Replay nas duas datas (~2 min)

```powershell
.\run.ps1 replay
```
Abrir `evidence/replay_v2.md`.
**Apontar:**
- Selo `customer.key@v2#28d8795b`.
- Cobro / lake: 9/11 antes 58 / 65, depois 58 / 58. Em 2/11: 57 / 64 → 58 / 58.
- Waterfall 9/11: 58 → 65 → 69 → 74 → 60 → 58.
- Grupos entre corretoras 7 → 0.

**O que dizer:** "O total é igual, a composição não. A contagem não mede qualidade; o waterfall mostra quem mudou em cada passo."

## 4. O refresh de 9/11 (~1,5 min)

```powershell
python -X utf8 poc/checks/check_cobro_web.py
```
**Esperado:** 5 linhas `OK`, incluindo a NOTE-103 na faixa de alerta.
**Apontar em `replay_v1.md` × `replay_v2.md`:** notas ok/redir/órfãs/alertadas 3/1/2/0 → 4/4/0/1; membros que trocam de id 6 → 1.

Opcional, com servidor (sem `-I` no Windows):
```powershell
python -X utf8 lab/cobro/app.py --port $COBRO_PORT --state poc/state/cobro.sqlite
```
Refresh para 9/11 na tela e mostrar a faixa "Notes without a customer".

**O que dizer:** "Ticket da Alder 9/11: a nota não some mais. Se perde o destino, aparece como alerta."

## 5. Rastrear o 709.89 até a fonte (~1,5 min)

```powershell
python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 --rule-version v1
python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 --rule-version v2
```
**Apontar:**
- v1: um cliente com `brokers=['alder','birch']`; recibo `brujula:birch:P-1296:RC-371499-03 709.89 USD <- captures/2026-11-09/brujula/birch/receipts.json records[2]`.
- v2: dois clientes. Alder saldo 249.75; Birch 2340.53 BRL + 709.89 USD, mistura de moedas sinalizada. `inferred_tax_id=CL780624F` com `from_member` e motivo.
- O trace dá índice no JSON; a linha do arquivo é a 26 (`Select-String -Path lab/captures/2026-11-09/brujula/birch/receipts.json -Pattern 709.89`).

**O que dizer:** "Da tela ao arquivo da seguradora, com a versão da regra que decidiu."

## 6. Impacto nas ações (~1 min)

`evidence/replay_v2.md`, tabela "Impacto nos lembretes".
**Apontar:** destinatário alterado 9 por data (2/11: 5 + 4; 9/11: 4 + 5). Bloqueados por "não contatar" 9/11: 3 → 7 (alder 1 → 2, birch 2 → 5). Enviáveis 9/11: 27 → 22.

**O que dizer:** "Bloquear mais é o efeito certo: a Renata, do ticket Birch 10/11, agora é bloqueada pelo id estável."

## 7. Edição ao vivo (~2,5 min)

Prever em voz alta: "Se o nome deixar de exigir data, 58 vira 54 nas duas datas, Cobro e lake iguais, e o check falha."

1. Em `lab/rules/registry.json`, trocar `versions.v2.name_fallback.requires_birth_date` de `true` para `false`.
2. Rodar:
   ```powershell
   .\run.ps1 replay
   .\run.ps1 check
   ```
3. **Esperado:** Cobro 54/54, lake 54/54; selo `customer.key@v2#92be8a5c`; check com exit 1 e `28 problem(s)`; grupos só por nome 1 → 3 (Sofía Castillo Mora, Teresa Mendoza Solís, Rodrigo Ferreira). Os dois Carlos Medina Torres continuam separados. Domicílios também caem (10 → 8, 9 → 7; mesmo nome 5 → 3).
4. Voltar para `true`, rodar `.\run.ps1 replay` e `.\run.ps1 check` → `OK identity check`.

**O que dizer:** "Uma linha de configuração muda o selo, e o golden impede que isso entre sem revisão."

## 8. Checagem do PR-17 (~1 min)

```powershell
.\run.ps1 pr17
```
Comparar com `evidence/pr17_check.txt`.
**Apontar:** ids existentes alterados: A (lab original + PR) 39; B1 (nossa regra + PR sem adaptação) 146; B2 (com a regra ativa e o ledger) 0. Junções entre corretoras 2 / 2 / 0. Cobranças RV/AJ descartadas: 6 nos três.

**O que dizer:** "Veredito: pedir mudanças. Cada seguradora nova é um PR como este."

## 9. Container sem rede (~1 min, ou mostrar gravado)

```powershell
# only if `docker` is not on PATH: add Docker Desktop's resources\bin folder to $env:PATH
docker build -t handle-identity .
docker run --rm --network none handle-identity
```
O build precisa de rede uma vez (imagem base). O run não usa rede.
**Esperado:** a mesma saída do passo 0 (`OK identity check`, 41 testes OK; registrado em `evidence/docker_run.txt`).

**O que dizer:** "Roda sem rede; o mesmo comando para qualquer engenheiro."

---

## Se algo falhar

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| Página abre mas mostra dado velho | outro processo na mesma porta | `netstat -ano \| findstr :8781`; encerrar o PID antigo ou trocar `$COBRO_PORT` |
| Cobro não encontra arquivos | rodou com `-I` no Windows | rodar com `python -X utf8`, sem `-I` |
| Contagem 58/59 em vez de 57/58 no original | falta UTF-8 | adicionar `-X utf8` |
| `exit 75` no replay | trava `.lock` de execução anterior | conferir que não há replay rodando e apagar `evidence/identity/.lock` |
| Check vermelho fora da edição ao vivo | `registry.json` não foi restaurado | voltar `requires_birth_date` para `true`; replay; check |
| Docker não encontrado | PATH sem o CLI | incluir Docker Desktop's `resources\bin` folder no PATH; Docker Desktop aberto |
| Sem tempo ou sem rede | — | mostrar `evidence/replay_v1.md`, `replay_v2.md` e `pr17_check.txt`: são a saída gravada dos mesmos comandos |

Sempre terminar com a regra restaurada e `.\run.ps1 check` verde.
