# Plan de implementación · MDA-2 — Asignar y responder tickets

Basado en [constitution.md](../../constitution.md) y [specs/002-asignar-responder/spec.md](spec.md).
El pendiente de persistencia está en [specs/001-tickets/cierre.md](../001-tickets/cierre.md) y en la fila «Persistencia entre llamadas independientes» de [specs/001-tickets/plan.md](../001-tickets/plan.md).

## Enfoque

MDA-2 se apoya en la API ya existente (FastAPI, SQLAlchemy, SQLite en tests, PostgreSQL en Compose). No se reabre el stack. Cada criterio R1–R12 tiene un test `test_r<n>_…` escrito y visto en rojo por la razón indicada en la tarea antes del código que lo pone verde. La primera tarea es el test de persistencia entre sesiones, heredado de MDA-1: no es un criterio de este spec.

Asignar y responder son dos operaciones nuevas. El listado de MDA-1 sigue igual cuando no llegan filtros. Con filtros, se achica por estado, prioridad y cliente, y conserva el orden ya definido (prioridad Crítica → Baja, luego del más antiguo al más reciente, luego `seq`).

## Decisiones por defecto

| Decisión | Por qué | Alternativa descartada | R<n> |
| :--- | :--- | :--- | :--- |
| `POST /tickets/{ticket_id}/asignacion` con cuerpo `{"asignacion": "Operador Ejemplo"}` | Mismo nombre de campo que el ticket en MDA-1 | Un campo `persona` distinto del que ya persiste el ticket | R1–R4 |
| `POST /tickets/{ticket_id}/respuestas` con cuerpo `{"texto": "..."}` | La respuesta es texto asociado al ticket, sin autor | Guardar la respuesta dentro de `descripcion` | R5–R8 |
| `200` al asignar, `201` al responder, `422` si el cuerpo es inválido, `404` si el id no existe, `409` si el estado no permite la operación | `422` y `404` siguen el criterio de MDA-1. El `409` separa «el ticket existe, pero el estado no corresponde» de un cuerpo mal formado | Usar `422` también para el estado | R1–R8 |
| El `404` reutiliza el detalle de MDA-1: «El ticket consultado no existe.» | El spec pide indicar que no existe, y ese texto ya está cubierto por tests | Un mensaje distinto por operación | R4, R8 |
| Tabla `respuestas` (`seq`, `ticket_id`, `texto`), ordenada por `seq` | Varias respuestas, en el orden de alta, cada una solo con su texto | Una sola columna en `tickets` que pisa la respuesta anterior | R7, R9 |
| `respuestas` solo en el detalle (`GET /tickets/{id}` y la respuesta de asignar). El listado no la incluye | R9 es de la consulta. R10 pide los datos del listado de MDA-1 | Meter `respuestas` en cada ítem del listado | R9, R10 |
| Filtros opcionales `estado`, `prioridad` y `cliente` en `GET /tickets`. Si vienen varios, todos se aplican. Se recortan espacios y se compara por igualdad exacta, distinguiendo mayúsculas | Es el comportamiento de R11. Sin ningún filtro, la consulta sigue siendo la de MDA-1 | Búsqueda parcial o sin distinguir mayúsculas | R10–R12 |
| Catálogo de `estado` para filtrar: Abierto, En proceso, Derivado, Bloqueado, Cerrado. Catálogo de `prioridad`: Crítica, Alta, Media, Baja | R12 nombra esos valores. Un estado del catálogo sin tickets devuelve `[]` | Rechazar Derivado, Bloqueado o Cerrado porque esta fase no los asigna | R12 |
| Asignar no toca cliente, título, categoría, prioridad, descripción, fecha ni SLA. Responder no cambia el estado ni la asignación | El spec no pide editar el alta ni calcular SLA | Aprovechar la operación para actualizar otros campos | R3, R7 |
| Campos de más (`autor`, `estado`, `id`) se ignoran | En MDA-1 el alta ya ignora campos de sistema. Esta fase no guarda quién escribió la respuesta | Persistir `autor` | Fuera de alcance |
| El test de persistencia heredado se llama `test_persistencia_entre_sesiones_mda1`, sin prefijo `test_r<n>_` | El gate de trazabilidad junta los `test_rN` de todo el repo en un solo conjunto. Un `test_r3_` de persistencia haría figurar cubierto el R3 de MDA-2. El R3 de MDA-1 ya está cubierto por sus tests | `test_r3_persiste_entre_sesiones` | Pendiente de MDA-1 |

## Trazabilidad

Un test por criterio. Los casos borde viajan dentro de ese test (parametrizados cuando hace falta). El de persistencia es anterior y cubre criterios de MDA-1.

| Criterio | Test | Casos borde dentro del test |
| :--- | :--- | :--- |
| MDA-1 R3, R6, R7 | `test_persistencia_entre_sesiones_mda1` en `tests/test_persistencia_sesiones.py` | Dos altas iguales con `ana.gomez@example.com`. Otra sesión del mismo archivo SQLite ve los dos ids, el cliente, `Abierto`, `asignacion` nula y SLA nulo |
| R1 | `test_r1_asignar_rechaza_persona_vacia` | Falta `asignacion`, `null`, `123`, `""` y `"   "`. El ticket sigue Abierto y sin persona. El mismo cuerpo sobre `no-existe-123` da `422` |
| R2 | `test_r2_asignar_rechaza_si_no_esta_abierto` | Ticket sembrado en En proceso, Derivado, Bloqueado y Cerrado. Sigue con la misma persona y el mismo estado. Nota: desde MDA-5, Derivado se acepta al asignar y ya no es un caso de este test (ver [specs/005-escalar](../005-escalar/spec.md), R7) |
| R3 | `test_r3_asignar_abierto_guarda_persona_y_pasa_a_en_proceso` | `"  Operador Ejemplo  "` se guarda como `Operador Ejemplo` y el estado pasa a En proceso. El resto del alta no cambia y el SLA sigue nulo |
| R4 | `test_r4_asignar_inexistente_devuelve_404` | Id desconocido y `no-existe-123`. No aparece un ticket nuevo |
| R5 | `test_r5_responder_rechaza_texto_vacio` | Falta `texto`, `null`, `123`, `""` y `"   "`. No se guarda ninguna respuesta. El mismo cuerpo sobre `no-existe-123` da `422` |
| R6 | `test_r6_responder_rechaza_si_no_esta_en_proceso` | Ticket de `ana.gomez@example.com` en Abierto, Derivado, Bloqueado y Cerrado (los tres últimos sembrados). Responde `409`, el estado queda igual y no hay respuestas |
| R7 | `test_r7_responder_en_proceso_guarda_texto_recortado` | `"  Revisamos el acceso.  "` se guarda recortado. El estado sigue En proceso y la asignación sigue `Operador Ejemplo` |
| R8 | `test_r8_responder_inexistente_devuelve_404` | Id desconocido y `no-existe-123`. No se guarda una respuesta |
| R9 | `test_r9_consultar_devuelve_respuestas_en_orden` | Dos respuestas en orden de alta, cada una solo con `texto`. Otro ticket En proceso, sin respuestas, devuelve `[]`. El alta y la asignación también devuelven `"respuestas": []` |
| R10 | `test_r10_listar_sin_filtros_conserva_orden_mda1` | Mezcla de Abierto y En proceso, varias prioridades. `GET /tickets` sin query conserva orden y campos de MDA-1, sin clave `respuestas` |
| R11 | `test_r11_listar_filtra_por_estado_prioridad_y_cliente` | Cada filtro solo, los tres juntos, espacios laterales en `cliente`, `estado` y `prioridad`, `Ana.Gomez@example.com` no coincide con `ana.gomez@example.com`, y un cliente sin tickets devuelve `[]`. El orden de MDA-1 se mantiene entre los que coinciden |
| R12 | `test_r12_listar_rechaza_filtro_fuera_de_catalogo` | Prioridad `alta`, `URGENTE` y `"   "`. Estado `en proceso`, `Resuelto` y `"   "`. Cliente `"   "`. El listado se rechaza |

## Lo que el spec no nombra

| Caso no especificado en el spec | Comportamiento por defecto adoptado | Test asociado | R<n> |
| :--- | :--- | :--- | :--- |
| Código HTTP al rechazar por estado | `409`. El ticket queda como estaba | `test_r2_asignar_rechaza_si_no_esta_abierto`, `test_r6_responder_rechaza_si_no_esta_en_proceso` | R2, R6 |
| Código HTTP al rechazar cuerpo vacío o tipo inválido | `422`, igual que el alta de MDA-1 | `test_r1_asignar_rechaza_persona_vacia`, `test_r5_responder_rechaza_texto_vacio` | R1, R5 |
| Cuerpo inválido sobre un id que no existe | `422` antes que `404`, porque la validación del cuerpo corre primero | `test_r1_asignar_rechaza_persona_vacia`, `test_r5_responder_rechaza_texto_vacio` | R1, R5 |
| Filtro presente y vacío tras recortar (`estado`, `prioridad` o `cliente` con `"   "`) | Se rechaza el listado con `422` | `test_r12_listar_rechaza_filtro_fuera_de_catalogo` | R12 |
| Estado del catálogo sin tickets (`estado=Cerrado`) | `200` y `[]` | `test_r11_listar_filtra_por_estado_prioridad_y_cliente` | R11 |
| Respuesta sobre un estado sembrado que no es Abierto ni En proceso | Desde la revisión de cierre lo fija el spec: R6 rechaza cualquier estado distinto de En proceso. `409` y no se guarda texto | `test_r6_responder_rechaza_si_no_esta_en_proceso` | R6 |
| Cuerpo con `autor` | Se ignora. La respuesta guardada solo tiene `texto` | `test_r7_responder_en_proceso_guarda_texto_recortado` | R7 |
| Alta (`POST /tickets`) y asignación, después de sumar `respuestas` al detalle | Devuelven `"respuestas": []` porque usan el mismo esquema de detalle. El listado no cambia | `test_r9_consultar_devuelve_respuestas_en_orden` | R9 |
| Cuerpo del `201` al responder | `{"texto": "..."}` con el texto recortado, mismo formato que cada respuesta en R9 | `test_r7_responder_en_proceso_guarda_texto_recortado` | R7 |
| `GET /tickets/{id}` de un ticket sin respuestas, después de sumar el campo | Incluye `"respuestas": []` | `test_r9_consultar_devuelve_respuestas_en_orden` y el test ya existente `test_r7_consultar_existente_devuelve_detalle` | R9 |

## Puntos detectados sobre el spec

1. **Persistencia.** `crear_ticket_en_bd` ya hace `commit`. El test nuevo abre otra sesión sobre el mismo SQLite. Si nace verde, el hueco era el test: no se cambia producción para forzarlo a rojo, y se anota en [tasks.md](tasks.md) con el motivo. En esa tarea se actualiza la fila de [plan.md de MDA-1](../001-tickets/plan.md) con el nombre real.
2. **Gate de trazabilidad.** `gates/trazabilidad.py` junta los `test_rN` de todo el repo en un solo conjunto, sin separar por fase. Como MDA-1 ya tiene `test_r1_` a `test_r9_`, los criterios R1–R9 de MDA-2 figuran cubiertos aunque falten sus tests: el gate solo controla de verdad R10–R12. No se cambia el gate en esta fase. En la verificación (T14) se controla a mano que existan los 12 tests nuevos. El test de persistencia no lleva prefijo `test_r<n>_` para no sumar otra coincidencia.
3. **Detalle de MDA-1.** `test_r7_consultar_existente_devuelve_detalle` compara el JSON entero. Cuando el detalle pase a incluir `respuestas`, ese assert suma `"respuestas": []`, y es el único cambio en ese test. El listado no cambia de forma, así que `test_r9_listar_incluye_campos_requeridos` sigue igual.
4. **R2 por la API.** En esta fase el único estado distinto de Abierto que la API puede producir es En proceso. Derivado, Bloqueado y Cerrado se siembran en la sesión del test para cubrir el criterio completo. Nota: desde MDA-5, Derivado se acepta al asignar y ya no es un caso del test (ver [specs/005-escalar](../005-escalar/spec.md), R7).
5. **R10.** Puede nacer verde, porque `GET /tickets` ya responde sin filtros. El test se escribe igual, antes de agregar los filtros, para dejar fija esa conducta. Si nace verde, se anota en [tasks.md](tasks.md) con el motivo.

## Validación

1. **Suite y gates.** Los mismos comandos del circuito de cada tarea:
   - `python -m pytest -q evals/tests gates/tests .cursor/hooks/tests .cursor/skills/cerrar-fase/tests`
   - `python -m pytest -q`
   - `python gates/trazabilidad.py`
   - `python evals/eval_spec.py`
2. **Control manual de trazabilidad.** Existen los 12 tests `test_r1_…` a `test_r12_…` de MDA-2 en `tests/` y `test_persistencia_entre_sesiones_mda1`.
3. **Humo.** Con la API y PostgreSQL ya definidos en Compose: crear un ticket de `ana.gomez@example.com`, asignarlo a `Operador Ejemplo`, registrar una respuesta, consultarlo y listar filtrando por cliente y estado.
4. **Constitución.** Datos sintéticos y sin secretos en el repo. La casilla de MDA-2 en el backlog no se marca en este plan.
