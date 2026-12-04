<<<<<<< HEAD
# Tareas · MDA-1 — Crear y consultar tickets

Plan de trabajo en TDD estricto (*test → ver fallar → código*) derivado de [plan.md](plan.md), [spec.md](spec.md) y [constitution.md](../../constitution.md).

Las tareas marcadas con **[CRÍTICA]** forman parte de la ruta crítica para completar MDA-1.

---

## T1 [CRÍTICA] — Base del proyecto, configuración por entorno y app FastAPI

- **Criterios:** `constitution.md` (Stack: Python, FastAPI, pytest, variables de entorno, sin secretos)
- **Dependencias:** Ninguna
- **Ciclo TDD:**
  1. **Test:** Escribir test de arranque (`tests/test_app_config.py`) que verifique que la instancia FastAPI existe y lee `DATABASE_URL` desde variable de entorno (con aislamiento en SQLite para tests).
  2. **Ver fallar:** Correr `pytest` y confirmar fallo por ausencia de módulo/paquete de aplicación.
  3. **Código:** Crear estructura inicial (`pyproject.toml` o `requirements.txt`, `app/config.py`, `app/main.py`, `.env.example`, `.gitignore`) y actualizar `.vscode/launch.json` para Python/pytest.

## T2 [CRÍTICA] — Capa de persistencia y modelo `Ticket` (SQLite en tests / PostgreSQL en runtime)

- **Criterios:** `R4`, `R5`, `R6`, `constitution.md`
- **Dependencias:** T1
- **Ciclo TDD:**
  1. **Test:** Escribir tests en `tests/test_repository_tickets.py` que creen el esquema en SQLite temporal, inserten dos tickets con los mismos datos y verifiquen: IDs únicos distintos (`R6`), estado inicial `Abierto`, `asignacion` nula, `fecha_creacion` asignada (`R4`) y ausencia de vencimiento de SLA (`R5`).
  2. **Ver fallar:** Correr `pytest` y confirmar fallo por inexistencia de `app/db.py` y `app/models.py`.
  3. **Código:** Implementar `app/db.py` (engine, `SessionLocal`, dependencia `get_db`) y `app/models.py` (modelo `Ticket` con columna de orden/secuencia para desempates y campos de SLA opcionales en `NULL`).

## T3 [CRÍTICA] — Validación de campos obligatorios y espacios en blanco en creación

- **Criterios:** `R1`
- **Dependencias:** T1, T2
- **Ciclo TDD:**
  1. **Test:** Escribir tests parametrizados en `tests/test_crear_tickets.py` para `POST /tickets` cuando falta cada campo (`cliente`, `titulo`, `categoria`, `prioridad`, `descripcion`), viene `null`, tiene tipo inválido o queda vacío tras recortar espacios (`"   "`), verificando respuesta `422` y `0` registros guardados en BD.
  2. **Ver fallar:** Correr `pytest` y confirmar fallo por ausencia de ruta `POST /tickets` y validadores.
  3. **Código:** Crear esquema Pydantic `TicketCreate` con validación de presencia y texto no vacío tras `.strip()`, y registrar el endpoint `POST /tickets`.

## T4 [CRÍTICA] — Validación estricta de catálogo de prioridad

- **Criterios:** `R2`
- **Dependencias:** T3
- **Ciclo TDD:**
  1. **Test:** Agregar tests parametrizados en `tests/test_crear_tickets.py` enviando prioridades inválidas (`"Urgente"`, `"critica"`, `"ALTA"`, `"media"`, `"1"`) y verificar rechazo (`422`) sin persistir ticket en BD.
  2. **Ver fallar:** Correr `pytest` y confirmar fallo mientras `prioridad` acepte cualquier texto no vacío.
  3. **Código:** Restringir `prioridad` mediante `Literal["Crítica", "Alta", "Media", "Baja"]` (o `Enum` estricto) en `TicketCreate` y en el modelo.

## T5 [CRÍTICA] — Creación completa de ticket válido y manejo de duplicados

- **Criterios:** `R3`, `R4`, `R5`, `R6`
- **Dependencias:** T2, T3, T4
- **Ciclo TDD:**
  1. **Test:** Escribir tests en `tests/test_crear_tickets.py` verificando:
     - `POST /tickets` con datos válidos (incluyendo categoría libre y texto con espacios laterales) retorna `201` y devuelve `cliente`, `titulo`, `categoria`, `prioridad`, `descripcion` tal como se enviaron (`R3`), junto con `id` único, `estado="Abierto"`, `fecha_creacion` y `asignacion=None` (`R4`).
     - En BD el ticket queda sin vencimiento de SLA (`R5`).
     - Dos `POST /tickets` con idéntico payload generan dos tickets distintos con diferente `id` (`R6`).
     - Enviar campos extra (`estado`, `asignacion`, `id`) no altera los valores iniciales (`R4`, `R5`).
  2. **Ver fallar:** Correr `pytest` y confirmar fallo por falta de persistencia o de respuesta `201` completa.
  3. **Código:** Implementar caso de uso de creación en `app/services.py` / `app/repositories.py`, esquema `TicketDetalleResponse` y respuesta `201` en `POST /tickets`.

## T6 [CRÍTICA] — Consulta de ticket por identificador y error cuando no existe

- **Criterios:** `R7`, `R8`
- **Dependencias:** T5
- **Ciclo TDD:**
  1. **Test:** Escribir tests en `tests/test_consultar_tickets.py` que cubran:
     - `GET /tickets/{id}` con un ID existente devuelve `200` con `id`, `cliente`, `titulo`, `categoria`, `descripcion`, `fecha_creacion`, `prioridad`, `asignacion` y `estado` (`R7`).
     - `GET /tickets/{id}` con un ID inexistente o formato desconocido devuelve `404` indicando que no existe (`R8`).
  2. **Ver fallar:** Correr `pytest` y confirmar fallo (`404`/`405` por ruta no implementada o formato de respuesta incorrecto).
  3. **Código:** Implementar consulta por ID en repositorio/servicio y endpoint `GET /tickets/{ticket_id}` con `HTTPException(status_code=404, ...)`.

## T7 [CRÍTICA] — Listado ordenado por prioridad y antigüedad sin filtros

- **Criterios:** `R9` (y consistencia de `id` con `R7`)
- **Dependencias:** T5
- **Ciclo TDD:**
  1. **Test:** Escribir tests en `tests/test_listar_tickets.py` verificando:
     - Base vacía devuelve `200` y `[]`.
     - Tickets creados en orden mezclado (`Baja`, `Crítica`, `Media`, `Alta`) y múltiples tickets de misma prioridad (incluyendo empate de timestamp) se devuelven ordenados por `Crítica → Alta → Media → Baja` y del más antiguo al más reciente.
     - Cada ítem expone `id`, `titulo`, `descripcion`, `fecha_creacion`, `prioridad`, `asignacion` y `estado`.
  2. **Ver fallar:** Correr `pytest` y confirmar fallo por ausencia de `GET /tickets` o por orden incorrecto.
  3. **Código:** Implementar consulta SQL ordenada con `CASE` de prioridad + `fecha_creacion ASC` + secuencia de creación, esquema `TicketResumenResponse` y endpoint `GET /tickets`.

## T8 — Contenedorización con Docker Compose y PostgreSQL

- **Criterios:** `constitution.md` (PostgreSQL + Docker Compose), `R3`–`R9`
- **Dependencias:** T6, T7
- **Ciclo TDD:**
  1. **Test:** Escribir prueba de humo / verificación de arranque contra PostgreSQL (verificando creación de tablas y ciclo `POST → GET {id} → GET /tickets` con datos sintéticos).
  2. **Ver fallar:** Ejecutar el chequeo antes de contar con `Dockerfile`/`compose.yaml` (o sin inicialización automática de tablas) y observar el fallo.
  3. **Código:** Crear `Dockerfile` y `compose.yaml` (`api` + `db` PostgreSQL con `DATABASE_URL` por variables de entorno) y asegurar creación de tablas al iniciar la app.

## T9 — Verificación integral de cierre de fase MDA-1

- **Criterios:** `R1`–`R9`, `constitution.md`
- **Dependencias:** T8
- **Ciclo TDD:**
  1. **Test:** Correr suite completa `pytest -v`, revisar trazabilidad 1:1 de `R1`–`R9`, validar que todos los datos son sintéticos y que no hay secretos en el repo.
  2. **Ver fallar:** Si algún test o chequeo falla, registrar y corregir en su tarea correspondiente antes de avanzar.
  3. **Código:** Documentar en `README.md` (o guía local) los comandos exactos para correr `pytest`, `uvicorn` y `docker compose up` y dejar lista la rama `MDA-1-tickets` para revisión/PR.
=======
# Tareas · 001 Crear y consultar tickets (MDA-1)

Spec: [spec.md](spec.md) · Plan: [plan.md](plan.md)

Cada tarea: test, ver fallar, código, suite verde, commit con "MDA-1 T<n>: ...".
`R` = criterio del spec · `←` = de qué depende · CRÍTICA = si sale mal, no se sigue · horas del equipo.

- [x] **T1** Esqueleto de la API y pytest corriendo, con un test de humo. ~1 h
- [ ] **T2** Modelo y tabla `tickets`. **CRÍTICA.** ~2 h · ← T1
- [ ] **T3** Crear un ticket válido (R3, R4, R5, R6). ~2 h · ← T2
- [ ] **T4** Rechazos al crear (R1, R2). ~1 h · ← T3
- [ ] **T5** Consultar por identificador (R7, R8). ~1 h · ← T3
- [ ] **T6** Listar ordenado por prioridad, fecha y orden de creación (R9). ~2 h · ← T3
- [ ] **T7** Docker Compose y prueba de humo. ~2 h · ← T2

Total estimado: ~11 h.

## Trazabilidad

| Criterio | Tarea |
|----------|-------|
| R1 | T4 |
| R2 | T4 |
| R3 | T3 |
| R4 | T3 |
| R5 | T3 |
| R6 | T3 |
| R7 | T5 |
| R8 | T5 |
| R9 | T6 |

## Horas reales

Se completa al cerrar cada tarea.

| Tarea | Estimado | Real |
|-------|----------|------|
| T1 | ~1 h | |
| T2 | ~2 h | |
| T3 | ~2 h | |
| T4 | ~1 h | |
| T5 | ~1 h | |
| T6 | ~2 h | |
| T7 | ~2 h | |
>>>>>>> 14702cb3d42c9fb9ea0e6bf808216e0c8071fc75
