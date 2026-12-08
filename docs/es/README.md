# Identidad del cliente en un solo lugar — POC del take-home Staff Engineer de Handle

Este repositorio es una prueba de concepto para el take-home de Staff Engineer de Handle. Mueve una regla, "qué registros son el mismo cliente" (`customer.key`), a un único lugar mantenido que leen Cobro y las consultas semanales de `lake/`. Reprocesa las capturas del 2/11 y 9/11 con conteos antes/después y una verificación de regresión, y corre sin red en un contenedor.

Idiomas: [English](../en/README.md) · [Português](../pt/README.md) · **Español**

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
| Una página | [ONE_PAGER](../en/ONE_PAGER.md) | [ONE_PAGER](../pt/ONE_PAGER.md) | [ONE_PAGER](ONE_PAGER.md) |
| Veredicto del PR-17 | [PR17_VERDICT](../en/PR17_VERDICT.md) | [PR17_VERDICT](../pt/PR17_VERDICT.md) | [PR17_VERDICT](PR17_VERDICT.md) |
| Runbook | [RUNBOOK](../en/RUNBOOK.md) | [RUNBOOK](../pt/RUNBOOK.md) | [RUNBOOK](RUNBOOK.md) |
| Decisiones | [DECISIONS](../en/DECISIONS.md) | [DECISIONS](../pt/DECISIONS.md) | [DECISIONS](DECISIONS.md) |
| Cobertura del enunciado | [COBERTURA](../en/COBERTURA.md) | [COBERTURA](../pt/COBERTURA.md) | [COBERTURA](COBERTURA.md) |
| Decisiones humanas | [DECISOES_HUMANAS](../en/DECISOES_HUMANAS.md) | [DECISOES_HUMANAS](../pt/DECISOES_HUMANAS.md) | [DECISOES_HUMANAS](DECISOES_HUMANAS.md) |
| Presentación (20 min) | [PRESENTATION](../en/PRESENTATION.md) | [PRESENTATION](../pt/PRESENTATION.md) | [PRESENTATION](PRESENTATION.md) |
| Guion de demostración | [DEMO](../en/DEMO.md) | [DEMO](../pt/DEMO.md) | [DEMO](DEMO.md) |
| Situación pasada | [PAST_SITUATION](../en/PAST_SITUATION.md) | [PAST_SITUATION](../pt/PAST_SITUATION.md) | [PAST_SITUATION](PAST_SITUATION.md) |
| Referencias | [REFERENCES](../en/REFERENCES.md) | [REFERENCES](../pt/REFERENCES.md) | [REFERENCES](REFERENCES.md) |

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
