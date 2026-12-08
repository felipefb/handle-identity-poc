# PR-17 (importación Cima): veredicto

- **Veredicto:** pedir cambios. Las 3 pruebas pasan en los dos escenarios, pero solo prueban el camino feliz (no comparan ids antes y después, no prueban RV/AJ ni `1240.50`).
- **Motivo:** el job reconstruye la identidad de todo el libro (`resolve(records)`). En el lab original cambian 39 de 146 ids y 2 clientes de Cima unen las corredurías alder y birch. Sobre nuestra regla v2 es peor: sin `rule`, `dn7.resolve` cae en la v1, así que **cambian 146 de 146 ids** y el libro mantiene el sello `customer.key@v2`, que queda falso.
- **Con nuestra regla:** llamando a la regla activa + el ledger (registro de ids estables), con 3 líneas cambiadas solo en la copia: cambian 0 de 146 ids, 0 uniones entre corredurías (el `party_ref` queda acotado por correduría), 12 registros de Cima entran a clientes existentes, 18 clientes de Cima, y la reejecución mantiene los mismos ids.
- **Lo que sigue fallando aun con la regla:** 6 de 12 cobros RV/AJ descartados sin aviso; `money('1240.50')` = 124050.0 y valores en `float`; `premium_parts` de los PAC como texto crudo; FRT `BAIXA` se vuelve `cancelled` (según el README, la póliza fue sustituida).
- **Comando:** `python -I -B -X utf8 poc/checks/check_pr17_on_rule.py .scratch/pr17v2 .scratch/tmp` (log en `evidence/pr17_check.txt`).
- **Resultado:** ids cambiados A=39, B1=146, B2=0; uniones entre corredurías A=2, B1=2, B2=0; RV/AJ descartados = 6 en los tres escenarios.
- **Para ser mergeable:** usar `identity.load_rule()` + `book['ledger']` (la regla única), sin copiar lógica de identidad; RV/AJ en cuarentena con conteo visible; `Decimal` y rechazo de formatos ambiguos; PAC normalizado; BAIXA del FRT mapeado según el README; pruebas de ids estables y de los casos negativos.
