# Identidad del cliente en un solo lugar — POC del take-home Staff Engineer de Handle

Este repositorio es una prueba de concepto para el take-home de Staff Engineer de Handle. Mueve una regla, "qué registros son el mismo cliente" (`customer.key`), a un único lugar mantenido que leen Cobro y las consultas semanales de `lake/`. Reprocesa las capturas del 2/11 y 9/11 con conteos antes/después y una verificación de regresión, y corre sin red en un contenedor.

Idiomas: [English](README.md) · [Português](README.pt.md) · **Español**

## Inicio rápido

Python 3.11+, solo biblioteca estándar.

| Plataforma | Comando |
|---|---|
| Windows (PowerShell) | `.\run.ps1 all` |
| Linux / macOS | `./run.sh all` o `make all` |
| Docker (sin red) | `docker build -t handle-identity .` y luego `docker run --rm --network none handle-identity` |

Esperado: `OK identity check`, 41 pruebas OK, exit 0. Detalles en el RUNBOOK.

## Documentos

| Documento | English | Português | Español |
|---|---|---|---|
| Una página | [ONE_PAGER](docs/ONE_PAGER.en.md) | [ONE_PAGER](docs/ONE_PAGER.pt.md) | [ONE_PAGER](docs/ONE_PAGER.es.md) |
| Veredicto del PR-17 | [PR17_VERDICT](docs/PR17_VERDICT.en.md) | [PR17_VERDICT](docs/PR17_VERDICT.pt.md) | [PR17_VERDICT](docs/PR17_VERDICT.es.md) |
| Runbook | [RUNBOOK](docs/RUNBOOK.en.md) | [RUNBOOK](docs/RUNBOOK.pt.md) | [RUNBOOK](docs/RUNBOOK.es.md) |
| Decisiones | [DECISIONS](docs/DECISIONS.en.md) | [DECISIONS](docs/DECISIONS.pt.md) | [DECISIONS](docs/DECISIONS.es.md) |
| Cobertura del enunciado | [COBERTURA](docs/COBERTURA.en.md) | [COBERTURA](docs/COBERTURA.pt.md) | [COBERTURA](docs/COBERTURA.es.md) |
| Decisiones humanas | [DECISOES_HUMANAS](docs/DECISOES_HUMANAS.en.md) | [DECISOES_HUMANAS](docs/DECISOES_HUMANAS.pt.md) | [DECISOES_HUMANAS](docs/DECISOES_HUMANAS.es.md) |
| Presentación (20 min) | [PRESENTATION](docs/PRESENTATION.en.md) | [PRESENTATION](docs/PRESENTATION.pt.md) | [PRESENTATION](docs/PRESENTATION.es.md) |
| Guion de demostración | [DEMO](docs/DEMO.en.md) | [DEMO](docs/DEMO.pt.md) | [DEMO](docs/DEMO.es.md) |
| Situación pasada | [PAST_SITUATION](docs/PAST_SITUATION.en.md) | [PAST_SITUATION](docs/PAST_SITUATION.pt.md) | [PAST_SITUATION](docs/PAST_SITUATION.es.md) |
| Referencias | [REFERENCES](docs/REFERENCES.en.md) | [REFERENCES](docs/REFERENCES.pt.md) | [REFERENCES](docs/REFERENCES.es.md) |

## Estructura del repositorio

```
lab/            el lab entregado, modificado: lugar de la regla en lab/rules/ (registry.json + identity.py), leído por Cobro y el lake
lab_pristine/   el lab entregado, sin cambios: la base "antes" del replay y de la verificación del PR-17
poc/            replay, verificaciones (golden), pruebas, trace, verificación del PR-17
evidence/       salidas grabadas: replay antes/después, cola de revisión, calidad, hogares, log del PR-17, ejecución docker
docs/           documentos de arriba; docs/staff-engineer-takehome/ es el enunciado original
Dockerfile, Makefile, run.sh, run.ps1
```

`lab_pristine/` es el lab entregado exactamente como se recibió y sirve de base "antes". `lab/` es la copia modificada. La diferencia entre ambos es el cambio:

```sh
git diff --no-index lab_pristine lab
```
