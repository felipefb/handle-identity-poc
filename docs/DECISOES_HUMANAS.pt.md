# Onde o julgamento humano mudou a solução

**Como o trabalho foi organizado.** Uma pessoa liderou: definiu a estratégia, fez as perguntas e aprovou cada decisão. Agentes de código especializados fizeram análise do lab, implementação, verificação a partir de uma cópia limpa e redação, sempre sob regras escritas (um arquivo de instruções do repositório e um papel escrito por agente). Os agentes propõem; a pessoa decide. Este documento registra os pontos em que a decisão humana mudou o resultado, com o número que mostra a diferença.

Convenção: números de `evidence/` salvo indicação. Cada replay regrava `evidence/`; a versão intermediária da regra (antes dos adendos 13.3 e 13.5) está guardada em `evidence/history/v2_split_all_13_1/`.

---

## 1. Governança do processo
- **Contexto:** prazo curto, material em inglês, entrega em três idiomas.
- **Proposta dos agentes:** escrever direto os documentos finais em inglês e espanhol.
- **Intervenção humana (estratégia):** documentos primeiro em português, para entender tudo antes de traduzir. Regras fixas: sem atribuição de ferramenta nos entregáveis; todo processamento no disco E:; portas locais 8780 (portal) e 8781 (Cobro), parametrizáveis.
- **Por quê:** quem apresenta precisa defender cada número sem ler. Traduzir só o aprovado evita três versões divergentes.
- **Valor medido:** uma fonte de verdade (`*.pt.md`); en/es só depois da aprovação. Nenhum caminho `C:\` nos entregáveis.

## 2. "As regras estão dentro ou fora do Cobro e como conversam com as fontes?"
- **Contexto:** os agentes já tinham uma proposta de unificar a regra.
- **Proposta dos agentes:** ir direto para a implementação.
- **Intervenção humana (pergunta):** antes de unificar, mapear cada regra contra cada fonte.
- **Por quê:** não dá para mover uma regra para "um lugar só" sem saber quantos lugares existem.
- **Valor medido:** mapa de regras × fontes (resumo em `docs/DECISIONS.pt.md` D2). Achados: `rules/registry.json` não era lido por ninguém (já dizia `scope=broker`); "atrasado" tinha 5 versões diferentes.

## 3. Rodar o Cobro e o portal e olhar a tela
- **Contexto:** a análise era só sobre código e arquivos.
- **Proposta dos agentes:** seguir com análise estática.
- **Intervenção humana (ação):** subiu o Cobro e o portal, abriu a página do João Pedro da Costa Lima e trouxe a tela e o JSON. Fez login no portal da seguradora.
- **Por quê:** um bug visto na tela convence mais que um bug inferido do código, e mostra o que a corretora de fato vê.
- **Valor medido:** 709.89 da Birch na página da Alder; o recibo RC-371499-03 (`evidence/overdue_versions.txt`, `python -I -X utf8 poc/checks/overdue_versions.py`) aparece atrasado na lista e não atrasado no detalhe; total da Birch 59,113.15 = 15,040.88 USD + 44,072.27 BRL somados sem câmbio (`docs/DEMO.pt.md` §1). O login provou que o portal separa as corretoras: o vazamento é do Cobro, não da fonte. Depois: grupos entre corretoras 7 → 0.

## 4. Escolha da regra
- **Contexto:** era preciso escolher uma regra para a POC.
- **Proposta dos agentes:** recomendaram identidade, mas ofereceram "atrasado" como opção mais segura.
- **Intervenção humana (estratégia):** escolheu a chave do cliente.
- **Por quê:** é a regra da qual devido, atrasado, notas e lembretes dependem. É também o desafio que corresponde ao nível Staff.
- **Valor medido:** a mesma escolha resolveu o ticket da nota sumida (notas órfãs 2 → 0) e o vazamento (7 → 0). "Atrasado" sozinho não mexeria em nenhum dos dois.

## 5. Acentos e encoding
- **Contexto:** dados de EUA, México e Brasil.
- **Proposta dos agentes:** normalização padrão.
- **Intervenção humana (estratégia):** comparar nomes sem acento.
- **Por quê:** a mesma pessoa aparece com e sem acento em fontes diferentes.
- **Valor medido:** combinado com a descoberta de encoding: sem UTF-8 explícito, o código original contava 58/59 clientes no Windows e 57/58 no container (`docs/DEMO.pt.md`, "Se algo falhar"). Hoje 0 nomes com "Ã" (teste T15), contagem igual nos dois ambientes.

## 6. Padrões de um projeto anterior
- **Contexto:** a regra precisava de saídas que um operador entendesse.
- **Proposta dos agentes:** uma chave que só responde "mesmo / diferente".
- **Intervenção humana (prática anterior):** trouxe padrões de um resolvedor determinístico que já tinha usado: resultado "resolvido / ambíguo / não resolvido" com motivo; chave versionada e com escopo; id estável; apelidos com proveniência.
- **Por quê:** sem motivo e versão, ninguém consegue auditar uma junção.
- **Valor medido:** cada registro tem motivo (`records-v2-*.json`, ex.: `tax_id_fit` 94); selo em toda saída; membros que trocam de id no refresh 6 → 1.

## 7. Escopo
- **Contexto:** o mapa trouxe 10 frentes (D1-D10).
- **Intervenção humana (estratégia):** "fazer D1-D9 e revisitar D10 se couber".
- **Por quê:** fechar o núcleo antes de abrir frente nova.
- **Valor medido:** coube o D10 item 1, "não contatar" pelo id estável: bloqueios 9/11 3 → 7, incluindo a Renata do ticket Birch 10/11.

## 8. Mesmo documento com pessoas diferentes
- **Contexto:** um documento fiscal aparecia em registros de pessoas diferentes.
- **Proposta dos agentes:** juntar pelo documento, como antes.
- **Intervenção humana (duas decisões):** primeiro, por segurança, marcar como ambíguo e mandar para revisão. Depois, ao ver o efeito, escolheu separar só o registro que conflita (opção A), e não o grupo inteiro.
- **Por quê:** separar todos também quebrava pares certos (o Hugo, mesma pessoa em duas fontes, era separado).
- **Valor medido:** a versão "separa todos" dava 9 falsas separações no eval original e 85/86 clientes (`evidence/history/v2_split_all_13_1/evidence/replay_v2.md`). Na versão final: 6.

## 9. "Estamos resolvendo ou só identificando ambiguidades?" (maior valor)
- **Contexto:** a v2 parecia pronta: 0 clientes entre corretoras, testes verdes.
- **Proposta dos agentes:** considerar a regra concluída.
- **Intervenção humana (desafio):** pediu antes × agora em números e perguntou se a regra estava resolvendo ou só empurrando trabalho para pessoas.
- **Por quê:** uma fila de revisão grande é custo operacional, não solução.
- **Valor medido:** a resposta expôs que a v2 mandava 38 registros (26% de 146) para revisão e resolvia 102 de 146 (70%) sozinha (`evidence/history/v2_split_all_13_1/evidence/replay_v2.json`), com 9 falsas separações no eval original. Isso levou à conferência documento × nome/data (o formato do documento traz iniciais e nascimento). Resultado: fila 38 → 0; clientes 86 → 60 → 58; falsa junção no eval ampliado 0.

## 10. Ver os casos antes de decidir
- **Contexto:** registros sem documento com nome e data iguais a um registro documentado.
- **Proposta dos agentes:** opções abstratas de regra.
- **Intervenção humana (ação):** pediu a tabela caso a caso e decidiu: nome + data batendo com registro documentado = resolvido, documento incluído como campo derivado.
- **Por quê:** a decisão fica auditável e o dado bruto não é alterado.
- **Valor medido:** `auto:name_birth_matches_documented_record` = 20 (2/11) e 21 (9/11) registros; `inferred_tax_id` 25 e 26, com `from_member` e versão da regra. Campo da fonte nunca sobrescrito.

## 11. Endereço como evidência
- **Contexto:** pergunta: correio ou endereço ajudam a identificar?
- **Proposta dos agentes:** usar endereço igual como critério de junção.
- **Intervenção humana (pergunta + decisão):** pediu medição antes. A medição mostrou que endereço identifica o domicílio, não a pessoa (pai e filho, mãe e filha no mesmo endereço). Decidiu: nome + endereço juntam só sem data conflitante; o resto vira vínculo de domicílio.
- **Por quê:** endereço sozinho recriaria junções erradas.
- **Valor medido:** Clara e Elena juntadas (60 → 58); domicílios 10 (2/11) e 9 (9/11), 5 com mesmo nome; falsa junção continua 0.

## 12. Revisão contra o site da Handle
- **Intervenção humana (ação):** pediu revisão da solução contra as páginas públicas da plataforma.
- **Valor medido:** a POC foi posicionada no objeto Clientes da camada 1, e três lacunas entraram em ordem na direção de seis meses: "pago" só com confirmação da seguradora, domicílio antes do canal de voz, telefone/e-mail só como apoio (`docs/DECISIONS.pt.md` L1-L3).

## 13. Registro explícito do julgamento
- **Intervenção humana (estratégia):** pediu este documento e o padrão origem / o que resolve / impacto / cobertura / evolução em todas as decisões.
- **Valor:** cada decisão tem dono e número rastreável (`docs/DECISIONS.pt.md`, `docs/COBERTURA.pt.md`).

---

## Resumo

| # | Proposta automática | Decisão humana | Efeito |
|---|---|---|---|
| 2 | unificar direto | mapear regras × fontes antes | registry morto e 5 versões de "atrasado" encontrados | (`evidence/overdue_versions.txt`)
| 3 | análise estática | rodar Cobro e portal | vazamento confirmado no Cobro; 7 → 0 |
| 4 | "atrasado" como opção segura | chave do cliente | notas órfãs 2 → 0 e 7 → 0 com uma regra |
| 5 | normalização padrão | sem acento + UTF-8 | 58/59 vs 57/58 eliminado |
| 8 | separar o grupo inteiro | separar só quem conflita | falsas separações 9 → 6 |
| 9 | regra concluída | medir antes × agora | fila 38 → 0; 86 → 58 clientes; falsa junção 0 |
| 10 | opções abstratas | caso a caso | 20/21 registros resolvidos com proveniência |
| 11 | endereço junta | endereço confirma | 60 → 58 sem junção errada; 5 domicílios em risco visíveis |
| 12 | — | comparar com o produto | 3 lacunas priorizadas |
