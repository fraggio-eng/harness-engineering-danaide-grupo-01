# MDA-5 — Escalar de nivel (1, 2 y 3)

Historia: [MDA-5](../../README.md#historias-cargadas-en-jira).

Este spec describe comportamiento. No elige stack, tablas ni endpoints. Esos acuerdos están en [constitution.md](../../constitution.md). El orden de las fases está en [specs/backlog.md](../backlog.md).

## Contexto

La atención de un ticket tiene tres niveles: 1, 2 y 3. Todo ticket nace en nivel 1. Cuando la persona que lo atiende no puede resolverlo, lo escala al nivel siguiente para que lo tome alguien de ese nivel. El estado Derivado entra en esta fase. MDA-5 es requisito de MDA-6 (SLA vencido: marcar el ticket y escalarlo).

Reglas acordadas:

- Solo se escala un ticket En proceso. Al escalarlo, pasa a Derivado, sube un nivel y queda sin asignación. Las respuestas, los vencimientos de SLA, la fecha de primera respuesta y los datos del alta no cambian.
- Se sube de a un nivel por vez (1 → 2 → 3). Un ticket en nivel 3 no se escala más.
- Un ticket Derivado se asigna igual que uno Abierto: la persona del nivel nuevo lo toma y el ticket vuelve a En proceso, sin cambiar de nivel. Esto amplía el R2 de [MDA-2](../002-asignar-responder/spec.md), que hasta ahora solo aceptaba asignar tickets Abiertos.
- El nivel se ve en el detalle y en cada ítem del listado, y el listado se puede filtrar por nivel con las mismas reglas que los filtros de MDA-2. Esto amplía los datos del listado que fija el R10 de MDA-2.

Un ticket Derivado no se responde ni se cierra: MDA-2 R6 y MDA-3 R3 ya lo rechazan. Esta fase no los repite.

En los ejemplos se usan datos inventados, como el cliente `ana.gomez@example.com` y la persona `Operador Ejemplo`.

## Historias

- Como persona de soporte, quiero escalar un ticket En proceso al nivel siguiente, para que lo atienda alguien con más experiencia.
- Como persona de soporte del nivel siguiente, quiero tomar un ticket Derivado, para seguir su atención.
- Como persona de soporte u operaciones, quiero ver y filtrar los tickets por nivel, para saber qué atiende cada nivel.

## Criterios

- **R1.** CUANDO se crea un ticket, el sistema DEBE asignarle el nivel 1.
- **R2.** SI se escala un identificador que no corresponde a ningún ticket, ENTONCES el sistema DEBE indicar que no existe.
- **R3.** SI se escala un ticket que no está en estado En proceso, ENTONCES el sistema DEBE rechazar el escalamiento y dejar el ticket como estaba. *Nota: desde MDA-6, la revisión de SLA también escala tickets Abiertos y Derivados (ver [specs/006-sla-vencido](../006-sla-vencido/spec.md), R5); el rechazo sigue vigente para el escalamiento manual.*
- **R4.** SI se escala un ticket En proceso que ya está en nivel 3, ENTONCES el sistema DEBE rechazar el escalamiento y dejar el ticket como estaba.
- **R5.** CUANDO se escala un ticket En proceso en nivel 1 o 2, el sistema DEBE subir su nivel en uno.
- **R6.** CUANDO se escala un ticket En proceso en nivel 1 o 2, el sistema DEBE pasar el estado a Derivado y dejar la asignación vacía, sin cambiar las respuestas, los vencimientos de SLA, la fecha de primera respuesta ni los datos del alta.
- **R7.** CUANDO se asigna una persona a un ticket en estado Derivado, el sistema DEBE guardar esa persona recortando espacios al inicio y al final y pasar el estado a En proceso sin cambiar el nivel.
- **R8.** CUANDO se consulta un ticket, el sistema DEBE devolver su nivel.
- **R9.** CUANDO se listan los tickets, el sistema DEBE devolver el nivel de cada uno, con el orden definido en MDA-1.
- **R10.** CUANDO se listan los tickets informando un nivel, solo o combinado con estado, prioridad o cliente, el sistema DEBE devolver solo los que coinciden con cada filtro informado, en el orden definido en MDA-1.
- **R11.** SI el nivel informado al listar no es 1, 2 ni 3, ENTONCES el sistema DEBE rechazar el listado.

## Fuera de alcance

- Marcar un SLA vencido y escalar por vencimiento (MDA-6).
- Reportes para operaciones, incluidos los abiertos por nivel (MDA-7).
- Bajar de nivel o saltear niveles.
- Guardar el motivo del escalamiento, quién escaló y el historial de cambios de nivel.
- Recalcular los vencimientos de SLA al escalar.
- Completar el nivel de tickets creados antes de esta fase.
- Responder o cerrar un ticket Derivado.
- La concurrencia de responder con el control de estado actual (MDA-8).
- Pasar a Bloqueado, borrado lógico, chat en vivo, facturación y acceso del cliente final.
- Autenticación, paginación y edición de los datos del alta.

## Preguntas abiertas

No quedan preguntas abiertas. El R2 y el R10 de MDA-2 suman una nota que remite a este spec (asignar desde Derivado y nivel en el listado), como se hizo con el R5 de MDA-1 en MDA-4.
