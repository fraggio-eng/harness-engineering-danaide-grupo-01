# Plan de implementación · MDA-4 — SLA por prioridad

Basado en [constitution.md](../../constitution.md) y [specs/004-sla/spec.md](spec.md).

## Enfoque

MDA-4 calcula los dos vencimientos al crear el ticket y registra la fecha de la primera respuesta, sobre la API ya existente (FastAPI, SQLAlchemy, SQLite en tests, PostgreSQL en Compose). No se reabre el stack. Cada criterio R1–R5 tiene un test `test_r<n>_…` escrito y visto en rojo por la razón indicada en la tarea antes del código que lo pone verde.

Las tareas no siguen el orden del spec: R1, R2, R4, R5 y R3. La fecha de primera respuesta nace con R4, R5 necesita una versión previa sin condición para no nacer verde, y R3 la muestra al final.

## Decisiones por defecto

| Decisión | Por qué | Alternativa descartada | R<n> |
| :--- | :--- | :--- | :--- |
| Módulo `app/sla.py` con `PRIMERA_RESPUESTA = timedelta(minutes=10)`, `HORAS_RESOLUCION = {"Crítica": 24, "Alta": 48, "Media": 72, "Baja": 168}` y la función pura `calcular_vencimientos(ahora, prioridad)` | La regla vive en un solo lugar y MDA-6 la reusa | Calcular dentro del repositorio o con constantes repetidas | R1, R2 |
| `crear_ticket_en_bd` toma un solo `ahora = datetime.now(timezone.utc)` y lo usa para `fecha_creacion` y para los dos vencimientos | La diferencia da exactamente 10 minutos o N horas: el test compara por igualdad, sin márgenes | Dejar `fecha_creacion` al default de la columna y tomar otra hora para los vencimientos (difieren en microsegundos) | R1, R2 |
| El default de `fecha_creacion` en el modelo **se mantiene** | Hay tests que crean tickets directo con el modelo (los sembrados de MDA-3 y `test_r5_…` del repositorio) y lo necesitan | Quitar el default | R1, R2 |
| Las columnas de vencimiento siguen nulas por defecto en el modelo. El cálculo está en `crear_ticket_en_bd`, no en el modelo | El alta pasa siempre por ahí. Un `Ticket` creado a mano (sembrados de los tests) no necesita vencimientos | Calcular en un evento del modelo, que esconde la regla | R1, R2 |
| Helper `como_utc(dt)` en `app/fechas.py`: si la fecha no tiene zona, le pone UTC; si tiene, la convierte a UTC. Lo usan **solo los tests nuevos** de MDA-4 | SQLite devuelve las fechas sin zona y PostgreSQL con zona (riesgo heredado de MDA-3). Queda en `app/` para que MDA-6 lo use al comparar contra «ahora» | Copiar otro helper en cada archivo de test | R1–R4 |
| El helper `en_utc` de `tests/test_cerrar_tickets.py` (MDA-3) **no se toca** | Fuera de la lista de tests autorizados. La duplicación queda anotada como pendiente | Reemplazarlo por `como_utc` en esta fase | — |
| Columna nueva `primera_respuesta_en` (fecha y hora con zona, nula) | Es el dato que MDA-6 y MDA-7 necesitan para saber si la primera respuesta llegó a tiempo | Guardar la fecha de cada respuesta (choca con MDA-2 R9) | R4 |
| Al responder, la respuesta y `UPDATE tickets SET primera_respuesta_en=:ahora WHERE id=:id AND primera_respuesta_en IS NULL` van en una sola transacción | Patrón condicional de MDA-3: dos respuestas simultáneas no se pisan la fecha | Leer, chequear y escribir en Python | R4, R5 |
| El control de estado de responder no se toca | Es alcance de MDA-8 | Pasar responder entero al patrón condicional | — |
| `sla_primera_respuesta_vence_en`, `sla_resolucion_vence_en` y `primera_respuesta_en` salen solo en `TicketDetalleResponse`, con esos nombres. `TicketResumenResponse` no cambia | Decisión del spec: igual que `fecha_cierre`. MDA-2 R10 congela el listado | Sumarlos al listado | R3 |
| El formato de salida de las fechas no se normaliza (en SQLite sale sin zona, como `fecha_cierre`) | No cambia `fecha_creacion` ni `fecha_cierre` ni tests de otras fases | Forzar UTC en la salida de todas las fechas | R3 |
| Si la creación trae vencimientos o `primera_respuesta_en`, se ignoran | `TicketCreate` no tiene esos campos | Rechazar el alta con `422` | R1, R2 |

## Trazabilidad

Un test por criterio, en `tests/test_sla_tickets.py`. Los casos borde viajan dentro de ese test.

| Criterio | Test | Casos borde dentro del test |
| :--- | :--- | :--- |
| R1 | `test_r1_crear_calcula_vencimiento_primera_respuesta` | Las 4 prioridades. En base, vencimiento − `fecha_creacion` = 10 minutos exactos |
| R2 | `test_r2_crear_calcula_vencimiento_resolucion_por_prioridad` | Parametrizado: Crítica 24 h, Alta 48 h, Media 72 h, Baja 168 h, exactos desde `fecha_creacion` |
| R3 | `test_r3_consultar_devuelve_vencimientos_y_primera_respuesta` | Antes de responder: los dos vencimientos y `primera_respuesta_en: null`. Después: la fecha guardada. El alta y la asignación también traen las claves; el listado no |
| R4 | `test_r4_primera_respuesta_guarda_fecha_y_hora` | Fecha entre el «antes» y el «después», leída con `como_utc`. Asignar no deja fecha. Una respuesta rechazada (texto vacío, ticket Abierto, id inexistente) no deja fecha |
| R5 | `test_r5_respuesta_posterior_conserva_primera_respuesta` | `primera_respuesta_en` sembrada con una fecha fija del pasado; una respuesta nueva no la cambia |

## Tests existentes que se modifican

Cada ajuste va en la misma tarea que el código que lo rompe, para que se vea en rojo junto al test nuevo y la suite no quede rota entre commits. Los asserts de conservación dicen «no nula **y** igual a la del alta», para que no nazcan verdes con `None == None`.

| Test | T1 (R1) | T2 (R2) | T5 (R3) |
| :--- | :--- | :--- | :--- |
| `test_r4_crear_valido_asigna_valores_iniciales` (`tests/test_crear_tickets.py`) | Primera respuesta: `fecha_creacion` + 10 min | Resolución: `fecha_creacion` + 48 h (Alta) | — |
| `test_r4_crear_ignora_campos_de_sistema` (`tests/test_crear_tickets.py`) | Primera respuesta: distinta de la enviada e igual a `fecha_creacion` + 10 min | Resolución: distinta de la enviada e igual a `fecha_creacion` + 48 h | — |
| `test_r3_asignar_abierto_guarda_persona_y_pasa_a_en_proceso` (`tests/test_asignar_tickets.py`) | Primera respuesta: no nula e igual a la del alta | Resolución: no nula e igual a la del alta | — |
| `test_r4_cerrar_en_proceso_pasa_a_cerrado_sin_tocar_el_resto` (`tests/test_cerrar_tickets.py`) | Primera respuesta: no nula e igual a la de antes del cierre | Resolución: no nula e igual a la de antes del cierre | — |
| `test_persistencia_entre_sesiones_mda1` (`tests/test_persistencia_sesiones.py`) | Otra sesión ve `fecha_creacion` + 10 min | Otra sesión ve `fecha_creacion` + 72 h (Media) | — |
| `test_r5_ticket_nuevo_sin_vencimiento_sla` (`tests/test_repository_tickets.py`) | Se renombra a `test_r5_modelo_ticket_sin_vencimiento_por_defecto`, sin tocar los asserts: crea el ticket directo con el modelo y sigue sin vencimientos | — | — |
| `test_r7_consultar_existente_devuelve_detalle` (`tests/test_consultar_tickets.py`) | — | — | Suma las 3 claves al detalle esperado y nada más |

## Lo que el spec no nombra

| Caso no especificado en el spec | Comportamiento por defecto adoptado | Test asociado | R<n> |
| :--- | :--- | :--- | :--- |
| Vencimientos enviados al crear | Se ignoran y se calculan igual | `test_r4_crear_ignora_campos_de_sistema` | R1, R2 |
| Asignar o cerrar un ticket | Los vencimientos no cambian | `test_r3_asignar_…`, `test_r4_cerrar_…` | R1, R2 |
| Asignar sin responder | No deja `primera_respuesta_en` | `test_r4_primera_respuesta_guarda_fecha_y_hora` | R4 |
| Respuesta rechazada (`422`, `404`, `409`) | No deja `primera_respuesta_en` | `test_r4_primera_respuesta_guarda_fecha_y_hora` | R4 |
| Ticket creado directo con el modelo | Sin vencimientos (el cálculo está en el alta) | `test_r5_modelo_ticket_sin_vencimiento_por_defecto` | — |

## Riesgos y puntos detectados

1. **Carrera responder/cerrar.** El control de estado de responder sigue leyendo y escribiendo en dos pasos: una respuesta puede quedar guardada, con su `primera_respuesta_en`, en un ticket que se cerró en el medio. Es alcance de MDA-8.
2. **Gate de trazabilidad.** `gates/trazabilidad.py` junta los `test_rN` de todo el repo: R1–R5 de MDA-4 figuran cubiertos aunque falten. En la verificación (T6) se controla a mano.
3. **Zona horaria.** SQLite devuelve las fechas sin zona. Los tests nuevos leen con `como_utc`. La salida de la API no se normaliza.
4. **Helper duplicado (pendiente).** `en_utc` en `tests/test_cerrar_tickets.py` y `como_utc` en `app/fechas.py` hacen lo mismo. No se unifican en esta fase.
5. **Esquema en Compose.** `create_all` no agrega `primera_respuesta_en` a una tabla existente: el humo arranca con `docker compose down -v`. Los tickets anteriores quedan sin vencimientos (fuera de alcance). No se suman migraciones.
6. **Prueba con PostgreSQL pendiente**, como en MDA-3: UPDATE condicional, zona horaria de las fechas nuevas.

## Validación

1. **Suite, lint y gates:**
   - `python -m pytest -q evals/tests gates/tests .cursor/hooks/tests .cursor/skills/cerrar-fase/tests`
   - `ruff check --select E,F,W --ignore E501 .`
   - `python -m pytest -q tests` (aplicación) y `python -m pytest -q` (total), por separado
   - `python gates/trazabilidad.py`
   - `python evals/eval_spec.py`
2. **Control manual de trazabilidad.** Existen los 5 tests `test_r1_…` a `test_r5_…` de MDA-4 en `tests/test_sla_tickets.py`, uno por criterio.
3. **Revisión.** Subagente `revisor` sobre `git diff MDA-1-cierre-vero...HEAD`.
4. **Humo (opcional).** Con Docker andando: `docker compose down -v && docker compose up --build`; crear un ticket de `ana.gomez@example.com`, ver los vencimientos en el detalle, asignarlo a `Operador Ejemplo`, responderlo y ver `primera_respuesta_en`. Si no se corre, se anota en el Registro de ejecución.
5. **Constitución.** Datos sintéticos y sin secretos en el repo. La casilla de MDA-4 en el backlog no se marca en este plan.
