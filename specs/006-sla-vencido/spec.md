# MDA-6 — SLA vencido: marcar el ticket y escalarlo

Historia: [MDA-6](../../README.md#historias-cargadas-en-jira).

Este spec describe comportamiento. No elige stack, tablas ni rutas. Esos acuerdos están en [constitution.md](../../constitution.md). El orden de las fases está en [specs/backlog.md](../backlog.md).

## Contexto

Cada ticket guarda desde [MDA-4](../004-sla/spec.md) cuándo vencen su primera respuesta y su resolución. Esta fase revisa esos vencimientos: marca los tickets que no cumplieron y los escala al nivel siguiente, para que los tome alguien con más experiencia. MDA-7 (reportes) lee estas marcas. *Nota: finalmente MDA-7 calcula el cumplimiento con las fechas guardadas, no con las marcas (ver [specs/007-reportes](../007-reportes/spec.md)).*

Reglas acordadas:

- La revisión la dispara una persona con una operación de la API. No hay un proceso automático: hasta que alguien la ejecuta, un ticket vencido sigue sin marca.
- Los dos SLA (primera respuesta y resolución) se marcan por separado.
- El ticket se escala por vencimiento una sola vez: la primera vez que recibe una marca. Si en la misma revisión vencen los dos SLA, recibe las dos marcas y sube un solo nivel.
- Al escalar por vencimiento, un ticket Abierto, En proceso o Derivado sube un nivel y queda Derivado y sin asignación. Un ticket en nivel 3 o Bloqueado solo se marca. Un ticket Cerrado no se toca.

El escalamiento manual de [MDA-5](../005-escalar/spec.md) no cambia: sigue aceptando solo tickets En proceso. El escalamiento por vencimiento es otra vía, y es la única que también alcanza a los tickets Abiertos y Derivados.

En los ejemplos se usan datos inventados, como el cliente `ana.gomez@example.com` y la persona `Operador Ejemplo`.

## Supuestos

- **S1.** Vencido significa que ya pasó el plazo y todavía no se cumplió. La primera respuesta se cumple cuando se registra; la resolución, cuando el ticket se cierra. En el instante exacto del vencimiento todavía no está vencido.
- **S2.** Las marcas se ven solo al consultar un ticket, como sí o no para cada SLA. El listado no cambia y no se guarda la fecha de la marca.
- **S3.** Un cumplimiento tardío que ninguna revisión llegó a marcar no se marca después. Queda para MDA-7, que lo puede calcular con las fechas guardadas.
- **S4.** Una marca no se borra: sigue aunque después se responda o se cierre el ticket.
- **S5.** Cada revisión recorre todos los tickets, no uno en particular, y devuelve cuántos tickets marcó y cuántos escaló.
- **S6.** Si la primera marca llega cuando el ticket está Bloqueado o en nivel 3, tampoco se escala más adelante por vencimiento. El escalamiento manual sigue disponible.
- **S7.** Haber escalado a mano un ticket no evita que suba otro nivel la primera vez que se marca.
- **S8.** Un ticket sin vencimientos guardados (anterior a MDA-4) no se marca.

## Historias

- Como persona de operaciones, quiero ejecutar una revisión que marque los tickets con SLA vencido, para saber qué compromisos no se cumplieron.
- Como persona de soporte del nivel siguiente, quiero recibir los tickets vencidos como Derivados, para tomarlos y seguir su atención.
- Como persona de soporte u operaciones, quiero ver en un ticket qué SLA venció, para entender por qué cambió de nivel.

## Criterios

- **R1.** CUANDO se ejecuta la revisión de SLA, el sistema DEBE marcar como vencida la primera respuesta de cada ticket no Cerrado que pasó ese vencimiento y no tiene fecha de primera respuesta.
- **R2.** CUANDO se ejecuta la revisión de SLA, el sistema DEBE marcar como vencida la resolución de cada ticket no Cerrado que pasó ese vencimiento.
- **R3.** SI al ejecutar la revisión un ticket sin marcas no tiene ningún SLA vencido, ENTONCES el sistema DEBE dejarlo como estaba.
- **R4.** SI al ejecutar la revisión un ticket está Cerrado, ENTONCES el sistema DEBE dejarlo como estaba, aunque sus plazos hayan pasado.
- **R5.** CUANDO la revisión marca por primera vez un ticket Abierto, En proceso o Derivado en nivel 1 o 2, el sistema DEBE subir su nivel en uno, aunque se marquen los dos SLA a la vez.
- **R6.** CUANDO la revisión marca por primera vez un ticket Abierto, En proceso o Derivado en nivel 1 o 2, el sistema DEBE pasar el estado a Derivado y dejar la asignación vacía, sin cambiar las respuestas, los vencimientos de SLA, la fecha de primera respuesta ni los datos del alta.
- **R7.** SI el ticket que la revisión marca está en nivel 3, ENTONCES el sistema DEBE conservar su estado, su nivel y su asignación.
- **R8.** SI el ticket que la revisión marca está Bloqueado, ENTONCES el sistema DEBE conservar su estado, su nivel y su asignación.
- **R9.** SI al ejecutar la revisión un ticket ya tiene una marca de una revisión anterior, ENTONCES el sistema DEBE conservar su estado, su nivel y su asignación, aunque marque el otro SLA.
- **R10.** CUANDO se responde o se cierra un ticket marcado, el sistema DEBE conservar sus marcas de SLA vencido.
- **R11.** CUANDO se consulta un ticket, el sistema DEBE devolver si su primera respuesta y su resolución están marcadas como vencidas, cada una por separado.
- **R12.** CUANDO termina la revisión de SLA, el sistema DEBE devolver cuántos tickets recibieron una marca nueva y cuántos se escalaron en esa revisión.

## Fuera de alcance

- Ejecutar la revisión en forma automática o programada, y avisar a alguien de un vencimiento.
- Reportes para operaciones, incluidos el cumplimiento de SLA y los cumplimientos tardíos sin marca (MDA-7).
- Mostrar las marcas en el listado o filtrar por ellas.
- Guardar la fecha de la marca, quién ejecutó la revisión y el historial de cambios de nivel.
- Quitar una marca, y volver a escalar por vencimiento un ticket ya marcado.
- Recalcular los vencimientos al escalar, y pausar el reloj de un ticket Bloqueado.
- Completar vencimientos o marcas de tickets creados antes de esta fase.
- La concurrencia de responder con el control de estado actual (MDA-8).
- Pasar a Bloqueado, borrado lógico, chat en vivo, facturación y acceso del cliente final.
- Autenticación, paginación y edición de los datos del alta.

## Preguntas abiertas

No quedan preguntas abiertas. El equipo confirmó los supuestos S1 a S8. El R3 de MDA-5 suma una nota que remite a este spec, como se hizo con el R2 y el R10 de MDA-2.
