# Apresentação (20 minutos)

Total: 20:00. Tela: terminal + `evidence/replay_v2.md` + Cobro aberto. Roteiro executável passo a passo: `docs/DEMO.pt.md`.

| # | Tempo | Bloco | Conteúdo |
|---|---|---|---|
| 1 | 0:00-2:00 | O problema e onde encaixa | A Handle tem duas camadas: System of Record e Agentes Verticais; "A segunda camada não funciona sem a primeira"[^1]. Escolhi o objeto Clientes da camada 1, porque cobrança, pagamentos e lembrete dependem dele. Hoje cada lugar responde diferente: Cobro 58 clientes, lake 65 (9/11, `evidence/replay_v1.md`). |
| 2 | 2:00-4:00 | Rastrear um valor | João Pedro da Costa Lima: 709.89 da Birch na página da Alder em v1. Isso quebra o "Isolamento total por cliente"[^1]. `make trace`: saldo → recibo → apólice → registro (arquivo) → chave e selo. Em v2: um cliente por corretora; registro sem documento recebe `inferred_tax_id` com origem. |
| 3 | 4:00-6:00 | O refresh de 9/11 | Ticket "a nota sumiu". v1: 6 registros trocam de id, 2 notas órfãs, 1 rascunho órfão. v2: 1 troca, 0 órfãs, 1 nota com alerta visível. Uma nota na pessoa errada é pior que uma nota sumida. |
| 4 | 6:00-8:30 | Mesmo número, composição diferente | 9/11: 58 → 65 → 69 → 74 → 60 → 58 (waterfall). Clientes entre corretoras 7 → 0; falsa junção no eval ampliado 21 → 0. A contagem final não mede qualidade. |
| 5 | 8:30-10:30 | Impacto nas ações | Destinatário diferente em 9 lembretes por data. Bloqueios por "não contatar": 2/11 1 → 3, 9/11 3 → 7. Enviáveis 9/11: 27 → 22. Bloquear mais é o efeito certo (Renata, ticket Birch 10/11). São os "pontos de controle humanos"[^1]. |
| 6 | 10:30-13:00 | Edição ao vivo | Prever em voz alta, trocar `requires_birth_date` para `false`, `.\run.ps1 replay` e `check`. Esperado: 58 → 54 no Cobro e no lake, selo `#92be8a5c`, check falha com 28 diferenças. Voltar para `true`, check verde. |
| 7 | 13:00-15:00 | Uma coisa que não fiz | Proteção de domicílio (abaixo). Ligada ao canal de voz do agente de cobrança. |
| 8 | 15:00-17:00 | Seis meses e semana 2 | Ordem: (1) "pago" só com confirmação da seguradora; (2) domicílio antes do canal de voz; (3) telefone/e-mail só como apoio. PR-17 em uma frase: pedir mudanças; 39 ids trocam, com a regra 0 (`evidence/pr17_check.txt`). Com muitas seguradoras[^3], isso se repete a cada importação. |
| 9 | 17:00-20:00 | Situação passada (3 min) | `docs/PAST_SITUATION.pt.md`. |

Opcional, se perguntarem como trabalhei: `docs/DECISOES_HUMANAS.pt.md` (onde o julgamento humano mudou a solução; o principal é a fila 38 → 0).

## Bloco 7: o que escolhi não fazer

**Escolha: proteção de lembrete por domicílio.** (Alternativa considerada: junção "fuzzy" por nome.)

- **O que é:** 5 domicílios com dois clientes de mesmo nome no mesmo endereço, nas duas datas (`evidence/households_2026-11-0{2,9}.json`). Um lembrete pode chegar ao parente errado.
- **Por que importa mais na Handle:** no agente de cobrança, e-mail/WhatsApp/SMS podem ser rascunho para aprovação; a ligação não tem aprovação prévia[^3]. No canal de voz, ninguém pega o erro antes.
- **Por que não fiz:** o dado já existe (vínculo de domicílio). A proteção é uma regra de ação, outra área. Misturar mudaria duas regras no mesmo replay e esconderia o efeito de cada uma.
- **Por que essa e não fuzzy:** fuzzy aumenta junções sem eval de falsa junção, contra a regra da equipe (`context/situation.md:17`). Não fazer a proteção é uma troca real, com risco medido.
- **Próximo passo:** domicílio com mesmo nome bloqueia ligação automática e vai para revisão; medir quantos rascunhos isso afeta.

## Ensaio
- Rodar `.\run.ps1 all` antes; conferir check verde.
- Cronometrar o bloco 6 (meta: menos de 3 minutos de execução).
- Ter `evidence/replay_v2.md` aberto no waterfall.

[^1]: usehandle.ai/pt/plataforma, lido em 2026-12-08.
[^2]: usehandle.ai/pt/agentes/validacao-de-pagamentos, lido em 2026-12-08.
[^3]: usehandle.ai/pt/agentes/cobranca-multicanal, lido em 2026-12-08.
