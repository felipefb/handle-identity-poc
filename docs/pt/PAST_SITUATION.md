# Estudo de caso — XP Inc. | Plataforma de dados de seguros

Caso real do autor. Sem detalhes confidenciais; números aproximados. Tempo total: 35 + 50 + 40 + 30 + 25 = 180 s.

### 1. Problema — 35 s
- Construí uma plataforma de dados de seguros praticamente do zero na XP Inc.
- Várias seguradoras, com esquemas, identificadores e regras de negócio diferentes.
- Transações de pagamento recorrente podiam gerar identificadores diferentes, o que dificultava acompanhar a mesma apólice ao longo do tempo.
- Informações de clientes, apólices, receita, pagamentos e cancelamentos fragmentadas.
- Falta de uma fonte de dados padronizada e confiável.

### 2. O que construímos — 50 s
- Analisei os sistemas de origem, as estruturas de dados e as regras de negócio de cada seguradora.
- Desenhei um modelo semântico único para clientes, apólices, produtos, pagamentos e cancelamentos.
- Implementei resolução de identidade de clientes e de apólices.
- Padronizei a ingestão, a transformação e a conciliação financeira.
- Estabeleci padrões de integração para novas seguradoras e adaptei as integrações existentes.
- Centralizei as informações numa plataforma de dados interna e confiável.

### 3. Como medimos o sucesso — 40 s

**Fase 1: padronização e confiabilidade dos dados**
- Diferenças na conciliação financeira caíram de aproximadamente 8% para 1%.
- Resultados financeiros validados contra os relatórios originais das seguradoras.
- Melhor correspondência de clientes e apólices, detecção de duplicidades e completude dos dados.
- Definições de negócio financeiras e operacionais consistentes.

**Fase 2: modernização da infraestrutura**
- Validações automáticas de qualidade de dados e monitoramento mais fortes.
- Melhor rastreabilidade, reprocessamento e tratamento de erros.
- Redução contínua das inconsistências residuais com a modernização da infraestrutura.
- Habilitou análises de receita, cancelamentos, inadimplência e desempenho comercial.
- Suportou automação operacional baseada em informação padronizada.

### 4. O que falhou — 30 s
- Um dos desafios foram identificadores inconsistentes entre transações de pagamento recorrente.
- Identificadores de transação podiam ser interpretados, por engano, como apólices únicas, gerando inconsistências na contagem de apólices.
- Os totais financeiros podiam conciliar corretamente enquanto os indicadores operacionais continuavam errados.
- Resolvemos separando a identidade da transação da identidade da apólice e melhorando as regras de validação do ciclo de vida.
- Aprendi que qualidade técnica dos dados, sozinha, não garante precisão de negócio.

### 5. O que faria diferente — 25 s
- Usar IA para apoiar o perfilamento das fontes, o mapeamento de esquemas e a documentação das regras de negócio.
- Estabelecer contratos de dados e controles de qualidade automatizados mais cedo.
- Implementar detecção proativa de anomalias e monitoramento contínuo.
- Manter regras de negócio explícitas e versionadas.
- Desenhar a plataforma desde o início para suportar agentes inteligentes e automação em escala.

### Mensagem-chave
"Construir uma plataforma de dados confiável não é só integrar sistemas. É estabelecer identidades de clientes consistentes, informação financeira confiável e regras de negócio padronizadas, que viabilizam análises e automação inteligente."

### Conexão com a Handle
"Minha experiência é muito próxima dos desafios da Handle: consolidar dados de seguros de diferentes seguradoras, manter identidades de clientes e apólices confiáveis, garantir precisão financeira e criar uma base sólida para automação operacional com IA."

### Ponte com a POC (opcional, ~10 s)
| Na XP | Na POC da Handle |
|---|---|
| Ids de transação confundidos com apólices; totais conciliavam enquanto as contagens estavam erradas | O Cobro mostrava 58 clientes antes e depois; a contagem "batia" enquanto 7 clientes misturavam duas corretoras |
| Separei a identidade da transação da identidade da apólice | Separei a identidade do registro (membro da fonte) da identidade do cliente (id estável + redirecionamento); notas perdidas 3 → 0 |
| Regras de negócio explícitas e versionadas | `customer.key` v1/v2 em `rules/registry.json`, com selo em toda saída, lida pelo Cobro e pelo lake |
| Contratos de dados e controles de qualidade mais cedo | Replay em 2 e 9/11 + regressão desde o primeiro dia; o PR-17 mostra o custo de não ter |
| Plataforma pensada para agentes | "A segunda camada não funciona sem a primeira": 9 lembretes iriam ao destinatário errado |
