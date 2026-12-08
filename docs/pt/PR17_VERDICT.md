# PR-17 (importação Cima): veredito

- **Veredito:** pedir mudanças. Os 3 testes passam nos dois cenários, mas só testam o caminho feliz (não comparam ids antes e depois, não testam RV/AJ nem `1240.50`).
- **Motivo:** o job reconstrói a identidade do livro inteiro (`resolve(records)`). No lab original, 39 de 146 ids mudam e 2 clientes da Cima juntam as corretoras alder e birch. Sobre a nossa regra v2 é pior: sem `rule`, o `dn7.resolve` cai na v1, então **146 de 146 ids mudam** e o livro continua com o selo `customer.key@v2`, que fica falso.
- **Com a nossa regra:** chamando a regra ativa + o ledger (registro de ids estáveis), em 3 linhas mudadas só na cópia: 0 dos 146 ids mudam, 0 junções entre corretoras (o `party_ref` fica escopado por corretora), 12 registros Cima entram em clientes já existentes, 18 clientes Cima, e o rerun mantém os mesmos ids.
- **O que continua falhando mesmo com a regra:** 6 de 12 cobranças RV/AJ descartadas sem aviso; `money('1240.50')` = 124050.0 e valores em `float`; `premium_parts` dos PAC em texto bruto; FRT `BAIXA` vira `cancelled` (pelo README, a apólice foi substituída).
- **Comando:** `python -I -B -X utf8 poc/checks/check_pr17_on_rule.py .scratch/pr17v2 .scratch/tmp` (log em `evidence/pr17_check.txt`).
- **Resultado:** ids alterados A=39, B1=146, B2=0; junções entre corretoras A=2, B1=2, B2=0; RV/AJ descartadas = 6 nos três cenários.
- **Para ser mergeável:** usar `identity.load_rule()` + `book['ledger']` (a regra única), sem copiar lógica de identidade; RV/AJ em quarentena com contagem visível; `Decimal` e rejeição de formatos ambíguos; PAC normalizado; BAIXA do FRT mapeado conforme o README; testes de ids estáveis e dos casos negativos.
