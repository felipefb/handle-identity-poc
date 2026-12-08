# Dónde el juicio humano cambió la solución

**Cómo se organizó el trabajo.** Una persona lideró: definió la estrategia, hizo las preguntas y aprobó cada decisión. Agentes de código especializados hicieron el análisis del lab, la implementación, la verificación desde una copia limpia y la redacción, siempre bajo reglas escritas (un archivo de instrucciones del repositorio y un rol escrito por agente). Los agentes proponen; la persona decide. Este documento registra los puntos en los que la decisión humana cambió el resultado, con el número que muestra la diferencia.

Convención: números de `evidence/` salvo indicación. Cada replay reescribe `evidence/`; la versión intermedia de la regla (antes de los adendos 13.3 y 13.5) está guardada en `evidence/history/v2_split_all_13_1/`.

---

## 1. Gobernanza del proceso
- **Contexto:** plazo corto, material en inglés, entrega en tres idiomas.
- **Propuesta de los agentes:** escribir directamente los documentos finales en inglés y español.
- **Intervención humana (estrategia):** documentos primero en portugués, para entender todo antes de traducir. Reglas fijas: sin atribución de herramientas en los entregables; todo el procesamiento en el disco E:; puertos locales 8780 (portal) y 8781 (Cobro), parametrizables.
- **Por qué:** quien presenta debe defender cada número sin leer. Traducir solo lo aprobado evita tres versiones divergentes.
- **Valor medido:** una fuente de verdad (`*.pt.md`); en/es solo después de la aprobación. Ninguna ruta `C:\` en los entregables.

## 2. "¿Las reglas están dentro o fuera de Cobro y cómo se comunican con las fuentes?"
- **Contexto:** los agentes ya tenían una propuesta para unificar la regla.
- **Propuesta de los agentes:** ir directo a la implementación.
- **Intervención humana (pregunta):** antes de unificar, mapear cada regla contra cada fuente.
- **Por qué:** no se puede mover una regla a "un solo lugar" sin saber cuántos lugares existen.
- **Valor medido:** mapa de reglas × fuentes (resumen en `docs/es/DECISIONS.md` D2). Hallazgos: nadie leía `rules/registry.json` (ya decía `scope=broker`); "vencido" tenía 5 versiones distintas.

## 3. Correr Cobro y el portal y mirar la pantalla
- **Contexto:** el análisis era solo sobre código y archivos.
- **Propuesta de los agentes:** seguir con análisis estático.
- **Intervención humana (acción):** levantó Cobro y el portal, abrió la página de João Pedro da Costa Lima y trajo la pantalla y el JSON. Inició sesión en el portal de la aseguradora.
- **Por qué:** un bug visto en pantalla convence más que uno inferido del código, y muestra lo que la correduría realmente ve.
- **Valor medido:** 709.89 de Birch en la página de Alder; el recibo RC-371499-03 (`evidence/overdue_versions.txt`, `python -I -X utf8 poc/checks/overdue_versions.py`) aparece vencido en la lista y no vencido en el detalle; total de Birch 59,113.15 = 15,040.88 USD + 44,072.27 BRL sumados sin tipo de cambio (`docs/es/DEMO.md` §1). El inicio de sesión probó que el portal separa las corredurías: la fuga está en Cobro, no en la fuente. Después: grupos entre corredurías 7 → 0.

## 4. Elección de la regla
- **Contexto:** había que elegir una regla para la POC.
- **Propuesta de los agentes:** recomendaron identidad, pero ofrecieron "vencido" como opción más segura.
- **Intervención humana (estrategia):** eligió la llave del cliente.
- **Por qué:** es la regla de la que dependen adeudado, vencido, notas y recordatorios. También es el desafío que corresponde al nivel Staff.
- **Valor medido:** la misma elección resolvió el ticket de la nota desaparecida (notas huérfanas 2 → 0) y la fuga (7 → 0). "Vencido" solo no habría tocado ninguno de los dos.

## 5. Acentos y codificación
- **Contexto:** datos de EE. UU., México y Brasil.
- **Propuesta de los agentes:** normalización estándar.
- **Intervención humana (estrategia):** comparar nombres sin acentos.
- **Por qué:** la misma persona aparece con y sin acentos en fuentes distintas.
- **Valor medido:** combinado con el hallazgo de codificación: sin UTF-8 explícito, el código original contaba 58/59 clientes en Windows y 57/58 en el contenedor (`docs/es/DEMO.md`, "Si algo falla"). Hoy 0 nombres con "Ã" (prueba T15), mismo conteo en ambos entornos.

## 6. Patrones de un proyecto anterior
- **Contexto:** la regla necesitaba salidas que un operador entendiera.
- **Propuesta de los agentes:** una llave que solo responde "igual / distinto".
- **Intervención humana (práctica previa):** trajo patrones de un resolvedor determinístico que ya había usado: resultado "resuelto / ambiguo / no resuelto" con motivo; llave versionada y con alcance; id estable; alias con procedencia.
- **Por qué:** sin motivo y versión, nadie puede auditar una unión.
- **Valor medido:** cada registro tiene motivo (`records-v2-*.json`, p. ej. `tax_id_fit` 94); sello en toda salida; miembros que cambian de id en el refresh 6 → 1.

## 7. Alcance
- **Contexto:** el mapa trajo 10 frentes (D1-D10).
- **Intervención humana (estrategia):** "hacer D1-D9 y revisar D10 si alcanza".
- **Por qué:** cerrar el núcleo antes de abrir un frente nuevo.
- **Valor medido:** alcanzó el D10 ítem 1, "no contactar" por id estable: bloqueos 9/11 3 → 7, incluida Renata del ticket Birch 10/11.

## 8. Mismo documento con personas distintas
- **Contexto:** un documento fiscal aparecía en registros de personas distintas.
- **Propuesta de los agentes:** unir por documento, como antes.
- **Intervención humana (dos decisiones):** primero, por seguridad, marcar como ambiguo y mandar a revisión. Después, al ver el efecto, eligió separar solo el registro en conflicto (opción A), no el grupo entero.
- **Por qué:** separar a todos también rompía pares correctos (Hugo, la misma persona en dos fuentes, quedaba separado).
- **Valor medido:** la versión "separa a todos" daba 9 falsas separaciones en el eval original y 85/86 clientes (`evidence/history/v2_split_all_13_1/evidence/replay_v2.md`). En la versión final: 6.

## 9. "¿Estamos resolviendo o solo identificando ambigüedades?" (mayor valor)
- **Contexto:** la v2 parecía lista: 0 clientes entre corredurías, pruebas en verde.
- **Propuesta de los agentes:** dar la regla por terminada.
- **Intervención humana (desafío):** pidió antes × ahora en números y preguntó si la regla estaba resolviendo o solo empujando trabajo a las personas.
- **Por qué:** una cola de revisión grande es costo operativo, no solución.
- **Valor medido:** la respuesta mostró que la v2 mandaba 38 registros (26% de 146) a revisión y resolvía sola 102 de 146 (70%) (`evidence/history/v2_split_all_13_1/evidence/replay_v2.json`), con 9 falsas separaciones en el eval original. Eso llevó al cruce documento × nombre/fecha (el formato del documento trae iniciales y nacimiento). Resultado: cola 38 → 0; clientes 86 → 60 → 58; falsa unión en el eval ampliado 0.

## 10. Ver los casos antes de decidir
- **Contexto:** registros sin documento con nombre y fecha iguales a un registro documentado.
- **Propuesta de los agentes:** opciones abstractas de regla.
- **Intervención humana (acción):** pidió la tabla caso por caso y decidió: nombre + fecha coincidentes con un registro documentado = resuelto, documento incluido como campo derivado.
- **Por qué:** la decisión queda auditable y el dato crudo no se altera.
- **Valor medido:** `auto:name_birth_matches_documented_record` = 20 (2/11) y 21 (9/11) registros; `inferred_tax_id` 25 y 26, con `from_member` y versión de la regla. El campo de la fuente nunca se sobrescribe.

## 11. Dirección como evidencia
- **Contexto:** pregunta: ¿el correo postal o la dirección ayudan a identificar?
- **Propuesta de los agentes:** usar dirección igual como criterio de unión.
- **Intervención humana (pregunta + decisión):** pidió medir antes. La medición mostró que la dirección identifica al hogar, no a la persona (padre e hijo, madre e hija en la misma dirección). Decidió: nombre + dirección unen solo sin fecha en conflicto; el resto se vuelve vínculo de hogar.
- **Por qué:** la dirección sola recrearía uniones erróneas.
- **Valor medido:** Clara y Elena unidas (60 → 58); hogares 10 (2/11) y 9 (9/11), 5 con el mismo nombre; la falsa unión sigue en 0.

## 12. Revisión contra el sitio de Handle
- **Intervención humana (acción):** pidió revisar la solución contra las páginas públicas de la plataforma.
- **Valor medido:** la POC se ubicó en el objeto Clientes de la capa 1, y tres brechas entraron en orden en la dirección a seis meses: "pagado" solo con confirmación de la aseguradora, hogar antes del canal de voz, teléfono/correo solo como apoyo (`docs/es/DECISIONS.md` L1-L3).

## 13. Registro explícito del juicio
- **Intervención humana (estrategia):** pidió este documento y el patrón origen / qué resuelve / impacto / cobertura / evolución en todas las decisiones.
- **Valor:** cada decisión tiene dueño y número rastreable (`docs/es/DECISIONS.md`, `docs/es/COBERTURA.md`).

---

## Resumen

| # | Propuesta automática | Decisión humana | Efecto |
|---|---|---|---|
| 2 | unificar directo | mapear reglas × fuentes antes | registry muerto y 5 versiones de "vencido" encontrados | (`evidence/overdue_versions.txt`)
| 3 | análisis estático | correr Cobro y portal | fuga confirmada en Cobro; 7 → 0 |
| 4 | "vencido" como opción segura | llave del cliente | notas huérfanas 2 → 0 y 7 → 0 con una regla |
| 5 | normalización estándar | sin acentos + UTF-8 | 58/59 vs 57/58 eliminado |
| 8 | separar el grupo entero | separar solo al que está en conflicto | falsas separaciones 9 → 6 |
| 9 | regla terminada | medir antes × ahora | cola 38 → 0; 86 → 58 clientes; falsa unión 0 |
| 10 | opciones abstractas | caso por caso | 20/21 registros resueltos con procedencia |
| 11 | la dirección une | la dirección confirma | 60 → 58 sin unión errónea; 5 hogares en riesgo visibles |
| 12 | — | comparar con el producto | 3 brechas priorizadas |
