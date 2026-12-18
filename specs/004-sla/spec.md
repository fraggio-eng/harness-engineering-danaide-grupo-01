# MDA-4 — SLA por prioridad: vencimientos de primera respuesta y de resolución

Historia: [MDA-4](../../README.md#historias-cargadas-en-jira).

Este spec describe comportamiento. No elige stack, tablas ni endpoints. Esos acuerdos están en [constitution.md](../../constitution.md). El orden de las fases está en [specs/backlog.md](../backlog.md).

## Contexto

Cada ticket tiene dos compromisos de atención: una primera respuesta y una resolución. Esta fase calcula cuándo vence cada uno y registra cuándo llegó la primera respuesta, para que MDA-6 (SLA vencido) y MDA-7 (cumplimiento de SLA) solo tengan que leer esos datos.

Lo decidido en el [backlog](../backlog.md#decisiones-que-viajan-con-las-fases):

- El reloj arranca en la fecha de creación del ticket y corre corrido, las 24 horas de los 7 días, sin horario hábil ni feriados.
- La primera respuesta vence 10 minutos después de la creación.
- La resolución vence, según la prioridad, a las 24 horas (Crítica), 48 horas (Alta), 72 horas (Media) o 168 horas (Baja) de la creación.

Los vencimientos se calculan una sola vez, al crear el ticket. No se recalculan al asignar, responder ni cerrar, y la prioridad no se edita. Si la creación trae vencimientos, se ignoran. Desde esta fase, el R5 de [MDA-1](../001-tickets/spec.md) (crear sin vencimiento de SLA) queda reemplazado por R1 y R2.

La primera respuesta es la primera respuesta registrada en el ticket (MDA-2 R7). La asignación no cuenta como respuesta. Una respuesta rechazada no deja fecha de primera respuesta.

Los vencimientos y la fecha de primera respuesta se ven al consultar un ticket, igual que la fecha de cierre. El listado no cambia.

En los ejemplos se usan datos inventados, como el cliente `ana.gomez@example.com` y la persona `Operador Ejemplo`.

## Historias

- Como persona de soporte, quiero ver cuándo vencen la primera respuesta y la resolución de un ticket, para atenderlo a tiempo.
- Como persona de operaciones, quiero que quede registrado cuándo se respondió por primera vez, para poder medir después el cumplimiento del SLA.

## Criterios

- **R1.** CUANDO se crea un ticket, el sistema DEBE guardar el vencimiento de primera respuesta 10 minutos después de su fecha de creación.
- **R2.** CUANDO se crea un ticket, el sistema DEBE guardar el vencimiento de resolución sumando a su fecha de creación las horas de su prioridad: 24 para Crítica, 48 para Alta, 72 para Media y 168 para Baja.
- **R3.** CUANDO se consulta un ticket, el sistema DEBE devolver sus vencimientos de primera respuesta y de resolución, y su fecha de primera respuesta, o ninguna si todavía no tiene.
- **R4.** CUANDO se registra la primera respuesta de un ticket, el sistema DEBE guardar la fecha y hora de esa respuesta.
- **R5.** CUANDO se registra una respuesta en un ticket que ya tiene fecha de primera respuesta, el sistema DEBE conservar esa fecha.

## Fuera de alcance

- Marcar un SLA vencido y escalar el ticket (MDA-6).
- Escalar de nivel y pasar a Derivado (MDA-5).
- Reportes para operaciones, incluido el cumplimiento de SLA (MDA-7).
- Horario hábil, feriados y pausar el reloj (por ejemplo, con el estado Bloqueado).
- Recalcular los vencimientos por un cambio de prioridad o de cualquier dato del alta.
- Completar vencimientos o fecha de primera respuesta de tickets creados antes de esta fase.
- Mostrar vencimientos o fecha de primera respuesta en el listado.
- Guardar la fecha de cada respuesta y quién la escribió.
- La concurrencia de asignar y responder con el control de estado actual (MDA-8).
- Pasar a Bloqueado, borrado lógico, chat en vivo, facturación y acceso del cliente final.
- Autenticación, paginación y edición de los datos del alta.

## Preguntas abiertas

No quedan preguntas abiertas. Registrar la primera respuesta se decidió en esta fase (opción B del replanning de MDA-2). El reloj corrido, la vista solo en el detalle y dejar afuera los tickets anteriores a esta fase también quedaron decididos.
