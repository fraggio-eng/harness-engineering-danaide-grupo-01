# Tareas · MDA-2 — Asignar y responder tickets

Plan de trabajo en TDD estricto (*test → ver fallar → código*) derivado de [plan.md](plan.md), [spec.md](spec.md) y [constitution.md](../../constitution.md).

Las tareas marcadas con **[CRÍTICA]** forman parte de la ruta crítica para completar MDA-2. Una tarea por vez: el test de esa tarea se ve en rojo por la razón indicada antes de escribir el código que lo pone verde.

---

## T1 [CRÍTICA] — Persistencia entre sesiones de base de datos

- **Criterios:** MDA-1 `R3`, `R6`, `R7` (pendiente heredado; no es un criterio de MDA-2)
- **Dependencias:** Ninguna
- **Ciclo TDD:**
  1. **Test:** `test_persistencia_entre_sesiones_mda1` en `tests/test_persistencia_sesiones.py`. Sin prefijo `test_r<n>_`, para no hacer figurar cubierto el R3 de MDA-2 en el gate (ver punto 2 de [plan.md](plan.md#puntos-detectados-sobre-el-spec)). Crea dos tickets iguales (`cliente` `ana.gomez@example.com`) por la API. Abre otra sesión de SQLAlchemy sobre el mismo archivo SQLite, sin reutilizar la sesión del fixture `client`. Desde esa sesión lee los dos registros: ids distintos, cliente, estado Abierto, asignación nula y SLA nulo.
  2. **Ver fallar:** Correr ese test. Rojo correcto: la sesión nueva no ve las filas (no quedaron commiteadas). Si sale verde porque `crear_ticket_en_bd` ya hace `commit`, no modificar `app/` para fabricar el rojo y anotarlo abajo, en «Registro de ejecución».
  3. **Código:** Solo si quedó rojo: persistir el alta de forma que otra sesión del mismo archivo la vea. En cualquier resultado, actualizar la fila «Persistencia entre llamadas independientes» de `specs/001-tickets/plan.md` con el nombre real del test.

## T2 [CRÍTICA] — Asignar un ticket que no existe

- **Criterios:** `R4`
- **Dependencias:** T1
- **Ciclo TDD:**
  1. **Test:** `test_r4_asignar_inexistente_devuelve_404` en `tests/test_asignar_tickets.py`. `POST /tickets/{id}/asignacion` con `{"asignacion": "Operador Ejemplo"}` para un UUID desconocido y para `no-existe-123`. Espera `404`, detalle que contenga «no existe», y ningún ticket nuevo.
  2. **Ver fallar:** Rojo correcto: no existe la ruta (`404` o `405` sin el detalle de negocio).
  3. **Código:** Endpoint que busca el ticket y responde `404` con «El ticket consultado no existe.» si no está.

## T3 [CRÍTICA] — Rechazar asignación sin persona

- **Criterios:** `R1`
- **Dependencias:** T2
- **Ciclo TDD:**
  1. **Test:** `test_r1_asignar_rechaza_persona_vacia`. Ticket Abierto de `ana.gomez@example.com`. Parametrizar cuerpo ausente, `null`, `123`, `""` y `"   "`. Espera `422`. En base, `asignacion` sigue nula y el estado sigue Abierto.
  2. **Ver fallar:** Rojo correcto: el endpoint acepta el cuerpo o no responde `422`, y el ticket podría cambiar.
  3. **Código:** Esquema que exige texto no vacío tras recortar. Si la validación falla, no se escribe el ticket.

## T4 [CRÍTICA] — Asignar un ticket Abierto

- **Criterios:** `R3`
- **Dependencias:** T3
- **Ciclo TDD:**
  1. **Test:** `test_r3_asignar_abierto_guarda_persona_y_pasa_a_en_proceso`. Cuerpo `{"asignacion": "  Operador Ejemplo  "}`. Espera `200`, asignación `Operador Ejemplo`, estado En proceso, y el mismo cliente, título, categoría, prioridad, descripción, fecha y SLA nulo.
  2. **Ver fallar:** Rojo correcto: la asignación sigue nula o el estado sigue Abierto, o el valor vuelve con espacios.
  3. **Código:** Guardar la persona recortada y pasar el estado a En proceso.

## T5 [CRÍTICA] — Rechazar asignación si el ticket no está Abierto

- **Criterios:** `R2`
- **Dependencias:** T4
- **Ciclo TDD:**
  1. **Test:** `test_r2_asignar_rechaza_si_no_esta_abierto`. Parte de un ticket Abierto, le fija en la sesión cada estado En proceso, Derivado, Bloqueado y Cerrado, y intenta asignar `Operador Ejemplo`. Espera `409`. Persona y estado quedan como estaban.
  2. **Ver fallar:** Rojo correcto: responde `200` o `422`, o modifica `asignacion` o `estado`.
  3. **Código:** Si el estado no es Abierto, responder `409` sin escribir.

## T6 [CRÍTICA] — Responder un ticket que no existe

- **Criterios:** `R8`
- **Dependencias:** T5
- **Ciclo TDD:**
  1. **Test:** `test_r8_responder_inexistente_devuelve_404` en `tests/test_responder_tickets.py`. `POST /tickets/{id}/respuestas` con `{"texto": "Revisamos el acceso."}` para un id desconocido y para `no-existe-123`. Espera `404` con «no existe» y ninguna fila de respuesta.
  2. **Ver fallar:** Rojo correcto: no existe la ruta.
  3. **Código:** Endpoint que responde `404` si el ticket no está. Modelo `Respuesta` disponible para las tareas siguientes.

## T7 [CRÍTICA] — Rechazar respuesta sin texto

- **Criterios:** `R5`
- **Dependencias:** T6
- **Ciclo TDD:**
  1. **Test:** `test_r5_responder_rechaza_texto_vacio`. Ticket En proceso asignado a `Operador Ejemplo` (sembrado o asignado por la API). Parametrizar texto ausente, `null`, `123`, `""` y `"   "`. Espera `422` y cero respuestas.
  2. **Ver fallar:** Rojo correcto: el endpoint guarda un texto vacío o no responde `422`.
  3. **Código:** Validar texto no vacío tras recortar. No insertar fila si falla.

## T8 [CRÍTICA] — Rechazar respuesta de un ticket Abierto

- **Criterios:** `R6`
- **Dependencias:** T7
- **Ciclo TDD:**
  1. **Test:** `test_r6_responder_rechaza_si_no_esta_en_proceso`. Ticket Abierto de `ana.gomez@example.com` y, en el mismo test, uno sembrado en Cerrado. Texto `Revisamos el acceso.`. Espera `409`, estado intacto y ninguna respuesta.
  2. **Ver fallar:** Rojo correcto: guarda la respuesta o cambia el estado.
  3. **Código:** Solo un ticket En proceso acepta respuesta. Cualquier otro estado responde `409` sin insertar.

## T9 [CRÍTICA] — Guardar la respuesta de un ticket En proceso

- **Criterios:** `R7`
- **Dependencias:** T8
- **Ciclo TDD:**
  1. **Test:** `test_r7_responder_en_proceso_guarda_texto_recortado`. Ticket En proceso asignado a `Operador Ejemplo`. Cuerpo `{"texto": "  Revisamos el acceso.  ", "autor": "ana.gomez@example.com"}`. Espera `201` y texto `Revisamos el acceso.`. En base no hay autor. Estado y asignación no cambian.
  2. **Ver fallar:** Rojo correcto: el texto guardado conserva espacios, o se persiste `autor`, o cambia el estado.
  3. **Código:** Guardar solo el texto recortado, asociado al ticket.

## T10 [CRÍTICA] — Consultar las respuestas en orden

- **Criterios:** `R9`
- **Dependencias:** T9
- **Ciclo TDD:**
  1. **Test:** `test_r9_consultar_devuelve_respuestas_en_orden` en `tests/test_consultar_tickets.py`. Dos respuestas seguidas sobre el mismo ticket En proceso. `GET /tickets/{id}` las devuelve en ese orden y cada ítem solo tiene `texto`. Otro ticket En proceso, sin respuestas, devuelve `"respuestas": []`.
  2. **Ver fallar:** Rojo correcto: el detalle no trae `respuestas`, o el orden no es el de alta, o el ítem incluye autor.
  3. **Código:** Incluir `respuestas` en el detalle, ordenadas por `seq`. Actualizar el assert de `test_r7_consultar_existente_devuelve_detalle` para esperar `"respuestas": []`; es el único cambio en ese test de MDA-1.

## T11 [CRÍTICA] — Listado sin filtros

- **Criterios:** `R10`
- **Dependencias:** T4
- **Ciclo TDD:**
  1. **Test:** `test_r10_listar_sin_filtros_conserva_orden_mda1` en `tests/test_listar_tickets.py`. Crea tickets de prioridades mezcladas, uno de ellos En proceso y asignado. `GET /tickets` sin query espera el orden de MDA-1 y los campos de siempre (`id`, `titulo`, `descripcion`, `fecha_creacion`, `prioridad`, `asignacion`, `estado`), sin `respuestas`.
  2. **Ver fallar:** Rojo correcto: el orden o los campos no coinciden con MDA-1. Si nace verde, anotarlo abajo, en «Registro de ejecución»: el listado ya cumple y el test queda como traba antes de los filtros.
  3. **Código:** Solo si quedó rojo: restaurar el orden y los campos del listado de MDA-1 cuando no hay filtros.

## T12 [CRÍTICA] — Filtrar por estado, prioridad y cliente

- **Criterios:** `R11`
- **Dependencias:** T11
- **Ciclo TDD:**
  1. **Test:** `test_r11_listar_filtra_por_estado_prioridad_y_cliente`. Arma tickets de `ana.gomez@example.com` y de otro cliente sintético, en Abierto y En proceso, con prioridades distintas. Cubre filtro solo, los tres juntos, `"  ana.gomez@example.com  "`, `Ana.Gomez@example.com` (no coincide), `estado=Cerrado` (devuelve `[]`) y un cliente sin tickets (`[]`). Los que coinciden salen en el orden de MDA-1.
  2. **Ver fallar:** Rojo correcto: el listado ignora los query params y devuelve tickets de más, o desordena los que coinciden.
  3. **Código:** Aplicar los filtros informados por igualdad exacta, después de recortar, y mantener el `ORDER BY` de MDA-1.

## T13 [CRÍTICA] — Rechazar filtros fuera de catálogo

- **Criterios:** `R12`
- **Dependencias:** T12
- **Ciclo TDD:**
  1. **Test:** `test_r12_listar_rechaza_filtro_fuera_de_catalogo`. Prioridad `alta` y `URGENTE`. Estado `en proceso`, `Resuelto` y `"   "`. Espera `422`.
  2. **Ver fallar:** Rojo correcto: alguno de esos filtros responde `200` con una lista.
  3. **Código:** Validar los catálogos y rechazar el filtro vacío tras recortar, antes de armar el listado.

## T14 — Verificación de la fase

- **Criterios:** `R1`–`R12` y el pendiente de persistencia
- **Dependencias:** T10, T13
- **Ciclo TDD:**
  1. **Test:** Correr la validación completa del circuito:
     - `python -m pytest -q evals/tests gates/tests .cursor/hooks/tests .cursor/skills/cerrar-fase/tests`
     - `python -m pytest -q`
     - `python gates/trazabilidad.py`
     - `python evals/eval_spec.py`
  2. **Ver fallar:** Si algo falla, corregirlo en la tarea del criterio que corresponde. Además, controlar a mano que existan los 12 tests `test_r1_…` a `test_r12_…` de MDA-2 y `test_persistencia_entre_sesiones_mda1`: el gate no separa por fase y no alcanza para probarlo (ver punto 2 de [plan.md](plan.md#puntos-detectados-sobre-el-spec)).
  3. **Código:** Sin comportamiento nuevo. La casilla de MDA-2 en el backlog queda sin marcar. Datos de los tests limitados a valores inventados (`ana.gomez@example.com`, `Operador Ejemplo` y textos del mismo tipo).

---

## Registro de ejecución

Se completa durante la implementación. Anotar acá cada test que nazca verde, con el motivo, para explicarlo en el PR.

| Tarea | Test | Resultado del primer intento | Motivo |
| :--- | :--- | :--- | :--- |
| T1 | `test_persistencia_entre_sesiones_mda1` | Verde (1 passed) | `crear_ticket_en_bd` ya hace `commit`, así que otra sesión ve los tickets. El comportamiento existía desde MDA-1; faltaba el test. No se modificó `app/`. |
| T11 | `test_r10_listar_sin_filtros_conserva_orden_mda1` | Verde (1 passed) | `GET /tickets` sin query ya devuelve el orden y los campos de MDA-1, y T10 no sumó `respuestas` al listado. El test queda como traba antes de agregar los filtros (punto 5 de plan.md). Se comprobó que falla si se cambia el orden o se agrega un campo al listado. No se modificó `app/`. |
| Revisión | `test_r6_responder_rechaza_si_no_esta_en_proceso` (casos Derivado y Bloqueado) | Verde (2 passed) | Desde T8 el servicio rechaza cualquier estado distinto de En proceso; faltaban los casos. No se modificó `app/`. |
| Revisión | `test_r1_asignar_rechaza_persona_vacia` y `test_r5_responder_rechaza_texto_vacio` (cuerpo inválido sobre `no-existe-123`) | Verde (10 passed) | FastAPI valida el cuerpo antes de entrar a la ruta, así que el `422` sale antes que el `404`. No se modificó `app/`. |
| Revisión | `test_r9_consultar_devuelve_respuestas_en_orden` (alta y asignación con `"respuestas": []`) | Verde (1 passed) | Desde T10 el alta y la asignación usan el esquema de detalle, que incluye `respuestas`. No se modificó `app/`. |
| Revisión | `test_r11_listar_filtra_por_estado_prioridad_y_cliente` (caso `prioridad="  Alta  "`) | Verde (1 passed) | Desde T12 el servicio recorta los tres filtros. No se modificó `app/`. |
| Revisión | `test_r12_listar_rechaza_filtro_fuera_de_catalogo` (caso `prioridad="   "`) | Verde (1 passed) | `""` no está en el catálogo de prioridades desde T13. No se modificó `app/`. |
| Revisión | `test_r12_listar_rechaza_filtro_fuera_de_catalogo` (caso `cliente="   "`) | Rojo (`200 == 422`) | Se agregó el rechazo de `cliente` vacío tras recortar en `listar_tickets`; la excepción pasó a llamarse `FiltroInvalido`. |
