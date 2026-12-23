# Tareas · MDA-5 — Escalar de nivel (1, 2 y 3)

Plan de trabajo en TDD estricto (*test → ver fallar → código*) derivado de [plan.md](plan.md), [spec.md](spec.md) y [constitution.md](../../constitution.md).

Las tareas marcadas con **[CRÍTICA]** forman parte de la ruta crítica para completar MDA-5. Una tarea por vez: el test de esa tarea se ve en rojo por la razón indicada antes de escribir el código que lo pone verde. No se adelanta código de tareas siguientes. Los tests existentes se modifican solo en la tarea y en la forma que indica la tabla de [plan.md](plan.md#tests-existentes-que-se-modifican).

---

## T1 [CRÍTICA] — Nivel 1 al crear

- **Criterios:** `R1`
- **Dependencias:** Ninguna
- **Ciclo TDD:**
  1. **Test:** `test_r1_crear_asigna_nivel_1` en `tests/test_escalar_tickets.py`. Crea un ticket de cada prioridad por la API; en base, `nivel` es 1.
  2. **Ver fallar:** Rojo correcto: el modelo no tiene `nivel`.
  3. **Código:** Columna `nivel` (entero, no nula, default 1).

## T2 [CRÍTICA] — Escalar un ticket que no existe

- **Criterios:** `R2`
- **Dependencias:** T1
- **Ciclo TDD:**
  1. **Test:** `test_r2_escalar_inexistente_devuelve_404`. `POST /tickets/{id}/escalamiento` para un UUID desconocido y para `no-existe-123`. Espera `404`, detalle con «no existe» y ningún ticket nuevo.
  2. **Ver fallar:** Rojo correcto: no existe la ruta (`404` genérico o `405`, sin el detalle de negocio).
  3. **Código:** Endpoint que busca el ticket y responde `404` con «El ticket consultado no existe.». Si existe, devuelve el detalle sin cambios (lo mínimo para esta tarea).

## T3 [CRÍTICA] — Rechazar si no está En proceso

- **Criterios:** `R3`
- **Dependencias:** T2
- **Ciclo TDD:**
  1. **Test:** `test_r3_escalar_rechaza_si_no_esta_en_proceso`. Parametrizado: Abierto (por la API), Derivado, Bloqueado y Cerrado (sembrados). Espera `409` con «En proceso» y «escalar» en el detalle; estado, nivel y asignación quedan igual.
  2. **Ver fallar:** Rojo correcto: responde `200`.
  3. **Código:** Si el estado no es En proceso, `409` sin escribir.

## T4 [CRÍTICA] — Rechazar en nivel 3

- **Criterios:** `R4`
- **Dependencias:** T3
- **Ciclo TDD:**
  1. **Test:** `test_r4_escalar_rechaza_en_nivel_3`. Ticket En proceso, asignado a `Operador Ejemplo`, con `nivel` sembrado en 3. Espera `409` con «nivel 3» en el detalle; sigue En proceso, en nivel 3 y con la misma asignación.
  2. **Ver fallar:** Rojo correcto: responde `200`.
  3. **Código:** Si el nivel es 3, `409` sin escribir.

## T5 [CRÍTICA] — Subir un nivel, con actualización condicional

- **Criterios:** `R5`
- **Dependencias:** T4
- **Ciclo TDD:**
  1. **Test:**
     - `test_r5_escalar_sube_un_nivel`. Ticket En proceso en nivel 1: escalar da `200` y nivel 2. Se siembra En proceso de nuevo y escalar da nivel 3. El nivel se controla solo en la base: `TicketDetalleResponse` no trae `nivel` hasta T8. Un cuerpo extra se ignora.
     - `test_escalamiento_condicional_no_pisa_otro_estado` en `tests/test_repository_tickets.py` (sin prefijo `test_r<n>_`). Ticket En proceso; otra sesión lo pasa a Bloqueado antes de escalar. La función de repositorio devuelve 0 filas y el ticket sigue Bloqueado y en nivel 1.
  2. **Ver fallar:** Antes de verlo fallar se escribe una versión mínima de `escalar_ticket_en_bd(db, ticket_id) -> int` que sube el nivel por `id`, sin condición de estado ni de nivel. Rojo correcto del test de repositorio: devuelve 1 y el nivel sube en un ticket Bloqueado. El test de R5 da rojo porque el endpoint todavía no escala.
  3. **Código:** Sumar `AND estado = 'En proceso' AND nivel < 3`. El endpoint usa esa función en lugar de los chequeos de T3 y T4: con 1 fila, commit y detalle; con 0, relee y responde `404`, `409` de estado o `409` de nivel.

## T6 [CRÍTICA] — Pasar a Derivado sin asignación ni otros cambios

- **Criterios:** `R6`
- **Dependencias:** T5
- **Ciclo TDD:**
  1. **Test:** `test_r6_escalar_pasa_a_derivado_sin_asignacion_ni_otros_cambios`. Ticket de `ana.gomez@example.com` asignado a `Operador Ejemplo`, con dos respuestas. Al escalar: estado Derivado, asignación nula, respuestas en orden, y vencimientos, `primera_respuesta_en` y datos del alta iguales (en la respuesta y en base).
  2. **Ver fallar:** Rojo correcto: el estado sigue En proceso y la asignación sigue `Operador Ejemplo`.
  3. **Código:** El UPDATE condicional de T5 suma `estado = 'Derivado'` y `asignacion = NULL`.

## T7 [CRÍTICA] — Asignar un ticket Derivado, con actualización condicional

- **Criterios:** `R7`
- **Dependencias:** T6
- **Ciclo TDD:**
  1. **Test:**
     - `test_r7_asignar_derivado_pasa_a_en_proceso_sin_cambiar_nivel`. Ticket escalado a nivel 2 (Derivado). Asignar `"  Operador Ejemplo  "` da `200`, asignación `Operador Ejemplo` y estado En proceso. El nivel 2 se controla solo en la base: el detalle no trae `nivel` hasta T8.
     - `test_asignacion_condicional_no_pisa_otro_estado` en `tests/test_repository_tickets.py` (sin prefijo). Ticket Abierto; otra sesión lo pasa a Bloqueado antes de asignar. La función de repositorio devuelve 0 filas y el ticket sigue Bloqueado y sin asignación.
     - En `test_r2_asignar_rechaza_si_no_esta_abierto` se saca `"Derivado"` del parametrize (tabla del plan).
  2. **Ver fallar:** Antes de verlo fallar se escribe la versión mínima: la función existente cambia de firma a `asignar_ticket_en_bd(db, ticket_id, asignacion) -> int`, hace un UPDATE por `id` sin condición de estado y devuelve las filas cambiadas; el servicio `asignar_ticket` se adapta a la firma nueva y mantiene por ahora su chequeo de estado. No se crea una función nueva. Rojo correcto del test de repositorio: devuelve 1 y asigna un ticket Bloqueado. El test de R7 da rojo porque el servicio todavía rechaza Derivado (`409`).
  3. **Código:** Sumar `AND estado IN ('Abierto', 'Derivado')` a `asignar_ticket_en_bd`. El servicio `asignar_ticket` deja de leer y chequear el estado: con 1 fila, commit y detalle; con 0, relee y responde `404` o `409`. Mensaje del `409`: «Solo se puede asignar un ticket en estado Abierto o Derivado.».

## T8 [CRÍTICA] — Consultar el nivel

- **Criterios:** `R8`
- **Dependencias:** T7
- **Ciclo TDD:**
  1. **Test:** `test_r8_consultar_devuelve_nivel`. `GET /tickets/{id}` trae `nivel: 1`; tras asignar y escalar, `nivel: 2`. Esta es la tarea que controla `nivel` en las respuestas del alta, la asignación y el escalamiento (en T1, T5 y T7 se controló solo en la base). Se suma `"nivel": 1` a `test_r7_consultar_existente_devuelve_detalle` (tabla del plan).
  2. **Ver fallar:** Rojo correcto: el detalle no trae `nivel`.
  3. **Código:** `nivel: int` en `TicketDetalleResponse`.

## T9 [CRÍTICA] — Nivel en el listado

- **Criterios:** `R9`
- **Dependencias:** T8
- **Ciclo TDD:**
  1. **Test:** `test_r9_listar_devuelve_nivel`. Tickets en nivel 1 y 2: cada ítem trae su nivel y el orden de MDA-1 se mantiene. Se suma `"nivel": 1` a `test_r9_listar_incluye_campos_requeridos` y a `test_r10_listar_sin_filtros_conserva_orden_mda1` (tabla del plan).
  2. **Ver fallar:** Rojo correcto: los ítems no traen `nivel`.
  3. **Código:** `nivel: int` en `TicketResumenResponse`.

## T10 [CRÍTICA] — Filtrar el listado por nivel

- **Criterios:** `R10`
- **Dependencias:** T9
- **Ciclo TDD:**
  1. **Test:** `test_r10_listar_filtra_por_nivel`. Parametrizado: `nivel=2` solo, combinado con estado, prioridad y cliente, con espacios (`"  2  "`), y `nivel=3` sin tickets (`[]`). El orden de MDA-1 se mantiene entre los que coinciden.
  2. **Ver fallar:** Rojo correcto: el filtro se ignora y vuelven todos los tickets.
  3. **Código:** Parámetro `nivel` (texto) en `GET /tickets`, recortado en el servicio y aplicado en el repositorio como entero.

## T11 [CRÍTICA] — Rechazar un nivel fuera de rango

- **Criterios:** `R11`
- **Dependencias:** T10
- **Ciclo TDD:**
  1. **Test:** `test_r11_listar_rechaza_nivel_fuera_de_rango`. Parametrizado: `0`, `4`, `abc`, `1.5` y `"   "`. Espera `422`.
  2. **Ver fallar:** Rojo esperado por caso, todos correctos porque falta la validación (confirmarlo en la copia): `0` y `4` → `200`; `"   "` → `200` (filtro ignorado); `abc` y `1.5` → error de conversión.
  3. **Código:** Validación en el servicio: solo `1`, `2` o `3`; si no, `FiltroInvalido`.

## T12 — Verificación de la fase

- **Criterios:** `R1`–`R11`
- **Dependencias:** T11
- **Ciclo TDD:**
  1. **Test:** Correr la validación completa:
     - `python -m pytest -q evals/tests gates/tests .cursor/hooks/tests .cursor/skills/cerrar-fase/tests`
     - `ruff check --select E,F,W --ignore E501 .`
     - `python -m pytest -q tests` (aplicación) y `python -m pytest -q` (total)
     - `python gates/trazabilidad.py`
     - `python evals/eval_spec.py`
  2. **Ver fallar:** Si algo falla, corregirlo en la tarea del criterio que corresponde. Controlar a mano que existan los 11 tests `test_r1_…` a `test_r11_…` de MDA-5 en `tests/test_escalar_tickets.py` y que los tests existentes modificados sean solo los 4 de la tabla del plan.
  3. **Código:** Sin comportamiento nuevo. Invocar el subagente `revisor` sobre `git diff MDA-1-cierre-vero...HEAD` y anotar sus hallazgos acá. El humo con Docker es opcional; si no se corre, se anota. La casilla de MDA-5 en el backlog queda sin marcar.

---

## Registro de ejecución

Se completa durante la implementación. Anotar acá cada test que nazca verde, con el motivo, y si la prueba de humo se corrió o no.

| Tarea | Test | Resultado del primer intento | Motivo |
| :--- | :--- | :--- | :--- |
| T1 | `test_r1_crear_asigna_nivel_1` | Rojo (`AttributeError: 'Ticket' object has no attribute 'nivel'`) | El modelo no tenía `nivel`. Con la columna (entero, no nula, default 1): ruff sin errores; aplicación 123 passed; total 220 passed. |
| T2 | `test_r2_escalar_inexistente_devuelve_404` (2 casos) | Rojo (`404` genérico «Not Found», sin «no existe») | No existía la ruta `/escalamiento`. Con el endpoint mínimo: ruff sin errores; aplicación 125 passed; total 222 passed. |
| T3 | `test_r3_escalar_rechaza_si_no_esta_en_proceso` (4 casos) | Rojo (`assert 200 == 409` en los 4) | El endpoint no miraba el estado. Con el chequeo: ruff sin errores; aplicación 129 passed; total 226 passed. |
| T4 | `test_r4_escalar_rechaza_en_nivel_3` | Rojo (`assert 200 == 409`) | El endpoint no miraba el nivel. Con el chequeo: ruff sin errores; aplicación 130 passed; total 227 passed. |
| T5 | `test_r5_escalar_sube_un_nivel` y `test_escalamiento_condicional_no_pisa_otro_estado` | Rojo (R5: `assert 1 == 2` en el nivel; repositorio: `assert 1 == 0` filas) | El endpoint no escalaba y la versión mínima no tenía condición. Con el UPDATE condicional: ruff sin errores; aplicación 132 passed; total 229 passed. |
| T6 | `test_r6_escalar_pasa_a_derivado_sin_asignacion_ni_otros_cambios` | Rojo (`assert 'En proceso' == 'Derivado'`) | El UPDATE solo subía el nivel. Con estado y asignación en el mismo UPDATE: ruff sin errores; aplicación 133 passed; total 230 passed. |
| T7 | `test_r7_asignar_derivado_pasa_a_en_proceso_sin_cambiar_nivel` y `test_asignacion_condicional_no_pisa_otro_estado` | Rojo (R7: `assert 409 == 200`; repositorio: `assert 1 == 0` filas) | El servicio rechazaba Derivado y la versión mínima no tenía condición. Se sacó `"Derivado"` del parametrize de MDA-2 R2 (un caso menos). Con el UPDATE condicional: ruff sin errores; aplicación 134 passed; total 231 passed. |
| T8 | `test_r8_consultar_devuelve_nivel` | Rojo (`assert None == 1`) | El detalle no traía `nivel`; `test_r7_consultar_existente_devuelve_detalle` dio rojo por lo mismo. Con el campo: ruff sin errores; aplicación 135 passed; total 232 passed. |
| T9 | `test_r9_listar_devuelve_nivel` | Rojo (cada ítem con `nivel` ausente: `None != 1`) | Los ítems no traían `nivel`; `test_r9_listar_incluye_campos_requeridos` y `test_r10_listar_sin_filtros_conserva_orden_mda1` dieron rojo por lo mismo. Con el campo: ruff sin errores; aplicación 136 passed; total 233 passed. |
| T10 | `test_r10_listar_filtra_por_nivel` (7 casos) | Rojo en los 7 (vuelven también los tickets de otro nivel) | El filtro `nivel` se ignoraba. Con el parámetro aplicado: ruff sin errores; aplicación 143 passed; total 240 passed. |
| T11 | `test_r11_listar_rechaza_nivel_fuera_de_rango` (5 casos) | Rojo en los 5 (`0`, `4` y espacios: `assert 200 == 422`; `abc` y `1.5`: `ValueError` de conversión) | Faltaba la validación. Con `FiltroInvalido` si no es 1, 2 ni 3: ruff sin errores; aplicación 148 passed; total 245 passed. |
| T12 | `test_escalar_no_informa_nivel_3_si_lo_asignan_antes_de_releer` | Rojo (`'nivel 3'` aparecía en el detalle) | Hallazgo 1 del revisor: con 0 filas se asumía el nivel 3 sin mirarlo. El servicio ahora mira el nivel antes de elegir el mensaje. |
| T12 | `test_asignar_rechazado_informa_abierto_o_derivado` | **Nació verde** | Hallazgo 3 del revisor: el mensaje ya era correcto desde T7 y faltaba el control. Se comprobó que detecta el error: con el mensaje viejo («…en estado Abierto.») el assert falla; después se restauró. |

### T12 · Verificación y revisión

Los comandos de validación dieron verde antes de la revisión (aplicación 148, total 245) y después de los ajustes (aplicación 150, total 247). Eval de los specs: 100/100. Control manual: están los 11 tests `test_r1_…` a `test_r11_…` y los tests existentes modificados son solo los 4 de la tabla del plan.

Prueba de humo con Docker: no se corrió.

Hallazgos del subagente `revisor` (base `MDA-1-cierre-vero`). Nada bloquea el merge. Se arreglaron cuatro:

1. Mensaje de «nivel 3» falso si otra persona asigna el ticket entre el UPDATE y la relectura. Corregido, con test.
2. El spec dejaba fuera de alcance la concurrencia de asignar, ya resuelta en T7. Ahora nombra solo responder.
3. Ningún test controlaba que el `409` de asignar nombrara Derivado. Sumado.
4. El README no avisaba que hay que recrear una base anterior a MDA-5. Sumado.

Temas de equipo y decisión tomada:

| Tema | Decisión |
| :--- | :--- |
| MDA-6 no puede escalar con `escalar_ticket_en_bd` un ticket con SLA vencido que no esté En proceso (Abierto o Derivado) o que esté en nivel 3 | Se define en el spec de MDA-6 |
| `escalar_ticket_en_bd` hace su propio commit, y MDA-6 tiene que marcar y escalar juntos | Se resuelve en el plan de MDA-6 |
| Carrera escalar/responder: una respuesta puede quedar en un ticket recién escalado | Se acepta hasta MDA-8, como dice el plan |
| El backlog de MDA-8 todavía nombra asignar | Se actualiza en el cierre de la fase, en un commit aparte |
| UPDATE condicionales sin probar en PostgreSQL | Quedan para MDA-8, salvo que el humo se corra antes del merge |
