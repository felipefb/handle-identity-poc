# Identidade do cliente numa casa só — POC do take-home Staff Engineer da Handle

Este repositório é uma prova de conceito para o take-home de Staff Engineer da Handle. Ele move uma regra, "quais registros são o mesmo cliente" (`customer.key`), para um único lugar mantido, lido pelo Cobro e pelas queries semanais do `lake/`. Reprocessa as capturas de 2/11 e 9/11 com contagens antes/depois e uma checagem de regressão, e roda sem rede num container.

Idiomas: [English](README.md) · **Português** · [Español](README.es.md)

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
| Uma página | [ONE_PAGER](docs/ONE_PAGER.en.md) | [ONE_PAGER](docs/ONE_PAGER.pt.md) | [ONE_PAGER](docs/ONE_PAGER.es.md) |
| Veredito do PR-17 | [PR17_VERDICT](docs/PR17_VERDICT.en.md) | [PR17_VERDICT](docs/PR17_VERDICT.pt.md) | [PR17_VERDICT](docs/PR17_VERDICT.es.md) |
| Runbook | [RUNBOOK](docs/RUNBOOK.en.md) | [RUNBOOK](docs/RUNBOOK.pt.md) | [RUNBOOK](docs/RUNBOOK.es.md) |
| Decisões | [DECISIONS](docs/DECISIONS.en.md) | [DECISIONS](docs/DECISIONS.pt.md) | [DECISIONS](docs/DECISIONS.es.md) |
| Cobertura do enunciado | [COBERTURA](docs/COBERTURA.en.md) | [COBERTURA](docs/COBERTURA.pt.md) | [COBERTURA](docs/COBERTURA.es.md) |
| Decisões humanas | [DECISOES_HUMANAS](docs/DECISOES_HUMANAS.en.md) | [DECISOES_HUMANAS](docs/DECISOES_HUMANAS.pt.md) | [DECISOES_HUMANAS](docs/DECISOES_HUMANAS.es.md) |
| Apresentação (20 min) | [PRESENTATION](docs/PRESENTATION.en.md) | [PRESENTATION](docs/PRESENTATION.pt.md) | [PRESENTATION](docs/PRESENTATION.es.md) |
| Roteiro de demonstração | [DEMO](docs/DEMO.en.md) | [DEMO](docs/DEMO.pt.md) | [DEMO](docs/DEMO.es.md) |
| Situação passada | [PAST_SITUATION](docs/PAST_SITUATION.en.md) | [PAST_SITUATION](docs/PAST_SITUATION.pt.md) | [PAST_SITUATION](docs/PAST_SITUATION.es.md) |
| Referências | [REFERENCES](docs/REFERENCES.en.md) | [REFERENCES](docs/REFERENCES.pt.md) | [REFERENCES](docs/REFERENCES.es.md) |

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
