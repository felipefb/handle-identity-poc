# Uma página: identidade do cliente com uma regra só

Para: engenheiro(a) pleno e pessoa de produto. Números de `evidence/replay_v2.md` (capturas de 2/11 e 9/11).

**Onde isso encaixa na Handle.** A plataforma tem duas camadas: a "Camada 01 System of Record" (Apólices, Endossos, Parcelas, Clientes, Pagamentos) e a "Camada 02 Agentes Verticais" (cotação, validação de pagamentos, cobrança multicanal). O próprio site diz: "A segunda camada não funciona sem a primeira"[^1]. A POC trabalha na camada 1, no objeto **Clientes**, do qual todos os agentes dependem.

**O que construí.** A regra "quais registros são o mesmo cliente" (`customer.key`) mora num lugar só: parâmetros em `lab/rules/registry.json` e código em `lab/rules/identity.py`. O Cobro e as queries do `lake/` (SQL semanal) importam o mesmo módulo. Cada resultado leva um **selo** (versão + hash da regra, ex.: `customer.key@v2#28d8795b`). Um **replay** (reprocessar as duas capturas com a regra antiga e a nova) gera contagens antes/depois. Uma **checagem de regressão** (compara com um resultado aprovado, o "golden") falha se algo mudar sem revisão.

| Resultado (9/11) | Antes | Depois | Promessa do site[^1] |
|---|---|---|---|
| Clientes Cobro / lake | 58 / 65 | 58 / 58 | uma base de verdade |
| Clientes que misturam corretoras | 7 | 0 | "Isolamento total por cliente" |
| Notas órfãs após o refresh | 2 | 0 (1 com alerta) | "Registro completo de cada ação" |
| Falsa junção / falsa separação (eval ampliado) | 21 / 12 | 0 / 1 | |
| Lembretes bloqueados por "não contatar" | 3 | 7 | "pontos de controle humanos" |

O total igual (58) esconde composição diferente: 58 → 65 (separar corretoras) → 69 (documento válido) → 74 (nome exige data) → 60 (documento confere com nome/data) → 58 (nome + endereço).

**Fundação x produto.** *Fundação* (camada 1): capturas imutáveis, regra de identidade, id estável, selo, replay e checagens. Responde "quem é quem" e "desde quando". *Produto* (Cobro, agentes): telas, rascunhos, aprovação humana. Lê da fundação e não recalcula regra. Notas e "não contatar" são dados da corretora: um refresh nunca os apaga; se perdem o destino, viram alerta. Valor `TBD` aparece como "desconhecido", o mesmo espírito do "não verificável" do agente de pagamentos[^2].

**O que eu não construiria agora.** Banco de grafos, ontologia formal completa, API externa (a equipe proíbe leitura externa antes de medir falsa junção, `context/situation.md:17`), junção aproximada por nome ("fuzzy"), envio automático.

**Seis meses (cerca de 52 pessoas-semana; o backlog pede 91, `context/backlog.md`).**
1. Meses 1-2: id estável em Postgres com diário de junções e desfazer; versionamento de regra e re-derivação.
2. **"Pago" só quando a seguradora confirma.** Hoje o Cobro aceita "paid" da equipe, contra `context/definitions.md:8` e contra a promessa "Nunca a dá como paga só porque o cliente disse"[^2]. Ticket Alder 10/11.
3. **Proteção de domicílio antes de ligar o canal de voz.** 5 domicílios com mesmo nome no mesmo endereço; ligações não têm aprovação prévia[^3].
4. Telefone e e-mail só como evidência de apoio, nunca para juntar sozinhos.
5. Meses 3-6: novas seguradoras (o site cita GNP e Quálitas[^3]) passando pelo mesmo replay + regressão. O PR-17 mostra o risco: 39 ids trocam (`evidence/pr17_check.txt`).
6. Fora: grafo, ontologia formal, API externa, até a falsa junção estar medida e baixa.

**Primeira evidência na semana 2.** Na corretora piloto: Cobro = lake, 0 clientes entre corretoras, falsa junção medida com pares "diferentes", relatório do refresh semanal (ids alterados, notas com alerta). Tudo saindo de `make all`.

**Código, dados, configuração, memória.** *Código* (`identity.py`): como interpretar a regra; muda pouco, com teste. *Configuração* (`registry.json`): os parâmetros; muda por PR revisado e o selo muda junto. *Dados*: capturas (nunca reescritas), notas e "não contatar" (da corretora), ledger de ids, eval e golden. *Memória*: só o derivado e recalculável. Nada que a corretora escreveu vive só em memória.

Detalhes: `docs/pt/DECISIONS.md`, `docs/pt/COBERTURA.md`, `docs/pt/DECISOES_HUMANAS.md`.

[^1]: usehandle.ai/pt/plataforma, lido em 2026-12-08.
[^2]: usehandle.ai/pt/agentes/validacao-de-pagamentos, lido em 2026-12-08.
[^3]: usehandle.ai/pt/agentes/cobranca-multicanal, lido em 2026-12-08.
