<<<<<<< HEAD
# Plan de implementación · MDA-1 — Crear y consultar tickets

Basado en [constitution.md](../../constitution.md) y [specs/001-tickets/spec.md](spec.md).

## Enfoque

Implementaremos MDA-1 como una API HTTP en Python con FastAPI y Pydantic v2 organizada en capas simples (`api` para rutas y contratos HTTP, `service` para reglas de negocio y `repository`/`models` con SQLAlchemy 2.x para persistencia), ejecutando toda la suite de pruebas con `pytest` sobre SQLite y el entorno de ejecución completo con PostgreSQL mediante Docker Compose según [constitution.md](../../constitution.md). Seguiremos desarrollo guiado por pruebas (TDD) estricto de a un criterio por vez, garantizando que cada requisito `R1`–`R9` tenga sus pruebas automatizadas antes de escribir el código de producción y manteniendo fuera todo alcance de fases posteriores (`MDA-2` a `MDA-7`).

## Decisiones por defecto

| Decisión | Por qué | Alternativa descartada | R<n> |
| :--- | :--- | :--- | :--- |
| FastAPI + Pydantic v2 para contratos HTTP y validación | Definido en `constitution.md`; valida tipos, campos requeridos y genera esquema OpenAPI automático | Flask + validación manual o Marshmallow (más código repetitivo) | R1, R2, R3, R4, R7, R8, R9 |
| SQLAlchemy 2.x con SQLite en tests y PostgreSQL en Docker Compose | Permite correr `pytest` rápido y aislado en SQLite manteniendo el mismo ORM/consultas para PostgreSQL | SQL crudo con `psycopg` + `sqlite3` (duplicaría consultas SQL entre motores) | R3, R4, R5, R6, R9 |
| Endpoints REST `POST /tickets`, `GET /tickets/{ticket_id}`, `GET /tickets` | Convención estándar REST para crear, consultar por ID y listar un recurso único | Endpoints estilo RPC (`/crearTicket`) | R1–R9 |
| Códigos HTTP: `201` al crear, `200` al consultar/listar, `422` en validación, `404` si no existe | Comportamiento nativo de FastAPI para errores de esquema/validación (`422`) y recurso ausente (`404`) | Devolver `400` en validaciones o `200` con payload de error | R1, R2, R3, R7, R8, R9 |
| Nombres de campos JSON en español `snake_case` sin tildes (`cliente`, `titulo`, `categoria`, `prioridad`, `descripcion`, `estado`, `asignacion`, `fecha_creacion`, `id`) | Alinea el código con el dominio del spec evitando problemas de encoding en claves JSON | Claves en inglés (`title`, `priority`) o claves con tildes (`título`, `descripción`) | R1, R3, R4, R7, R9 |
| `id` como UUID v4 en string (`ticket_id: str` en ruta) + columna auxiliar o timestamp de alta precisión para desempate | Garantiza unicidad global incluso en creaciones idénticas concurrentes (`R6`) y permite devolver `404` uniforme ante cualquier ID inexistente o malformado (`R8`) | Entero autoincremental (expone volumen de tickets y FastAPI devolvería `422` ante `/tickets/abc` en vez de `404`) | R4, R6, R7, R8, R9 |
| `asignacion` representada como `null` en JSON cuando está vacía | Modela de forma explícita ausencia de persona asignada sin ambigüedad hasta `MDA-2` | String vacío `""` | R4, R7, R9 |
| Sin vencimiento de SLA: columnas de SLA opcionales en `NULL` (o diferidas) y no expuestas en las respuestas de MDA-1 | Cumple `R5` dejando la base limpia para incorporar vencimientos en `MDA-4` sin romper contratos actuales | Exponer campos `sla_* : null` en las respuestas de MDA-1 | R5, R7, R9 |
| Ordenamiento en consulta SQL usando `CASE` (`Crítica=1, Alta=2, Media=3, Baja=4`) + `fecha_creacion ASC` + secuencia de inserción | Garantiza orden determinista en base de datos tanto en SQLite como en PostgreSQL | Ordenar en memoria en Python (no escala y complica paginación futura en MDA-2) | R9 |
| Configuración por variable de entorno `DATABASE_URL` y archivos `.env.example` / `compose.yaml` | Cumple `constitution.md` (sin secretos en el repo, ejecución con Docker Compose) | Hardcodear credenciales o strings de conexión en el código | Constitución |

## Lo que el spec no nombra (cada caso con su test)

| Caso no especificado en el spec | Comportamiento por defecto adoptado | Test asociado | R<n> |
| :--- | :--- | :--- | :--- |
| Campos enviados solo con espacios en blanco (`"   "`), `null` o tipo erróneo (ej. número en lugar de texto) | Se rechaza la creación (`422`) y no se guarda ningún registro | `test_crear_ticket_rechaza_campos_con_solo_espacios_nulos_o_tipo_invalido` | R1 |
| Espacios al inicio/final de un campo válido (ej. `"  Caída VPN  "`) | Se valida que no quede vacío tras `strip()` y se guarda/devuelve recortado (`strip()`) (decisión confirmada 2B; anotado para ajustar `R3` en `spec.md`) | `test_crear_ticket_recorta_espacios_laterales_al_guardar_y_devolver` | R1, R3 |
| Prioridad con distinta capitalización o sin tilde (`"critica"`, `"ALTA"`, `"media"`) | Se rechaza por validación estricta contra `Crítica`, `Alta`, `Media`, `Baja` | `test_crear_ticket_rechaza_prioridad_fuera_de_catalogo_exacto` | R2 |
| Valores posibles para `categoria` | Se acepta cualquier texto no vacío tras recortar espacios (sin catálogo cerrado en MDA-1) | `test_crear_ticket_acepta_categoria_libre_no_vacia` | R1, R3 |
| Cliente envía campos de solo lectura o fuera de alcance (`estado`, `asignacion`, `id`, `sla`) | Se ignoran/rechazan y nunca sobrescriben `Abierto`, `asignacion=None` ni la ausencia de SLA | `test_crear_ticket_fuerza_valores_iniciales_e_ignora_campos_de_sistema` | R4, R5 |
| Listado cuando no hay tickets registrados | Devuelve `200` con lista vacía `[]` | `test_listar_tickets_sin_datos_devuelve_lista_vacia` | R9 |
| Empate exacto de `fecha_creacion` dentro de la misma prioridad | Se desempata por orden de creación (secuencia monotónica) para mantener "del más antiguo al más reciente" | `test_listar_tickets_desempata_misma_prioridad_y_fecha_por_orden_de_alta` | R9 |
| Formato de identificador inexistente o malformado en consulta (`GET /tickets/no-existe-123`) | Se devuelve `404` con mensaje claro indicando que el ticket no existe | `test_consultar_ticket_inexistente_o_formato_desconocido_devuelve_404` | R8 |
| Inclusión de `id` en los ítems del listado | Se incluye `id` además de `titulo`, `descripcion`, `fecha_creacion`, `prioridad`, `asignacion` y `estado` para poder consultar el detalle (`R7`) | `test_listar_tickets_incluye_campos_requeridos_e_identificador` | R7, R9 |
| Persistencia entre llamadas independientes | Los datos sobreviven entre requests HTTP y nuevas sesiones de base de datos | `test_ticket_creado_persiste_en_base_de_datos_entre_sesiones` | R3, R6, R7 |
| Verificación de ausencia de SLA en base de datos | El registro persistido mantiene los vencimientos de SLA en `NULL` / sin calcular | `test_ticket_persistido_no_tiene_vencimiento_sla` | R5 |

## Puntos detectados sobre el spec

1. **Campos en el listado (`R9` vs `R7`)**: Actualizado en `spec.md` (`R9`) tras confirmación del equipo para incluir `identificador` (`id`) en cada elemento del listado.
2. **Espacios laterales entre `R1` y `R3`**: Actualizado en `spec.md` (`R3`) tras confirmación del equipo para recortar espacios al inicio y al final al guardar y devolver.
3. **Sensibilidad a tildes y mayúsculas en `prioridad` (`R2`)**: El spec indica `Crítica, Alta, Media o Baja`; confirmado por el equipo con validación estricta (dropdown de valores exactos).
4. **Catálogo de `categoría` (`R1`)**: No se menciona un listado fijo de categorías, por lo que se asume texto libre no vacío.

## Validación

1. **Suite automatizada (`pytest`)**:
   - Ejecutar `pytest -v` sobre base de datos SQLite aislada por test.
   - Verificar que cada criterio `R1` a `R9` y cada caso de borde listado arriba cuente con al menos un test en verde.
2. **Validación de contrato y entorno (`Docker Compose` + `PostgreSQL`)**:
   - Levantar `docker compose up --build` con la API FastAPI y PostgreSQL usando variables de entorno de `.env.example` (sin secretos reales).
   - Ejecutar un recorrido de humo contra `http://localhost:8000` (o `/docs`): crear dos tickets con los mismos datos (`R3`–`R6`), consultar uno por ID (`R7`), consultar un ID inexistente (`R8`), listar y verificar orden por prioridad y antigüedad (`R9`).
3. **Chequeo de constitución**:
   - Confirmar que todos los datos de prueba y ejemplos son 100 % sintéticos y que no hay credenciales hardcodeadas ni archivos `.env` versionados.
=======
# Plan · 001 Crear y consultar tickets (MDA-1)

Spec: [spec.md](spec.md) · Constitución: [constitution.md](../../constitution.md)

## Enfoque

Tres endpoints FastAPI (crear, consultar por id y listar) sobre una tabla `tickets` en PostgreSQL, con SQLite en los tests. Cada ticket se valida con un esquema Pydantic al entrar, se guarda con los datos tal como llegaron, y el sistema agrega el identificador, el estado Abierto, la fecha de creación y la asignación vacía. El listado ordena por prioridad y, dentro de la misma, por fecha de creación ascendente.

## Decisiones por defecto (cambialas si no te cierran)

| ID | Decisión | Por qué / alternativa descartada | Cubre |
|----|----------|----------------------------------|-------|
| D1 | Identificador UUID4 | Opaco: no se puede enumerar. Descartado: entero autoincremental | R4, R7, R8 |
| D2 | Validación con Pydantic, respuesta 422 | Estándar de FastAPI. Descartado: validar a mano y devolver 400 | R1, R2 |
| D3 | Prioridad como enumeración cerrada: `Crítica`, `Alta`, `Media`, `Baja` | Rechaza cualquier otro texto en el borde. Descartado: texto libre validado después | R2 |
| D4 | Orden del listado con un rango numérico de prioridad (Crítica 1, Alta 2, Media 3, Baja 4), luego fecha de creación ascendente y, si coinciden, un número interno de orden de inserción | Ordena en la base y no en memoria, y el desempate no depende del azar del UUID. Descartado: ordenar en Python, desempatar por id | R9 |
| D5 | Fecha de creación en UTC, asignada por el servidor, con el reloj inyectable | Los tests no dependen de la hora real. Descartado: aceptar la fecha del cliente | R4 |
| D6 | Códigos HTTP: 201 al crear, 200 al consultar y listar, 404 si el id no existe | Convención REST. Descartado: 200 con cuerpo de error | R3, R7, R8 |
| D7 | Tests de API contra SQLite, como pide la constitución | Rápidos y sin infraestructura. Descartado: PostgreSQL real en los tests, que la constitución no pide | todos |

## Lo que el spec no nombra

Cada caso tiene su test y se resuelve en la tarea indicada.

- **Dos tickets con la misma prioridad y el mismo instante.** Se listan en el orden en que se crearon. Ya está en el spec (R9). Test en T6.
- **Se envía `estado`, `asignacion` o `fecha de creación` al crear.** Se ignoran: los asigna el sistema (R4). Test en T3.
- **Prioridad con otra mayúscula o sin tilde** (`alta`, `Critica`). Se rechaza (R2). Test en T4.
- **Texto con espacios al principio y al final** (`"  Roto  "`). Se acepta y se guarda tal como llegó (R3). Si queda vacío después de recortar, se rechaza (R1). Test en T3 y T4.
- **Un identificador que no tiene forma de UUID.** Se trata como "no existe" (R8), no como error del servidor. Test en T5.

## Validación

- Comando: `pytest`.
- Cada R tiene su test, con el id en el nombre: `test_r<n>_...`. Un comando lo encuentra: `pytest -k r5`.
- Los tests prueban la API desde afuera. Los rechazos verifican también que no se guardó nada.
- La prueba de humo (T7) levanta la API con Docker Compose.
>>>>>>> 14702cb3d42c9fb9ea0e6bf808216e0c8071fc75
