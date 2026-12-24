# Backlog · Mesa de Ayuda

Fases chicas, en orden de implementación. Una historia por fase. El número de Jira no es el orden de trabajo: el orden es esta lista. Se revisa entre fase y fase.

La fase en curso es la primera casilla sin marcar.

- [x] 1 · [MDA-1](../README.md#historias-cargadas-en-jira) Crear y consultar tickets → [spec](001-tickets/spec.md)
- [x] 2 · [MDA-2](../README.md#historias-cargadas-en-jira) Asignar y responder tickets → [spec](002-asignar-responder/spec.md)
- [x] 3 · [MDA-3](../README.md#historias-cargadas-en-jira) Cerrar tickets → [spec](003-cerrar/spec.md)
- [x] 4 · [MDA-4](../README.md#historias-cargadas-en-jira) SLA por prioridad: vencimientos de primera respuesta y de resolución → [spec](004-sla/spec.md)
- [x] 5 · [MDA-5](../README.md#historias-cargadas-en-jira) Escalar de nivel (1, 2 y 3) → [spec](005-escalar/spec.md)
- [x] 6 · [MDA-6](../README.md#historias-cargadas-en-jira) SLA vencido: marcar el ticket y escalarlo → [spec](006-sla-vencido/spec.md)
- [x] 7 · [MDA-7](../README.md#historias-cargadas-en-jira) Reportes para operaciones: abiertos por nivel y cumplimiento de SLA → [spec](007-reportes/spec.md)
- [ ] 8 · MDA-8 Concurrencia en responder: pasar al patrón de actualización condicional del cierre (detectado al responder)

## Decisiones que viajan con las fases

Estados de un ticket: Abierto, En proceso, Derivado, Bloqueado y Cerrado.

- **MDA-1.** Al crear, el ticket exige cliente, título, categoría, prioridad y descripción. El estado inicial es Abierto. Consultar muestra título, descripción, fecha de creación, prioridad, asignación y estado. El listado no filtra: va por prioridad (Crítica, Alta, Media, Baja) y, dentro de la misma prioridad, del más antiguo al más reciente. La asignación puede venir vacía hasta MDA-2. El vencimiento de SLA no se calcula en esta fase.
- **MDA-2.** Asignar y responder. El estado En proceso entra en esta fase. También entran los filtros del listado por estado, prioridad y cliente.
  - Pendiente heredado de MDA-1, primera tarea de la fase: escribir el test de persistencia entre sesiones de base de datos (ver [cierre de MDA-1](001-tickets/cierre.md#pendiente-para-la-siguiente-fase)).
- **MDA-3.** Cerrar. El estado Cerrado entra en esta fase.
- **MDA-4.** El reloj arranca en la fecha de carga. La primera respuesta vence a los 10 minutos: el sistema calcula ese vencimiento al crear el ticket. La resolución está toda en horas. Se tomó el menor de cada rango anterior para que el criterio sea un solo número y el orden de exigencia se mantenga (1 día = 24 horas, 1 semana = 168 horas).
  - Crítica: 24 horas.
  - Alta: 48 horas.
  - Media: 72 horas.
  - Baja: 168 horas.
- **MDA-5.** Escalar de nivel (1, 2 y 3). El estado Derivado entra en esta fase. Es requisito de MDA-6: se hace antes.
- **MDA-6.** SLA vencido: marcar el ticket y escalarlo. Depende de MDA-1, MDA-4 (vencimientos guardados) y MDA-5 (escalar de nivel). Se hace entera después de MDA-5, sin partirla. Para cambiar el estado usa desde el inicio el patrón de actualización condicional del cierre, para no sumar la carrera de concurrencia que tiene anotada MDA-8.
- **MDA-7.** Va después de MDA-6. El cumplimiento de SLA se calcula con las fechas guardadas (vencimientos, primera respuesta y cierre), no con las marcas de MDA-6: así también cuenta los cumplimientos tardíos que ninguna revisión marcó.
- **MDA-8.** Se difiere: MDA-6 no la necesita si usa el patrón condicional del cierre.
  - Pendiente heredado de MDA-6: probar en PostgreSQL la revisión de SLA, incluidas dos revisiones simultáneas (ver [Registro de MDA-6](006-sla-vencido/tasks.md#t13--verificación-y-revisión)). Se suma a la prueba pendiente de escalar y asignar de MDA-5.
  - Pendiente heredado de MDA-7: probar en PostgreSQL los dos reportes, abiertos por nivel y cumplimiento de SLA (ver [Registro de MDA-7](007-reportes/tasks.md#t13--verificación-y-revisión)).
- **Bloqueado** es un estado válido. Queda anotado hasta que aparezca una historia propia. No se agrega a una fase existente.
