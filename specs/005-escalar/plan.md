# Plan de implementación · MDA-5 — Escalar de nivel (1, 2 y 3)

Basado en [constitution.md](../../constitution.md) y [specs/005-escalar/spec.md](spec.md).

## Enfoque

MDA-5 suma el nivel del ticket, una operación nueva para escalar y la posibilidad de asignar un ticket Derivado, sobre la API ya existente (FastAPI, SQLAlchemy, SQLite en tests, PostgreSQL en Compose). No se reabre el stack. Cada criterio R1–R11 tiene un test `test_r<n>_…` escrito y visto en rojo por la razón indicada en la tarea antes del código que lo pone verde.

Escalar y asignar cambian de estado con una actualización condicional en un solo paso, el patrón del cierre (MDA-3). Asignar pasa entero a ese patrón: así no se suma una carrera nueva con Derivado y MDA-6 puede reusar las mismas funciones.

## Decisiones por defecto

| Decisión | Por qué | Alternativa descartada | R<n> |
| :--- | :--- | :--- | :--- |
| Columna `nivel` (entero, no nula, default 1) | El alta queda en nivel 1 sin código extra, y los tickets sembrados en los tests con el modelo también | Calcular el nivel en el servicio del alta | R1 |
| `POST /tickets/{ticket_id}/escalamiento`, sin cuerpo. Responde `200` con el detalle | Mismo patrón que `/cierre`. Escalar no necesita datos | `PATCH /tickets/{id}` con `{"nivel": 2}`, que permitiría saltear o bajar niveles | R2–R6 |
| `404` con «El ticket consultado no existe.» (texto de MDA-1). `409` con «Solo se puede escalar un ticket en estado En proceso.» o «El ticket ya está en el nivel 3.» | Distingue no existe, estado y tope de nivel | Un solo mensaje de `409` | R2–R4 |
| Escalar en un solo UPDATE: `SET nivel = nivel + 1, estado = 'Derivado', asignacion = NULL WHERE id = :id AND estado = 'En proceso' AND nivel < 3`. Con 1 fila, commit y detalle. Con 0, relee: no existe → `404`; no está En proceso → `409` de estado; nivel 3 → `409` de nivel | Ninguna operación concurrente se mete entre la lectura y la escritura. `escalar_ticket_en_bd(db, ticket_id) -> int` queda para que MDA-6 la reuse | Leer, chequear y escribir | R3–R6 |
| El escalamiento no toca respuestas, vencimientos, `primera_respuesta_en`, título, categoría, prioridad, descripción, cliente ni `fecha_creacion` | Lo pide R6 | Aprovechar para recalcular el SLA (fuera de alcance) | R6 |
| **Asignar pasa entero al UPDATE condicional**: `SET asignacion = :persona, estado = 'En proceso' WHERE id = :id AND estado IN ('Abierto', 'Derivado')`. Con 0 filas, relee: `404` o `409` | Decisión del equipo (opción A). Resuelve la parte de asignar que anotaba MDA-8; en MDA-8 queda responder | Solo sumar Derivado al chequeo actual (la carrera de asignar seguiría, ahora también con Derivado) | R7 |
| El `409` de asignar pasa a «Solo se puede asignar un ticket en estado Abierto o Derivado.» | Refleja la regla nueva. El test de MDA-2 R2 busca «abierto» y «asignar», que siguen en el texto | Mantener el mensaje viejo, que ya no es cierto | R7 |
| Asignar un Derivado no cambia el nivel ni otros datos | Lo pide R7 | — | R7 |
| `nivel` en `TicketDetalleResponse` y en `TicketResumenResponse` | Decisión del spec: detalle y listado | Solo en el detalle | R8, R9 |
| Filtro opcional `nivel` en `GET /tickets`, recibido como texto y validado en el servicio como `estado`: se recorta, solo vale `1`, `2` o `3`; si no, `422` con el mismo formato de `FiltroInvalido`. Se combina con los otros filtros | Mismas reglas que los filtros de MDA-2 (R10 del spec). Tiparlo como entero haría que FastAPI rechace con otro formato y no recortaría espacios | `nivel: int` en la ruta | R10, R11 |
| `docker compose down -v` antes del humo | `create_all` no agrega `nivel` a una tabla existente. Los tickets anteriores quedan fuera de alcance. No se suman migraciones | Migración con Alembic | — |

## Trazabilidad

Un test por criterio, en `tests/test_escalar_tickets.py`. Los casos borde viajan dentro de ese test.

| Criterio | Test | Casos borde dentro del test |
| :--- | :--- | :--- |
| R1 | `test_r1_crear_asigna_nivel_1` | En base, `nivel` = 1 para un ticket de cada prioridad |
| R2 | `test_r2_escalar_inexistente_devuelve_404` | Id desconocido y `no-existe-123`. No aparece un ticket nuevo |
| R3 | `test_r3_escalar_rechaza_si_no_esta_en_proceso` | Abierto (por la API), Derivado, Bloqueado y Cerrado (sembrados). `409`; estado, nivel y asignación quedan igual |
| R4 | `test_r4_escalar_rechaza_en_nivel_3` | Ticket En proceso sembrado en nivel 3, asignado a `Operador Ejemplo`. `409`; sigue En proceso, en nivel 3 y con la misma asignación |
| R5 | `test_r5_escalar_sube_un_nivel` | 1 → 2 y, tras sembrarlo En proceso de nuevo, 2 → 3. El nivel se controla solo en la base: el detalle no trae `nivel` hasta T8. Se siembra en lugar de asignar porque asignar un Derivado entra recién en T7 |
| R6 | `test_r6_escalar_pasa_a_derivado_sin_asignacion_ni_otros_cambios` | Ticket con dos respuestas y `primera_respuesta_en`. Queda Derivado, sin asignación, con las respuestas en orden y los vencimientos, `primera_respuesta_en` y el alta iguales |
| R7 | `test_r7_asignar_derivado_pasa_a_en_proceso_sin_cambiar_nivel` | `"  Operador Ejemplo  "` se guarda recortado; estado En proceso. El nivel 2 sin cambios se controla solo en la base (el detalle no trae `nivel` hasta T8) |
| R8 | `test_r8_consultar_devuelve_nivel` | Detalle en nivel 1 y, tras escalar, en nivel 2. El alta, la asignación y el escalamiento también devuelven `nivel` |
| R9 | `test_r9_listar_devuelve_nivel` | Tickets en nivel 1 y 2: cada ítem trae su nivel; el orden de MDA-1 se mantiene |
| R10 | `test_r10_listar_filtra_por_nivel` | `nivel=2` solo, combinado con estado/prioridad/cliente, con espacios (`"  2  "`), y un nivel sin tickets (`[]`) |
| R11 | `test_r11_listar_rechaza_nivel_fuera_de_rango` | `0`, `4`, `abc`, `1.5` y `"   "`: `422` |

Además, sin prefijo `test_r<n>_`, en `tests/test_repository_tickets.py`: `test_escalamiento_condicional_no_pisa_otro_estado` (T5) y `test_asignacion_condicional_no_pisa_otro_estado` (T7). En T7 no se crea una función nueva: `asignar_ticket_en_bd` cambia de firma a `(db, ticket_id, asignacion) -> int` y el servicio `asignar_ticket` se adapta.

## Tests existentes que se modifican

Cada ajuste va en la misma tarea que el código que lo rompe.

| Test | Cambio | Tarea |
| :--- | :--- | :--- |
| `test_r2_asignar_rechaza_si_no_esta_abierto` (`tests/test_asignar_tickets.py`, MDA-2) | Se saca `"Derivado"` del parametrize. El resto del test no cambia | T7 (R7) |
| `test_r7_consultar_existente_devuelve_detalle` (`tests/test_consultar_tickets.py`, MDA-1) | Suma `"nivel": 1` al detalle esperado | T8 (R8) |
| `test_r9_listar_incluye_campos_requeridos` (`tests/test_listar_tickets.py`, MDA-1) | Suma `"nivel": 1` al ítem esperado | T9 (R9) |
| `test_r10_listar_sin_filtros_conserva_orden_mda1` (`tests/test_listar_tickets.py`, MDA-2) | Suma `"nivel": 1` a cada ítem esperado | T9 (R9) |

## Lo que el spec no nombra

| Caso no especificado en el spec | Comportamiento por defecto adoptado | Test asociado | R<n> |
| :--- | :--- | :--- | :--- |
| Cuerpo en el escalamiento | Se ignora | `test_r5_escalar_sube_un_nivel` | R5 |
| Ticket no En proceso y además en nivel 3 | Gana el `409` de estado | `test_r3_escalar_rechaza_si_no_esta_en_proceso` | R3 |
| Estado o nivel cambiado por otra operación entre el pedido y la escritura | El UPDATE condicional no cambia filas; se relee y se responde `409` | `test_escalamiento_condicional_no_pisa_otro_estado`, `test_asignacion_condicional_no_pisa_otro_estado` | R3–R7 |
| Asignar un Derivado con cuerpo inválido | `422`, igual que MDA-2 R1 | Cubierto por `test_r1_asignar_rechaza_persona_vacia` | — |

## Riesgos y puntos detectados

1. **Carrera escalar/responder.** Responder sigue leyendo y escribiendo en dos pasos: una respuesta puede quedar guardada en un ticket que se escaló en el medio. Igual que la carrera cerrar/responder, queda para MDA-8 (que ahora solo tiene responder).
2. **Backlog de MDA-8.** Al cerrar la fase hay que actualizar la nota de MDA-8: asignar ya usa el patrón condicional.
3. **Gate de trazabilidad.** Junta los `test_rN` de todo el repo: R1–R11 de MDA-5 figuran cubiertos aunque falten. En la verificación (T12) se controla a mano.
4. **Esquema en Compose.** `create_all` no agrega `nivel`: el humo arranca con `docker compose down -v`.
5. **Prueba con PostgreSQL pendiente** (primera tarea de MDA-8): UPDATE condicional de escalar y asignar.
6. **Replanning sin PR.** El commit `04db939` (replanning del backlog tras MDA-4) entró directo en `MDA-1-cierre-vero`, sin PR. Se nombra en el PR de MDA-5.
7. **Orden de las tareas.** Los rechazos (R2–R4) entran antes del camino feliz (R5–R6), y la versión mínima sin condición del UPDATE se usa para que los tests de repositorio nazcan en rojo, como en MDA-3.

## Validación

1. **Suite, lint y gates:**
   - `python -m pytest -q evals/tests gates/tests .cursor/hooks/tests .cursor/skills/cerrar-fase/tests`
   - `ruff check --select E,F,W --ignore E501 .`
   - `python -m pytest -q tests` (aplicación) y `python -m pytest -q` (total), por separado
   - `python gates/trazabilidad.py`
   - `python evals/eval_spec.py`
2. **Control manual de trazabilidad.** Existen los 11 tests `test_r1_…` a `test_r11_…` de MDA-5 en `tests/test_escalar_tickets.py`, uno por criterio, y los 4 tests existentes modificados son solo los de la tabla.
3. **Revisión.** Subagente `revisor` sobre `git diff MDA-1-cierre-vero...HEAD`.
4. **Humo (opcional).** Con Docker andando: `docker compose down -v && docker compose up --build`; crear un ticket de `ana.gomez@example.com`, asignarlo a `Operador Ejemplo`, escalarlo, asignarlo de nuevo, escalarlo a nivel 3 y listar con `nivel=3`. Si no se corre, se anota en el Registro de ejecución.
5. **Constitución.** Datos sintéticos y sin secretos en el repo. La casilla de MDA-5 en el backlog no se marca en este plan.
