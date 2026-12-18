# Tareas · MDA-3 — Cerrar tickets

Plan de trabajo en TDD estricto (*test → ver fallar → código*) derivado de [plan.md](plan.md), [spec.md](spec.md) y [constitution.md](../../constitution.md).

Las tareas marcadas con **[CRÍTICA]** forman parte de la ruta crítica para completar MDA-3. Una tarea por vez: el test de esa tarea se ve en rojo por la razón indicada antes de escribir el código que lo pone verde. No se adelanta código de tareas siguientes.

---

## T1 [CRÍTICA] — Cerrar un ticket que no existe

- **Criterios:** `R1`
- **Dependencias:** Ninguna
- **Ciclo TDD:**
  1. **Test:** `test_r1_cerrar_inexistente_devuelve_404` en `tests/test_cerrar_tickets.py`. `POST /tickets/{id}/cierre` para un UUID desconocido y para `no-existe-123`. Espera `404`, detalle que contenga «no existe», y ningún ticket nuevo.
  2. **Ver fallar:** Rojo correcto: no existe la ruta (`404` o `405` sin el detalle de negocio).
  3. **Código:** Endpoint `POST /tickets/{ticket_id}/cierre` que busca el ticket y responde `404` con «El ticket consultado no existe.» si no está. Si existe, devuelve el detalle sin cambios (lo mínimo para esta tarea).

## T2 [CRÍTICA] — Rechazar el cierre de un ticket ya Cerrado

- **Criterios:** `R2`
- **Dependencias:** T1
- **Ciclo TDD:**
  1. **Test:** `test_r2_cerrar_rechaza_si_ya_esta_cerrado`. Ticket de `ana.gomez@example.com` sembrado en la sesión como Cerrado, con `fecha_cierre` y cliente `Cliente anónimo`. Espera `409`. Estado, fecha y cliente quedan como estaban.
  2. **Ver fallar:** Rojo correcto: responde `200`.
  3. **Código:** Columna `fecha_cierre` (nula) en el modelo, porque el test la siembra. Si el estado es Cerrado, responder `409` sin escribir.

## T3 [CRÍTICA] — Rechazar el cierre si el ticket no está En proceso

- **Criterios:** `R3`
- **Dependencias:** T2
- **Ciclo TDD:**
  1. **Test:** `test_r3_cerrar_rechaza_si_no_esta_en_proceso`. Parametrizado: Abierto (por la API), Derivado y Bloqueado (sembrados). Espera `409`; estado y cliente `ana.gomez@example.com` quedan igual y `fecha_cierre` sigue nula.
  2. **Ver fallar:** Rojo correcto: Abierto, Derivado y Bloqueado responden `200`.
  3. **Código:** Si el estado no es En proceso, responder `409` sin escribir.

## T4 [CRÍTICA] — Cerrar un ticket En proceso, con actualización condicional

- **Criterios:** `R4`
- **Dependencias:** T3
- **Ciclo TDD:**
  1. **Test:**
     - `test_r4_cerrar_en_proceso_pasa_a_cerrado_sin_tocar_el_resto`. Ticket asignado a `Operador Ejemplo` y con dos respuestas. Espera `200`, estado Cerrado, la misma asignación, las respuestas en orden y el resto del alta igual, salvo el cliente. Un cuerpo extra se ignora.
     - `test_cierre_condicional_no_pisa_otro_estado` en `tests/test_repository_tickets.py` (sin prefijo `test_r<n>_`). Ticket En proceso; otra sesión lo pasa a Bloqueado antes del cierre. Llama a la función de repositorio del cierre y espera 0 filas cambiadas y el ticket en Bloqueado.
  2. **Ver fallar:** El test del repositorio tiene que fallar por la comprobación del estado, no porque falte la función. Por eso, antes de verlo fallar, se escribe una versión mínima de `cerrar_ticket_en_bd(db, ticket_id) -> int` que actualiza por `id` sin condición de estado y devuelve las filas cambiadas. Rojo correcto: devuelve 1 y el ticket queda Cerrado en lugar de Bloqueado. El test de R4 da rojo porque el endpoint todavía no cierra: el estado sigue En proceso.
  3. **Código:** Sumar `AND estado = 'En proceso'` a la actualización. El endpoint usa esa función en lugar del chequeo de T2 y T3. Con 1 fila, commit y detalle. Con 0, relee: `404` si no existe, `409` si existe.

## T5 [CRÍTICA] — Anonimizar el cliente al cerrar

- **Criterios:** `R7`
- **Dependencias:** T4
- **Ciclo TDD:**
  1. **Test:** `test_r7_cerrar_reemplaza_cliente_por_valor_anonimo`. Dos tickets En proceso, de `ana.gomez@example.com` y `luis.perez@example.com`. Al cerrarlos, el cliente es `Cliente anónimo` en la respuesta y en base, para los dos. `GET /tickets?cliente=ana.gomez@example.com` devuelve `[]`.
  2. **Ver fallar:** Rojo correcto: el cliente sigue siendo el original.
  3. **Código:** Constante `CLIENTE_ANONIMO = "Cliente anónimo"`, que entra en la misma actualización condicional.

## T6 [CRÍTICA] — Guardar la fecha y hora del cierre

- **Criterios:** `R5`
- **Dependencias:** T5
- **Ciclo TDD:**
  1. **Test:** `test_r5_cerrar_guarda_fecha_y_hora`. Toma la hora UTC antes y después del cierre. En base, `fecha_cierre` no es nula y cae entre las dos. SQLite no guarda la zona horaria: si el valor vuelve sin zona, se lee como UTC. El código la fija con zona (UTC).
  2. **Ver fallar:** Rojo correcto: `fecha_cierre` queda nula.
  3. **Código:** La actualización condicional fija `fecha_cierre = datetime.now(timezone.utc)`.

## T7 [CRÍTICA] — Consultar la fecha de cierre

- **Criterios:** `R6`
- **Dependencias:** T6
- **Ciclo TDD:**
  1. **Test:** `test_r6_consultar_devuelve_fecha_cierre_o_nula`. Ticket cerrado: `GET /tickets/{id}` trae `fecha_cierre`. Tickets Abierto y En proceso: `null`. El alta y la asignación también devuelven `"fecha_cierre": null`. El listado no trae la clave.
  2. **Ver fallar:** Rojo correcto: el detalle no trae `fecha_cierre`.
  3. **Código:** `fecha_cierre: datetime | None` en `TicketDetalleResponse`, no en `TicketResumenResponse`. El único cambio autorizado en tests existentes es sumar `"fecha_cierre": None` donde se compara el detalle completo. Antes de tocarlos, listar cuáles son (MDA-1 y MDA-2) y esperar el OK. Hoy es solo `test_r7_consultar_existente_devuelve_detalle` en `tests/test_consultar_tickets.py`.

## T8 — Verificación de la fase

- **Criterios:** `R1`–`R7`
- **Dependencias:** T7
- **Ciclo TDD:**
  1. **Test:** Correr la validación completa del circuito:
     - `python -m pytest -q evals/tests gates/tests .cursor/hooks/tests .cursor/skills/cerrar-fase/tests`
     - `ruff check --select E,F,W --ignore E501 .`
     - `python -m pytest -q`
     - `python gates/trazabilidad.py`
     - `python evals/eval_spec.py`
  2. **Ver fallar:** Si algo falla, corregirlo en la tarea del criterio que corresponde. Además, controlar a mano que existan los 7 tests `test_r1_…` a `test_r7_…` de MDA-3 en `tests/test_cerrar_tickets.py`, uno por criterio: el gate no separa por fase y no alcanza para probarlo (ver punto 2 de [plan.md](plan.md#riesgos-y-puntos-detectados)).
  3. **Código:** Sin comportamiento nuevo. La prueba de humo con Docker (punto 3 de la validación del plan) es opcional: la corre una persona del equipo solo si tiene Docker andando. Si no se hace, se anota en el Registro de ejecución y no frena el cierre. La casilla de MDA-3 en el backlog queda sin marcar. Datos de los tests limitados a valores inventados (`ana.gomez@example.com`, `luis.perez@example.com`, `Operador Ejemplo`).

---

## Registro de ejecución

Se completa durante la implementación. Anotar acá cada test que nazca verde, con el motivo, y si la prueba de humo se corrió o no.

| Tarea | Test | Resultado del primer intento | Motivo |
| :--- | :--- | :--- | :--- |
| T1 | `test_r1_cerrar_inexistente_devuelve_404` | Rojo (`'no existe' in 'not found'`) | La ruta no existía: FastAPI devolvía su `404` genérico. |
| T2 | `test_r2_cerrar_rechaza_si_ya_esta_cerrado` | Rojo (`200 == 409`) | El endpoint de T1 devolvía el ticket sin chequear el estado. |
| T3 | `test_r3_cerrar_rechaza_si_no_esta_en_proceso` | Rojo (`200 == 409` en Abierto, Derivado y Bloqueado) | T2 solo rechazaba Cerrado. |
| T4 | `test_r4_cerrar_en_proceso_pasa_a_cerrado_sin_tocar_el_resto` | Rojo (`'En proceso' == 'Cerrado'`) | El endpoint todavía no cerraba. |
| T4 | `test_cierre_condicional_no_pisa_otro_estado` | Rojo (`1 == 0`) | Con la versión mínima de `cerrar_ticket_en_bd` (UPDATE por `id`, sin condición de estado) se pisaba a Cerrado un ticket que otra sesión había pasado a Bloqueado. Falló por la comprobación del estado, no por falta de la función. Con el UPDATE condicional, R1–R3 siguieron en verde. |
| T5 | `test_r7_cerrar_reemplaza_cliente_por_valor_anonimo` | Rojo (cliente `ana.gomez@example.com`) | El UPDATE todavía no anonimizaba. |
| T6 | `test_r5_cerrar_guarda_fecha_y_hora` | Rojo (`fecha_cierre` nula) | Desvío aceptado: SQLite no guarda la zona horaria (el valor vuelve sin `tzinfo`), así que el test no la comprueba. Si vuelve sin zona se lee como UTC y se compara entre el «antes» y el «después». El código fija la fecha con zona (`datetime.now(timezone.utc)`); en PostgreSQL vuelve con zona. |
| T7 | `test_r6_consultar_devuelve_fecha_cierre_o_nula` | Rojo (el detalle no trae `fecha_cierre`) | El esquema de detalle no tenía el campo. El test no exige zona horaria (ver T6). Al sumar el campo, `test_r7_consultar_existente_devuelve_detalle` (MDA-1) sumó `"fecha_cierre": None` al detalle esperado: único cambio autorizado en tests existentes. |
| T8 | Validación completa | Verde | Harness 97 passed; ruff sin errores; aplicación 114 passed; total 211 passed; trazabilidad y eval (3 specs en 100) en verde. Control manual: un `test_r1_` a `test_r7_` por criterio en `tests/test_cerrar_tickets.py`, más `test_cierre_condicional_no_pisa_otro_estado`; datos inventados (`@example.com`). Ningún test nació verde. |
| T8 | Prueba de humo con Docker | No corrida | Opcional: queda a cargo de una persona del equipo con Docker andando (`docker compose down -v && docker compose up --build`, flujo del punto 3 de la validación del plan). No frena el cierre. |
| Revisión | `test_r2_cerrar_rechaza_si_ya_esta_cerrado`, `test_r4_cerrar_en_proceso_pasa_a_cerrado_sin_tocar_el_resto`, `test_r6_consultar_devuelve_fecha_cierre_o_nula` (asserts nuevos) | Verde | Nacieron verdes porque refuerzan tests existentes sobre código que ya cumplía. R2 compara también asignación y respuestas antes y después; R4 comprueba en la base título, categoría, prioridad, descripción y `fecha_creacion`; R6 compara la fecha devuelta con la guardada en la base (sin exigir zona). En una copia se comprobó que cada assert nuevo falla si se rompe ese dato (8 mutaciones, todas en rojo en el assert nuevo). No se modificó `app/`. |
| Revisión | Valor anónimo en los tests | — | Los tests usan `"Cliente anónimo"` literal a propósito, en lugar de importar `CLIENTE_ANONIMO`: si alguien cambia el valor, los tests lo detectan. |
| Revisión | Camino «0 filas → releer → `409`» | — | No se suma un test de endpoint con el estado cambiado en el medio: desde T4 ese camino lo recorre `test_r3_cerrar_rechaza_si_no_esta_en_proceso` (anotado en plan.md). |
| Pendiente | Prueba con PostgreSQL | No corrida | Decidido dejarla para después, fuera de esta fase: probar con Docker y PostgreSQL el UPDATE condicional, la zona horaria de `fecha_cierre` y que `create_all` necesita `docker compose down -v` sobre un volumen de MDA-2. |
