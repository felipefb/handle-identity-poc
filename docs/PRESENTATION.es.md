# Presentación (20 minutos)

Total: 20:00. Pantalla: terminal + `evidence/replay_v2.md` + Cobro abierto. Guion ejecutable paso a paso: `docs/DEMO.es.md`.

| # | Tiempo | Bloque | Contenido |
|---|---|---|---|
| 1 | 0:00-2:00 | El problema y dónde encaja | Handle tiene dos capas: System of Record y Agentes Verticales; "La segunda capa no funciona sin la primera"[^1]. Elegí el objeto Clientes de la capa 1, porque cobranza, pagos y recordatorios dependen de él. Hoy cada lugar responde distinto: Cobro 58 clientes, lake 65 (9/11, `evidence/replay_v1.md`). |
| 2 | 2:00-4:00 | Rastrear un valor | João Pedro da Costa Lima: 709.89 de Birch en la página de Alder en v1. Esto rompe el "Aislamiento total por cliente"[^1]. `make trace`: saldo → recibo → póliza → registro (archivo) → llave y sello. En v2: un cliente por correduría; el registro sin documento recibe `inferred_tax_id` con su origen. |
| 3 | 4:00-6:00 | El refresh del 9/11 | Ticket "la nota desapareció". v1: 6 registros cambian de id, 2 notas huérfanas, 1 borrador huérfano. v2: 1 cambio, 0 huérfanas, 1 nota con alerta visible. Una nota en la persona equivocada es peor que una nota desaparecida. |
| 4 | 6:00-8:30 | Mismo número, composición distinta | 9/11: 58 → 65 → 69 → 74 → 60 → 58 (waterfall). Clientes entre corredurías 7 → 0; falsa unión en el eval ampliado 21 → 0. El conteo final no mide calidad. |
| 5 | 8:30-10:30 | Impacto en las acciones | Destinatario distinto en 9 recordatorios por fecha. Bloqueos por "no contactar": 2/11 1 → 3, 9/11 3 → 7. Enviables 9/11: 27 → 22. Bloquear más es el efecto correcto (Renata, ticket Birch 10/11). Son los "puntos de control humanos"[^1]. |
| 6 | 10:30-13:00 | Edición en vivo | Predecir en voz alta, cambiar `requires_birth_date` a `false`, `.\run.ps1 replay` y `check`. Esperado: 58 → 54 en Cobro y en el lake, sello `#92be8a5c`, el check falla con 28 diferencias. Volver a `true`, check en verde. |
| 7 | 13:00-15:00 | Algo que no hice | Protección por hogar (abajo). Ligada al canal de voz del agente de cobranza. |
| 8 | 15:00-17:00 | Seis meses y semana 2 | Orden: (1) "pagado" solo con confirmación de la aseguradora; (2) hogar antes del canal de voz; (3) teléfono/correo solo como apoyo. PR-17 en una frase: pedir cambios; cambian 39 ids, con la regla 0 (`evidence/pr17_check.txt`). Con muchas aseguradoras[^3], esto se repite en cada importación. |
| 9 | 17:00-20:00 | Situación pasada (3 min) | `docs/PAST_SITUATION.es.md`. |

Opcional, si preguntan cómo trabajé: `docs/DECISOES_HUMANAS.es.md` (dónde el juicio humano cambió la solución; lo principal es la cola 38 → 0).

## Bloque 7: lo que elegí no hacer

**Elección: protección de recordatorios por hogar.** (Alternativa considerada: unión "fuzzy" por nombre.)

- **Qué es:** 5 hogares con dos clientes del mismo nombre en la misma dirección, en ambas fechas (`evidence/households_2026-11-0{2,9}.json`). Un recordatorio puede llegarle al familiar equivocado.
- **Por qué importa más en Handle:** en el agente de cobranza, correo/WhatsApp/SMS pueden ser borradores para aprobación; la llamada no tiene aprobación previa[^3]. En el canal de voz, nadie atrapa el error antes.
- **Por qué no lo hice:** el dato ya existe (vínculo de hogar). La protección es una regla de acción, otra área. Mezclarlas cambiaría dos reglas en el mismo replay y escondería el efecto de cada una.
- **Por qué esta y no fuzzy:** fuzzy aumenta las uniones sin un eval de falsa unión, en contra de la regla del equipo (`context/situation.md:17`). No hacer la protección es un intercambio real, con riesgo medido.
- **Siguiente paso:** un hogar con el mismo nombre bloquea la llamada automática y va a revisión; medir cuántos borradores afecta.

## Ensayo
- Correr `.\run.ps1 all` antes; confirmar el check en verde.
- Cronometrar el bloque 6 (meta: menos de 3 minutos de ejecución).
- Tener `evidence/replay_v2.md` abierto en el waterfall.

[^1]: usehandle.ai/pt/plataforma, leído el 2026-12-08.
[^2]: usehandle.ai/pt/agentes/validacao-de-pagamentos, leído el 2026-12-08.
[^3]: usehandle.ai/pt/agentes/cobranca-multicanal, leído el 2026-12-08.
