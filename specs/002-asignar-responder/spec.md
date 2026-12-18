# MDA-2 — Asignar y responder tickets

Historia: [MDA-2](../../README.md#historias-cargadas-en-jira).

Este spec describe comportamiento. No elige stack, tablas ni endpoints. Esos acuerdos están en [constitution.md](../../constitution.md). El orden de las fases está en [specs/backlog.md](../backlog.md).

## Contexto

Soporte toma un ticket que quedó Abierto en MDA-1 y lo asigna a una persona. Con esa asignación el ticket pasa a En proceso. A partir de ahí, soporte deja respuestas de texto asociadas al ticket. Soporte y operaciones filtran el listado por estado, prioridad y cliente.

La persona asignada y el cliente son texto. En los ejemplos se usan datos inventados, como el cliente `ana.gomez@example.com` y la persona `Operador Ejemplo`.

## Historias

- Como persona de soporte, quiero asignar un ticket Abierto a una persona, para que pase a En proceso.
- Como persona de soporte, quiero registrar una respuesta en un ticket En proceso, para dejar asentado lo que se le respondió al cliente.
- Como persona de soporte u operaciones, quiero filtrar el listado por estado, prioridad y cliente, para ver solo los tickets que me importan.

## Criterios

- **R1.** SI falta la persona al asignar, o queda vacía después de recortar espacios, ENTONCES el sistema DEBE rechazar la asignación y dejar el ticket como estaba.
- **R2.** SI se asigna una persona a un ticket que no está en estado Abierto, ENTONCES el sistema DEBE rechazar la asignación y dejar el ticket como estaba. *Nota: desde MDA-5, también se acepta asignar un ticket en estado Derivado (ver [specs/005-escalar](../005-escalar/spec.md), R7); el rechazo sigue vigente para los demás estados.*
- **R3.** CUANDO se asigna una persona a un ticket en estado Abierto, el sistema DEBE guardar esa persona recortando espacios al inicio y al final y pasar el estado a En proceso.
- **R4.** SI se asigna una persona a un identificador que no corresponde a ningún ticket, ENTONCES el sistema DEBE indicar que no existe.
- **R5.** SI falta el texto de la respuesta, o queda vacío después de recortar espacios, ENTONCES el sistema DEBE rechazar la respuesta y no guardarla.
- **R6.** SI se registra una respuesta en un ticket que no está en estado En proceso, ENTONCES el sistema DEBE rechazar la respuesta y no guardarla.
- **R7.** CUANDO se registra una respuesta con texto en un ticket en estado En proceso, el sistema DEBE guardarla asociada a ese ticket, recortando espacios al inicio y al final.
- **R8.** SI se registra una respuesta en un identificador que no corresponde a ningún ticket, ENTONCES el sistema DEBE indicar que no existe.
- **R9.** CUANDO se consulta un ticket, el sistema DEBE devolver sus respuestas en el orden en que se registraron, cada una solo con su texto, o ninguna si todavía no hay.
- **R10.** CUANDO se listan los tickets sin informar estado, prioridad ni cliente, el sistema DEBE devolver el listado con el orden y los datos definidos en MDA-1. *Nota: desde MDA-5, cada ítem del listado suma su nivel (ver [specs/005-escalar](../005-escalar/spec.md), R9); el orden sigue vigente.*
- **R11.** CUANDO se listan los tickets informando estado, prioridad, cliente o una combinación de ellos, el sistema DEBE devolver solo los que coinciden con cada filtro informado, recortando espacios y por igualdad exacta con el valor guardado, en el orden definido en MDA-1.
- **R12.** SI la prioridad informada no es Crítica, Alta, Media ni Baja, o el estado informado no es Abierto, En proceso, Derivado, Bloqueado ni Cerrado, ENTONCES el sistema DEBE rechazar el listado.

## Fuera de alcance

- Cerrar y pasar a Cerrado (MDA-3).
- Calcular SLA de primera respuesta o de resolución, y marcar un SLA vencido (MDA-4, MDA-6).
- Escalar de nivel y pasar a Derivado (MDA-5).
- Reportes para operaciones (MDA-7).
- Pasar a Bloqueado, borrado lógico, chat en vivo, facturación y acceso del cliente final.
- Autenticación, paginación y edición de cliente, título, categoría, prioridad o descripción.
- Reasignar un ticket que ya está En proceso, y guardar quién escribió cada respuesta.

## Preguntas abiertas

No quedan preguntas abiertas. Reasignar un ticket En proceso y guardar quién escribió cada respuesta se decidieron fuera de alcance de esta fase.
