# MDA-3 — Cerrar tickets

Historia: [MDA-3](../../README.md#historias-cargadas-en-jira).

Este spec describe comportamiento. No elige stack, tablas ni endpoints. Esos acuerdos están en [constitution.md](../../constitution.md). El orden de las fases está en [specs/backlog.md](../backlog.md).

## Contexto

Soporte cierra un ticket que está En proceso cuando terminó de atenderlo. Con el cierre, el ticket pasa a Cerrado. El estado Cerrado entra en esta fase. Cerrar no es borrar: el ticket sigue en la base, se puede consultar y aparece en el listado. El borrado lógico es otra operación y la hace operaciones.

Un ticket Cerrado ya no se asigna ni se responde. MDA-2 ya lo cubre con R2 y R6, que rechazan asignar fuera de Abierto y responder fuera de En proceso. Esta fase no los repite.

El listado de tickets cerrados ya lo cubre MDA-2: sin filtros incluye todos los estados (R10) y el filtro por estado acepta Cerrado (R11). Esta fase no los repite.

Al cerrar, el cliente se anonimiza. Por eso un ticket cerrado ya no aparece al filtrar por su cliente original: el filtro de MDA-2 sigue comparando contra el valor guardado y no se modifica su código. Es una consecuencia aceptada para cumplir lo que pide el curso.

En los ejemplos se usan datos inventados, como el cliente `ana.gomez@example.com` y la persona `Operador Ejemplo`.

## Historias

- Como persona de soporte, quiero cerrar un ticket En proceso, para dejar asentado que terminó su atención.
- Como persona de soporte u operaciones, quiero consultar un ticket cerrado, para ver cuándo se cerró y qué se respondió.

## Criterios

- **R1.** SI se cierra un identificador que no corresponde a ningún ticket, ENTONCES el sistema DEBE indicar que no existe.
- **R2.** SI se cierra un ticket que ya está en estado Cerrado, ENTONCES el sistema DEBE rechazar el cierre y dejar el ticket como estaba.
- **R3.** SI se cierra un ticket en estado Abierto, Derivado o Bloqueado, ENTONCES el sistema DEBE rechazar el cierre y dejar el ticket como estaba.
- **R4.** CUANDO se cierra un ticket en estado En proceso, el sistema DEBE pasar el estado a Cerrado sin cambiar la asignación, las respuestas ni los demás datos del alta, salvo el cliente.
- **R5.** CUANDO se cierra un ticket en estado En proceso, el sistema DEBE guardar la fecha y hora del cierre.
- **R6.** CUANDO se consulta un ticket, el sistema DEBE devolver su fecha de cierre, o ninguna si no está Cerrado.
- **R7.** CUANDO se cierra un ticket en estado En proceso, el sistema DEBE reemplazar el cliente por un valor anónimo fijo.

## Fuera de alcance

- Calcular SLA de primera respuesta o de resolución, y marcar un SLA vencido (MDA-4, MDA-6).
- Escalar de nivel y pasar a Derivado (MDA-5).
- Reportes para operaciones, incluido el cumplimiento de SLA (MDA-7).
- Pasar a Bloqueado, borrado lógico, chat en vivo, facturación y acceso del cliente final.
- Reabrir un ticket Cerrado.
- Guardar quién cerró el ticket, y pedir un motivo o una nota de cierre.
- Anonimizar textos libres (título, descripción, respuestas) y la redacción en logs.
- Autenticación, paginación y edición de los datos del alta.

## Preguntas abiertas

No quedan preguntas abiertas. Reabrir, guardar quién cerró, pedir una nota de cierre y anonimizar textos libres y logs se decidieron fuera de alcance de esta fase.
