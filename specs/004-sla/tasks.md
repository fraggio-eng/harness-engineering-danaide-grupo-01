# Tareas · MDA-4 — SLA por prioridad

Plan de trabajo en TDD estricto (*test → ver fallar → código*) derivado de [plan.md](plan.md), [spec.md](spec.md) y [constitution.md](../../constitution.md).

Las tareas marcadas con **[CRÍTICA]** forman parte de la ruta crítica para completar MDA-4. Una tarea por vez: el test de esa tarea se ve en rojo por la razón indicada antes de escribir el código que lo pone verde. No se adelanta código de tareas siguientes. Los tests existentes se modifican solo en la tarea y en la forma que indica la tabla de [plan.md](plan.md#tests-existentes-que-se-modifican).

---

## T1 [CRÍTICA] — Vencimiento de primera respuesta

- **Criterios:** `R1`
- **Dependencias:** Ninguna
- **Ciclo TDD:**
  1. **Test:**
     - `test_r1_crear_calcula_vencimiento_primera_respuesta` en `tests/test_sla_tickets.py`. Crea un ticket de cada prioridad. En base, `sla_primera_respuesta_vence_en − fecha_creacion` es exactamente 10 minutos (ambas leídas con `como_utc`).
     - Líneas de primera respuesta de `test_r4_crear_valido_asigna_valores_iniciales`, `test_r4_crear_ignora_campos_de_sistema`, `test_r3_asignar_abierto_guarda_persona_y_pasa_a_en_proceso`, `test_r4_cerrar_en_proceso_pasa_a_cerrado_sin_tocar_el_resto` y `test_persistencia_entre_sesiones_mda1`, según la tabla del plan.
     - Renombre de `test_r5_ticket_nuevo_sin_vencimiento_sla` a `test_r5_modelo_ticket_sin_vencimiento_por_defecto`, sin tocar los asserts.
  2. **Ver fallar:** Rojo correcto: el vencimiento de primera respuesta queda nulo (en el test nuevo, además, falta `app.fechas`). El test renombrado sigue verde.
  3. **Código:** `app/fechas.py` con `como_utc`. `app/sla.py` con `PRIMERA_RESPUESTA` y `calcular_vencimientos` (solo primera respuesta). `crear_ticket_en_bd` toma un `ahora` único para `fecha_creacion` y el vencimiento. El default de `fecha_creacion` en el modelo se mantiene.

## T2 [CRÍTICA] — Vencimiento de resolución por prioridad

- **Criterios:** `R2`
- **Dependencias:** T1
- **Ciclo TDD:**
  1. **Test:**
     - `test_r2_crear_calcula_vencimiento_resolucion_por_prioridad`, parametrizado: Crítica 24 h, Alta 48 h, Media 72 h, Baja 168 h, exactos desde `fecha_creacion`.
     - Líneas de resolución de los mismos 5 tests de T1, según la tabla del plan.
  2. **Ver fallar:** Rojo correcto: el vencimiento de resolución queda nulo.
  3. **Código:** `HORAS_RESOLUCION` en `app/sla.py`; `calcular_vencimientos` devuelve los dos y `crear_ticket_en_bd` guarda los dos.

## T3 [CRÍTICA] — Guardar la fecha de la primera respuesta

- **Criterios:** `R4`
- **Dependencias:** T2
- **Ciclo TDD:**
  1. **Test:** `test_r4_primera_respuesta_guarda_fecha_y_hora`. Ticket de `ana.gomez@example.com` asignado a `Operador Ejemplo`: después de asignar, `primera_respuesta_en` es nula. Respuestas rechazadas (texto vacío, ticket Abierto, id inexistente) no dejan fecha. Toma la hora UTC antes y después de una respuesta válida: en base, `primera_respuesta_en` cae entre las dos (leída con `como_utc`).
  2. **Ver fallar:** Rojo correcto: el modelo no tiene `primera_respuesta_en`.
  3. **Código:** Columna `primera_respuesta_en` (nula, con zona). Función de repositorio que, en la misma transacción que la respuesta, hace un UPDATE de `primera_respuesta_en` por `id`. **Versión mínima, sin la condición `IS NULL`**, para que R5 no nazca verde. El control de estado de responder no se toca.

## T4 [CRÍTICA] — Conservar la fecha de la primera respuesta

- **Criterios:** `R5`
- **Dependencias:** T3
- **Ciclo TDD:**
  1. **Test:** `test_r5_respuesta_posterior_conserva_primera_respuesta`. Ticket En proceso con `primera_respuesta_en` sembrada en la sesión con una fecha fija del pasado. Una respuesta nueva se guarda (`201`) y la fecha no cambia.
  2. **Ver fallar:** Rojo correcto: la versión mínima de T3 pisa la fecha.
  3. **Código:** Sumar `AND primera_respuesta_en IS NULL` al UPDATE. R4 sigue verde.

## T5 [CRÍTICA] — Consultar vencimientos y primera respuesta

- **Criterios:** `R3`
- **Dependencias:** T4
- **Ciclo TDD:**
  1. **Test:** `test_r3_consultar_devuelve_vencimientos_y_primera_respuesta`. Antes de responder, `GET /tickets/{id}` trae los dos vencimientos (iguales a los de la base) y `primera_respuesta_en: null`. Después de responder, trae la fecha guardada. El alta y la asignación también traen las 3 claves. El listado no las trae.
  2. **Ver fallar:** Rojo correcto: el detalle no trae las claves.
  3. **Código:** Los 3 campos en `TicketDetalleResponse`, no en `TicketResumenResponse`. Único cambio en tests existentes: sumar las 3 claves al detalle esperado de `test_r7_consultar_existente_devuelve_detalle`.

## T6 — Verificación de la fase

- **Criterios:** `R1`–`R5`
- **Dependencias:** T5
- **Ciclo TDD:**
  1. **Test:** Correr la validación completa:
     - `python -m pytest -q evals/tests gates/tests .cursor/hooks/tests .cursor/skills/cerrar-fase/tests`
     - `ruff check --select E,F,W --ignore E501 .`
     - `python -m pytest -q tests` (aplicación) y `python -m pytest -q` (total)
     - `python gates/trazabilidad.py`
     - `python evals/eval_spec.py`
  2. **Ver fallar:** Si algo falla, corregirlo en la tarea del criterio que corresponde. Controlar a mano que existan los 5 tests `test_r1_…` a `test_r5_…` de MDA-4 en `tests/test_sla_tickets.py` (el gate no separa por fase).
  3. **Código:** Sin comportamiento nuevo. Invocar el subagente `revisor` sobre `git diff MDA-1-cierre-vero...HEAD` y anotar sus hallazgos acá. El humo con Docker es opcional; si no se corre, se anota. La casilla de MDA-4 en el backlog queda sin marcar.

---

## Registro de ejecución

Se completa durante la implementación. Anotar acá cada test que nazca verde, con el motivo, y si la prueba de humo se corrió o no.

| Tarea | Test | Resultado del primer intento | Motivo |
| :--- | :--- | :--- | :--- |
| T1 | `test_r1_crear_calcula_vencimiento_primera_respuesta` | Rojo (`ModuleNotFoundError: app.fechas`) | Previsto en la tarea. Con solo `app/fechas.py` en una copia, el rojo es `assert None is not None` sobre el vencimiento: falla por la razón de fondo. |
| T1 | `test_r4_crear_valido_…`, `test_r4_crear_ignora_…`, `test_persistencia_entre_sesiones_mda1` (línea de primera respuesta) | Rojo (`assert None == fecha_creacion + 10 min`) | El vencimiento quedaba nulo. Comparan sin `como_utc`: las dos fechas vuelven de la base con el mismo tipo. |
| T1 | `test_r3_asignar_…`, `test_r4_cerrar_…` (línea de primera respuesta) | Rojo (`assert None is not None`) | Nulo desde el alta. El assert «no nula y sin cambios» evita que nazca verde con `None == None`. |
| T1 | `test_r5_modelo_ticket_sin_vencimiento_por_defecto` (renombrado) | Verde | Previsto: solo cambió el nombre. Crea el ticket directo con el modelo, sin pasar por el alta. |
| T1 | Suites | Verde | ruff sin errores; aplicación 115 passed; total 212 passed; harness 97 passed. |
| T2 | `test_r2_crear_calcula_vencimiento_resolucion_por_prioridad` (4 prioridades) | Rojo (`assert None is not None` en cada caso) | El vencimiento de resolución quedaba nulo. |
| T2 | `test_r4_crear_valido_…`, `test_r4_crear_ignora_…` (48 h), `test_persistencia_entre_sesiones_mda1` (72 h), línea de resolución | Rojo (`assert None == fecha_creacion + N h`) | Resolución nula. |
| T2 | `test_r3_asignar_…`, `test_r4_cerrar_…` (línea de resolución) | Rojo (`assert None is not None`) | Nula desde el alta. |
| T2 | Suites | Verde | ruff sin errores; aplicación 119 passed; total 216 passed. |
| T3 | `test_r4_primera_respuesta_guarda_fecha_y_hora` | Rojo (`AttributeError: 'Ticket' object has no attribute 'primera_respuesta_en'`) | Previsto en la tarea: faltaba la columna. Rojo de fondo, comprobado en una copia con solo la columna (sin el UPDATE): falla en `assert guardada is not None` (`assert None is not None`). Los controles previos (409 con el ticket Abierto, asignar, 422 y 404) pasan con la fecha nula. |
| T3 | Suites | Verde | ruff sin errores; aplicación 120 passed (los 12 de responder de MDA-2 en verde); total 217 passed. El UPDATE es la versión mínima, sin `IS NULL`; el control de estado de responder no cambió. |
| T4 | `test_r5_respuesta_posterior_conserva_primera_respuesta` | Rojo (la fecha sembrada `2026-01-05 09:30 UTC` pasa a la hora de la respuesta nueva) | La versión mínima de T3 pisaba la fecha. La respuesta se guardó (`201`); falló solo el assert de la fecha. Con `AND primera_respuesta_en IS NULL`, R4 siguió en verde. |
| T4 | Suites | Verde | ruff sin errores; aplicación 121 passed (los 12 de responder de MDA-2 en verde); total 218 passed. |
| T5 | `test_r3_consultar_devuelve_vencimientos_y_primera_respuesta` | Rojo (`assert 'sla_primera_respuesta_vence_en' in {...}` sobre el alta) | El esquema de detalle no tenía las claves. |
| T5 | `test_r7_consultar_existente_devuelve_detalle` (3 claves sumadas) | Rojo (`KeyError: 'sla_primera_respuesta_vence_en'`) | El rojo fue un `KeyError` al armar el valor esperado con `creado[...]`, antes de comparar el detalle: misma causa que R3 (el alta usa el mismo esquema de detalle, sin las claves). Único cambio en el test: las 3 claves. |
| T5 | Listado y formato de fechas | — | Comparado en una copia antes y después de T5: el listado mantiene las mismas 7 claves y `fecha_creacion` y `fecha_cierre` conservan el formato (ISO sin zona en SQLite). |
| T5 | Suites | Verde | ruff sin errores; aplicación 122 passed; total 219 passed. |
| T6 | Validación completa | Verde | Harness 97 passed; ruff sin errores; aplicación 122 passed; total 219 passed; trazabilidad en verde (MDA-4 sin tachar, con test R1–R5); eval de los 4 specs en 100. |
| T6 | Control manual | — | Un test nuevo por criterio en `tests/test_sla_tickets.py`: `test_r1_…`, `test_r2_…` (4 prioridades), `test_r3_…`, `test_r4_…`, `test_r5_…`. Tests existentes modificados: los 7 de la tabla del plan y ninguno más (`test_r4_crear_valido_…`, `test_r4_crear_ignora_…`, `test_r3_asignar_…`, `test_r4_cerrar_…`, `test_persistencia_entre_sesiones_mda1`, el renombre de `test_r5_modelo_ticket_sin_vencimiento_por_defecto` y las 3 claves de `test_r7_consultar_existente_devuelve_detalle`). Datos inventados: mails solo de `example.com` (`ana.gomez@`, `luis.perez@`) y persona `Operador Ejemplo`. Ningún test nació verde fuera de lo previsto. |
| T6 | Prueba de humo con Docker | No corrida | Opcional: queda a cargo de una persona del equipo con Docker andando (`docker compose down -v && docker compose up --build`, flujo del punto 4 de la validación del plan). |
| T6 | Subagente `revisor` (base `MDA-1-cierre-vero`) | Sin bloqueantes | Conviene arreglar: R5 de MDA-1 sigue con el criterio original más la nota; `test_r5_modelo_…` cuenta para el gate un R5 que ya no se cumple por la API; `test_r4_crear_ignora_…` no compara explícitamente contra el valor enviado; faltaban estas filas de T6. Para decidir: migración de `primera_respuesta_en`, carrera responder/cerrar (MDA-8), prueba con PostgreSQL, unificar `como_utc`/`en_utc`, formato de zona horaria en la salida. Pendientes de decisión del equipo; no se cambió código. |
| Revisión | `test_r4_crear_ignora_campos_de_sistema` (assert nuevo: los dos vencimientos guardados son distintos de los enviados) | Verde | Nació verde, como se esperaba: refuerza un test sobre código que ya ignoraba los valores enviados. En una copia se comprobó que falla si el alta guarda los vencimientos enviados (`assert datetime(2026, 12, 1, 0, 0) != datetime(2026, 12, 1, 0, 0)`). No usa `como_utc`: compara la hora UTC sin zona. |
| Revisión | Nota del R5 de MDA-1 | — | Reescrita la nota (no el criterio EARS): la parte «sin vencimiento de SLA» queda reemplazada por R1 y R2 de este spec; el resto sigue vigente. Eval de 001 en 100. |
| Revisión | `test_r5_modelo_ticket_sin_vencimiento_por_defecto` y el gate | — | No se toca (decisión del equipo): el gate sigue contando el R5 de MDA-1 con un test del default del modelo. Se explica en el PR. |
| Pendiente | Helper de zona horaria duplicado | — | `en_utc` (`tests/test_cerrar_tickets.py`, MDA-3) y `como_utc` (`app/fechas.py`) hacen lo mismo. No se unifican en esta fase. |
