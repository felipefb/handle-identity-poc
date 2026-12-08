# Caso de estudio — XP Inc. | Plataforma de datos de seguros

Caso real del autor. Sin detalles confidenciales; números aproximados. Tiempo total: 35 + 50 + 40 + 30 + 25 = 180 s.

### 1. Problema — 35 s
- Construí una plataforma de datos de seguros prácticamente desde cero en XP Inc.
- Varias aseguradoras, con esquemas, identificadores y reglas de negocio distintos.
- Las transacciones de pago recurrente podían generar identificadores distintos, lo que dificultaba seguir la misma póliza a lo largo del tiempo.
- Información de clientes, pólizas, ingresos, pagos y cancelaciones fragmentada.
- Falta de una fuente de datos estandarizada y confiable.

### 2. Qué construimos — 50 s
- Analicé los sistemas de origen, las estructuras de datos y las reglas de negocio de cada aseguradora.
- Diseñé un modelo semántico único para clientes, pólizas, productos, pagos y cancelaciones.
- Implementé la resolución de identidad de clientes y de pólizas.
- Estandaricé la ingesta, la transformación y la conciliación financiera.
- Establecí estándares de integración para nuevas aseguradoras y adapté las integraciones existentes.
- Centralicé la información en una plataforma de datos interna y confiable.

### 3. Cómo medimos el éxito — 40 s

**Fase 1: estandarización y confiabilidad de los datos**
- Las diferencias en la conciliación financiera bajaron de aproximadamente 8% a 1%.
- Resultados financieros validados contra los reportes originales de las aseguradoras.
- Mejor correspondencia de clientes y pólizas, detección de duplicados y completitud de los datos.
- Definiciones de negocio financieras y operativas consistentes.

**Fase 2: modernización de la infraestructura**
- Validaciones automáticas de calidad de datos y monitoreo más sólidos.
- Mejor trazabilidad, reprocesamiento y manejo de errores.
- Reducción continua de las inconsistencias residuales con la modernización de la infraestructura.
- Habilitó análisis de ingresos, cancelaciones, morosidad y desempeño comercial.
- Soportó automatización operativa basada en información estandarizada.

### 4. Qué falló — 30 s
- Uno de los desafíos fueron identificadores inconsistentes entre transacciones de pago recurrente.
- Los identificadores de transacción podían interpretarse, por error, como pólizas únicas, lo que generaba inconsistencias en el conteo de pólizas.
- Los totales financieros podían conciliar correctamente mientras los indicadores operativos seguían errados.
- Lo resolvimos separando la identidad de la transacción de la identidad de la póliza y mejorando las reglas de validación del ciclo de vida.
- Aprendí que la calidad técnica de los datos, por sí sola, no garantiza la precisión de negocio.

### 5. Qué haría distinto — 25 s
- Usar IA para apoyar el perfilado de las fuentes, el mapeo de esquemas y la documentación de las reglas de negocio.
- Establecer contratos de datos y controles de calidad automatizados más temprano.
- Implementar detección proactiva de anomalías y monitoreo continuo.
- Mantener reglas de negocio explícitas y versionadas.
- Diseñar la plataforma desde el inicio para soportar agentes inteligentes y automatización a escala.

### Mensaje clave
"Construir una plataforma de datos confiable no es solo integrar sistemas. Es establecer identidades de clientes consistentes, información financiera confiable y reglas de negocio estandarizadas, que hacen posibles los análisis y la automatización inteligente."

### Conexión con Handle
"Mi experiencia está muy cerca de los desafíos de Handle: consolidar datos de seguros de distintas aseguradoras, mantener identidades de clientes y pólizas confiables, garantizar precisión financiera y crear una base sólida para la automatización operativa con IA."

### Puente con la POC (opcional, ~10 s)
| En XP | En la POC de Handle |
|---|---|
| Ids de transacción confundidos con pólizas; los totales conciliaban mientras los conteos estaban mal | Cobro mostraba 58 clientes antes y después; el conteo "cuadraba" mientras 7 clientes mezclaban dos corredurías |
| Separé la identidad de la transacción de la identidad de la póliza | Separé la identidad del registro (miembro de la fuente) de la identidad del cliente (id estable + redirección); notas perdidas 3 → 0 |
| Reglas de negocio explícitas y versionadas | `customer.key` v1/v2 en `rules/registry.json`, con sello en toda salida, leída por Cobro y por el lake |
| Contratos de datos y controles de calidad más temprano | Replay del 2 y 9/11 + regresión desde el primer día; el PR-17 muestra el costo de no tenerlos |
| Plataforma pensada para agentes | "La segunda capa no funciona sin la primera": 9 recordatorios irían al destinatario equivocado |
