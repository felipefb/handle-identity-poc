# Identidade do cliente numa casa só — POC do take-home Staff Engineer da Handle

Este repositório é uma prova de conceito para o take-home de Staff Engineer da Handle. Ele move uma regra, "quais registros são o mesmo cliente" (`customer.key`), para um único lugar mantido, lido pelo Cobro e pelas queries semanais do `lake/`. Reprocessa as capturas de 2/11 e 9/11 com contagens antes/depois e uma checagem de regressão, e roda sem rede num container.

Idiomas: [English](../en/README.md) · **Português** · [Español](../es/README.md)

## Início rápido

Python 3.11+, só biblioteca padrão.

| Plataforma | Comando |
|---|---|
| Windows (PowerShell) | `.\run.ps1 all` |
| Linux / macOS | `./run.sh all` ou `make all` |
| Docker (sem rede) | `docker build -t handle-identity .` e depois `docker run --rm --network none handle-identity` |

Esperado: `OK identity check`, 41 testes OK, exit 0. Detalhes no RUNBOOK.

## Documentos

| Documento | English | Português | Español |
|---|---|---|---|
| Uma página | [ONE_PAGER](../en/ONE_PAGER.md) | [ONE_PAGER](ONE_PAGER.md) | [ONE_PAGER](../es/ONE_PAGER.md) |
| Veredito do PR-17 | [PR17_VERDICT](../en/PR17_VERDICT.md) | [PR17_VERDICT](PR17_VERDICT.md) | [PR17_VERDICT](../es/PR17_VERDICT.md) |
| Runbook | [RUNBOOK](../en/RUNBOOK.md) | [RUNBOOK](RUNBOOK.md) | [RUNBOOK](../es/RUNBOOK.md) |
| Decisões | [DECISIONS](../en/DECISIONS.md) | [DECISIONS](DECISIONS.md) | [DECISIONS](../es/DECISIONS.md) |
| Cobertura do enunciado | [COBERTURA](../en/COBERTURA.md) | [COBERTURA](COBERTURA.md) | [COBERTURA](../es/COBERTURA.md) |
| Decisões humanas | [DECISOES_HUMANAS](../en/DECISOES_HUMANAS.md) | [DECISOES_HUMANAS](DECISOES_HUMANAS.md) | [DECISOES_HUMANAS](../es/DECISOES_HUMANAS.md) |
| Apresentação (20 min) | [PRESENTATION](../en/PRESENTATION.md) | [PRESENTATION](PRESENTATION.md) | [PRESENTATION](../es/PRESENTATION.md) |
| Roteiro de demonstração | [DEMO](../en/DEMO.md) | [DEMO](DEMO.md) | [DEMO](../es/DEMO.md) |
| Situação passada | [PAST_SITUATION](../en/PAST_SITUATION.md) | [PAST_SITUATION](PAST_SITUATION.md) | [PAST_SITUATION](../es/PAST_SITUATION.md) |
| Referências | [REFERENCES](../en/REFERENCES.md) | [REFERENCES](REFERENCES.md) | [REFERENCES](../es/REFERENCES.md) |

## Estrutura do repositório

```
lab/            o lab fornecido, modificado: casa da regra em lab/rules/ (registry.json + identity.py), lida pelo Cobro e pelo lake
lab_pristine/   o lab fornecido, sem alteração: a base "antes" do replay e da checagem do PR-17
poc/            replay, checagens (golden), testes, trace, checagem do PR-17
evidence/       saídas gravadas: replay antes/depois, fila de revisão, qualidade, domicílios, log do PR-17, execução docker
docs/           documentos acima; docs/staff-engineer-takehome/ é o enunciado original
Dockerfile, Makefile, run.sh, run.ps1
```

`lab_pristine/` é o lab fornecido exatamente como recebido e serve de base "antes". `lab/` é a cópia modificada. A diferença entre os dois é a mudança:

```sh
git diff --no-index lab_pristine lab
```
