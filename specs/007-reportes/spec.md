# MDA-7 — Reportes para operaciones: abiertos por nivel y cumplimiento de SLA

Historia: [MDA-7](../../README.md#historias-cargadas-en-jira).

Este spec describe comportamiento. No elige stack, tablas ni rutas. Esos acuerdos están en [constitution.md](../../constitution.md). El orden de las fases está en [specs/backlog.md](../backlog.md).

## Contexto

Operaciones necesita dos números que hoy no tiene: cuántos tickets abiertos atiende cada nivel y qué parte de los compromisos de atención se cumple. Los datos ya están guardados: el nivel desde [MDA-5](../005-escalar/spec.md) y los vencimientos y la fecha de primera respuesta desde [MDA-4](../004-sla/spec.md). Esta fase los cuenta y los muestra.

Reglas acordadas:

- **Abiertos por nivel.** Cuenta todos los tickets no Cerrados: Abierto, En proceso, Derivado y Bloqueado. Muestra siempre los niveles 1, 2 y 3, y el total.
- **Cumplimiento de SLA.** La primera respuesta y la resolución se miden por separado. Para cada una se muestran los cumplidos, los no cumplidos, los que están en plazo y el porcentaje de cumplimiento, en total y por prioridad.
- **Se calcula con las fechas guardadas**, no con las marcas de [MDA-6](../006-sla-vencido/spec.md). Un cumplimiento tardío que ninguna revisión llegó a marcar cuenta como no cumplido. Por eso la cantidad de no cumplidos puede ser distinta de la cantidad de tickets marcados.
- **Fechas en UTC.** Todas las fechas que devuelve el sistema (alta, consulta, listado y las operaciones que devuelven un ticket) salen en UTC con Z al final. Una fecha guardada sin zona horaria se lee como UTC. Una fecha vacía sigue vacía.

En este spec, la **fecha de cumplimiento** es la fecha de primera respuesta para el SLA de primera respuesta, y la fecha de cierre para el SLA de resolución.

En los ejemplos se usan datos inventados, como el cliente `ana.gomez@example.com` y la persona `Operador Ejemplo`.

## Supuestos

- **S1.** Cumplido: la fecha de cumplimiento es anterior o igual al vencimiento.
- **S2.** No cumplido: la fecha de cumplimiento es posterior al vencimiento, o no hay fecha y el vencimiento ya pasó. En el instante exacto del vencimiento todavía no está vencido, igual que en MDA-6.
- **S3.** En plazo: no hay fecha de cumplimiento y el vencimiento todavía no pasó.
- **S4.** Un ticket Cerrado sin ninguna respuesta cuenta como primera respuesta no cumplida, aunque se haya cerrado antes del vencimiento.
- **S5.** Porcentaje de cumplimiento = cumplidos / (cumplidos + no cumplidos), con un decimal. Los que están en plazo no entran. Si no hay nada para medir, va vacío, no 0.
- **S6.** Un ticket sin vencimiento guardado (anterior a MDA-4) no entra en el cumplimiento de ese SLA, pero sí en los abiertos por nivel.
- **S7.** El cumplimiento incluye todos los tickets, abiertos y cerrados, sin filtro de período.
- **S8.** Los reportes solo leen: no marcan, no escalan y no cambian nada. No hace falta ejecutar antes la revisión de SLA.
- **S9.** El formato de fechas no recorta precisión: si hay fracciones de segundo, se conservan.
- **S10.** El porcentaje se redondea al decimal más cercano y el empate va hacia arriba: 1 cumplido de 16 es 6,25 y se muestra 6,3.

## Historias

- Como persona de operaciones, quiero ver cuántos tickets abiertos hay en cada nivel, para repartir la carga de trabajo.
- Como persona de operaciones, quiero ver qué parte de las primeras respuestas y de las resoluciones se cumplió a tiempo, en total y por prioridad, para saber dónde no llegamos.
- Como persona de soporte u operaciones, quiero que todas las fechas salgan en la misma zona horaria, para compararlas sin dudas.

## Criterios

- **R1.** CUANDO se pide el reporte de abiertos por nivel, el sistema DEBE devolver la cantidad de tickets no Cerrados de cada nivel (1, 2 y 3), con 0 en los niveles que no tienen ninguno.
- **R2.** CUANDO se pide el reporte de abiertos por nivel, el sistema DEBE devolver el total de tickets no Cerrados.
- **R3.** CUANDO se pide el reporte de cumplimiento, el sistema DEBE contar como cumplido, en cada SLA por separado, cada ticket con fecha de cumplimiento anterior o igual a su vencimiento.
- **R4.** CUANDO se pide el reporte de cumplimiento, el sistema DEBE contar como no cumplido, en cada SLA por separado, cada ticket con fecha de cumplimiento posterior a su vencimiento, o sin fecha de cumplimiento y con el vencimiento ya pasado, tenga o no la marca de MDA-6.
- **R5.** CUANDO se pide el reporte de cumplimiento, el sistema DEBE contar como en plazo, en cada SLA por separado, cada ticket sin fecha de cumplimiento cuyo vencimiento no pasó, salvo el caso de R6.
- **R6.** SI un ticket Cerrado con vencimiento de primera respuesta no tiene ninguna respuesta, ENTONCES el sistema DEBE contarlo como no cumplido en primera respuesta, aunque ese vencimiento no haya pasado.
- **R7.** CUANDO se pide el reporte de cumplimiento y hay tickets cumplidos o no cumplidos, el sistema DEBE devolver el porcentaje que representan los cumplidos sobre la suma de cumplidos y no cumplidos, con un decimal.
- **R8.** SI no hay tickets cumplidos ni no cumplidos para medir, ENTONCES el sistema DEBE devolver vacío el porcentaje de cumplimiento.
- **R9.** SI un ticket no tiene guardado el vencimiento de un SLA, ENTONCES el sistema DEBE dejarlo fuera de las cantidades de ese SLA.
- **R10.** CUANDO se pide el reporte de cumplimiento, el sistema DEBE devolver las cantidades y el porcentaje de cada SLA para el total y para cada prioridad (Crítica, Alta, Media y Baja), aunque una prioridad no tenga tickets.
- **R11.** CUANDO se pide cualquiera de los dos reportes, el sistema DEBE dejar todos los tickets como estaban.
- **R12.** CUANDO el sistema devuelve un ticket, solo o dentro del listado, el sistema DEBE expresar cada fecha que tenga valor en UTC, con Z al final y con las fracciones de segundo guardadas.

## Fuera de alcance

- Filtrar los reportes por fecha o por período.
- Exportar los reportes, gráficos y pantallas.
- Promedios de tiempo de respuesta o de resolución.
- Reportes por persona, por categoría o por cliente.
- Cambios en la revisión de SLA y en las marcas de MDA-6.
- Guardar los reportes o su historial.
- Completar vencimientos de tickets creados antes de MDA-4.
- La concurrencia de responder y las pruebas pendientes en la base de producción (MDA-8).
- Pasar a Bloqueado, borrado lógico, chat en vivo, facturación y acceso del cliente final.
- Autenticación, paginación y edición de los datos del alta.

## Preguntas abiertas

No quedan preguntas abiertas. El equipo confirmó los supuestos S1 a S10. El contexto de MDA-6 suma una nota que remite a este spec, porque anticipaba que los reportes leerían sus marcas.
