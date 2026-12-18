# Plan de implementación · MDA-3 — Cerrar tickets

Basado en [constitution.md](../../constitution.md) y [specs/003-cerrar/spec.md](spec.md).

## Enfoque

MDA-3 suma una operación nueva, cerrar, sobre la API ya existente (FastAPI, SQLAlchemy, SQLite en tests, PostgreSQL en Compose). No se reabre el stack. No se toca el código de asignar, responder ni del listado. Cada criterio R1–R7 tiene un test `test_r<n>_…` escrito y visto en rojo por la razón indicada en la tarea antes del código que lo pone verde.

El cierre se hace con una actualización condicional en un solo paso: el ticket pasa a Cerrado, guarda la fecha y anonimiza el cliente solo si en ese momento sigue En proceso.

## Decisiones por defecto

| Decisión | Por qué | Alternativa descartada | R<n> |
| :--- | :--- | :--- | :--- |
| `POST /tickets/{ticket_id}/cierre`, sin cuerpo. Responde `200` con el detalle del ticket | Sigue el patrón de `/asignacion`. Cerrar no necesita datos | `PATCH /tickets/{id}` con `{"estado": "Cerrado"}`, que abre la puerta a editar cualquier campo | R1–R4 |
| Códigos en el orden de MDA-2: `422` → `404` → `409`. Como el cierre no lleva cuerpo, el `422` no tiene caso: si llega un cuerpo, se ignora | Mismo criterio que MDA-2 | Rechazar cualquier cuerpo con `422` | R1–R3 |
| El `404` reutiliza el detalle de MDA-1: «El ticket consultado no existe.» | Ese texto ya está cubierto por tests | Un mensaje propio del cierre | R1 |
| `409` si el ticket ya está Cerrado o está en Abierto, Derivado o Bloqueado. El ticket no se modifica | Separa «el ticket existe, pero el estado no corresponde» de «no existe», como en MDA-2 | `422` para el estado | R2, R3 |
| Valor anónimo: la constante `CLIENTE_ANONIMO = "Cliente anónimo"`, definida en un solo lugar del código | Es fijo, no tiene forma de mail y el hook `datos_sinteticos` no lo frena. Filtrar por `Cliente anónimo` devuelve todos los cerrados, y eso es aceptable | Un hash del mail (reversible por fuerza bruta) o `anonimo@example.invalid` (parece un dato de contacto) | R7 |
| Columna nueva `fecha_cierre` (fecha y hora con zona, nula). La fija la aplicación en UTC, como `fecha_creacion` | Mismo tratamiento que la fecha de alta, y se puede testear entre un «antes» y un «después» | Una función de la base, que da distinto en SQLite y en PostgreSQL | R5 |
| `fecha_cierre` sale solo en el detalle, `null` si el ticket no está Cerrado. **No sale en el listado** | R6 es de la consulta. R10 de MDA-2 congela el formato del listado de MDA-1 | Sumarla a cada ítem del listado | R6 |
| Cierre condicional en un solo paso: `UPDATE tickets SET estado='Cerrado', fecha_cierre=:ahora, cliente=:anonimo WHERE id=:id AND estado='En proceso'`. Si cambió 1 fila, commit y se devuelve el detalle. Si cambiaron 0, se relee: si no existe, `404`; si existe, `409` | Ninguna operación concurrente puede meterse entre la lectura y la escritura. Funciona igual en SQLite y en PostgreSQL | Leer, chequear y escribir como en asignar y responder, o `SELECT … FOR UPDATE`, que SQLite no soporta | R2–R5, R7 |
| El cierre no toca título, categoría, prioridad, descripción, `fecha_creacion`, SLA, asignación ni respuestas | Lo pide R4 | Aprovechar el cierre para actualizar otros campos | R4 |

## Trazabilidad

Un test por criterio, en `tests/test_cerrar_tickets.py`. Los casos borde viajan dentro de ese test (parametrizados cuando hace falta).

| Criterio | Test | Casos borde dentro del test |
| :--- | :--- | :--- |
| R1 | `test_r1_cerrar_inexistente_devuelve_404` | Id desconocido y `no-existe-123`. No aparece un ticket nuevo |
| R2 | `test_r2_cerrar_rechaza_si_ya_esta_cerrado` | Ticket sembrado en Cerrado, con `fecha_cierre` y cliente anónimo. Responde `409` y la fecha y el cliente no cambian |
| R3 | `test_r3_cerrar_rechaza_si_no_esta_en_proceso` | Abierto (por la API), Derivado y Bloqueado (sembrados). Responde `409`; el estado y el cliente `ana.gomez@example.com` quedan igual y `fecha_cierre` sigue nula |
| R4 | `test_r4_cerrar_en_proceso_pasa_a_cerrado_sin_tocar_el_resto` | Asignado a `Operador Ejemplo` y con dos respuestas. Queda Cerrado con la misma asignación, las respuestas en orden y el resto del alta igual, salvo el cliente |
| R5 | `test_r5_cerrar_guarda_fecha_y_hora` | `fecha_cierre` entre el «antes» y el «después» del llamado, con zona horaria. En base no es nula |
| R6 | `test_r6_consultar_devuelve_fecha_cierre_o_nula` | Ticket cerrado: la consulta trae `fecha_cierre`. Abierto y En proceso: `null`. El alta y la asignación también devuelven `"fecha_cierre": null` |
| R7 | `test_r7_cerrar_reemplaza_cliente_por_valor_anonimo` | Cliente `Cliente anónimo` en la respuesta y en base. Listar con `cliente=ana.gomez@example.com` ya no lo trae. Dos tickets de clientes distintos quedan con el mismo valor |

Además, sin prefijo `test_r<n>_`, `test_cierre_condicional_no_pisa_otro_estado` en `tests/test_repository_tickets.py` cubre la actualización condicional (ver T4).

## Lo que el spec no nombra

| Caso no especificado en el spec | Comportamiento por defecto adoptado | Test asociado | R<n> |
| :--- | :--- | :--- | :--- |
| Cuerpo en el cierre | Se ignora | `test_r4_cerrar_en_proceso_pasa_a_cerrado_sin_tocar_el_resto` | R4 |
| Alta, asignación y consulta después de sumar `fecha_cierre` al detalle | Devuelven `"fecha_cierre": null`. El único test existente que compara el detalle completo, `test_r7_consultar_existente_devuelve_detalle` (MDA-1), suma esa clave y nada más | `test_r6_consultar_devuelve_fecha_cierre_o_nula` | R6 |
| `estado=Cerrado` en el listado | Ahora puede traer resultados. El código del filtro no cambia | Cubierto por MDA-2 R11 | — |
| Estado cambiado por otra operación entre que se pide el cierre y se escribe | La actualización condicional no cambia ninguna fila; el servicio relee el ticket y responde `409` | `test_cierre_condicional_no_pisa_otro_estado` cubre la condición del UPDATE en el repositorio. No se suma un test de endpoint con el estado cambiado en el medio: desde T4, el camino «0 filas → releer → `409`» lo recorre `test_r3_cerrar_rechaza_si_no_esta_en_proceso` (decisión tras la revisión) | R2, R3 |

## Riesgos y puntos detectados

1. **Carreras para un cambio aparte.** El cierre condicional evita cerrar dos veces o cerrar algo que ya cambió de estado. Sigue abierta la carrera cerrar/responder: responder lee En proceso, el cierre se confirma en el medio y la respuesta queda guardada en un ticket Cerrado. También sigue la carrera asignar/responder documentada en el PR #7. Las dos se resuelven pasando asignar y responder al mismo patrón condicional, lo que toca código de MDA-2 y conviene probar con PostgreSQL. **Quedan fuera de esta fase, para un cambio aparte.**
2. **Gate de trazabilidad.** `gates/trazabilidad.py` junta los `test_rN` de todo el repo sin separar por fase. Como ya existen `test_r1_` a `test_r12_`, R1–R7 de MDA-3 figuran cubiertos aunque falten. En la verificación (T8) se controla a mano.
3. **Esquema en Compose.** `create_all` no agrega columnas a tablas existentes. Con un volumen de PostgreSQL de MDA-2 falta `fecha_cierre`: la prueba de humo arranca con `docker compose down -v`. No se suman migraciones en esta fase.
4. **Orden de las tareas.** El rechazo por estado (R2, R3) entra antes que el camino feliz (R4), para que esos tests nazcan en rojo.
5. **Formato de `fecha_cierre` según la base.** SQLite no guarda la zona horaria: el valor vuelve y se devuelve sin zona. En PostgreSQL vuelve con zona. MDA-4 tiene que tenerlo en cuenta al calcular vencimientos (leer un valor sin zona como UTC).
6. **Prueba con PostgreSQL pendiente, fuera de esta fase.** Decidido dejarla para después: probar con Docker y PostgreSQL el UPDATE condicional, la zona horaria de `fecha_cierre` y que `create_all` necesita `docker compose down -v` sobre un volumen de MDA-2.

## Validación

1. **Suite, lint y gates:**
   - `python -m pytest -q evals/tests gates/tests .cursor/hooks/tests .cursor/skills/cerrar-fase/tests`
   - `ruff check --select E,F,W --ignore E501 .`
   - `python -m pytest -q`
   - `python gates/trazabilidad.py`
   - `python evals/eval_spec.py`
2. **Control manual de trazabilidad.** Existen los 7 tests `test_r1_…` a `test_r7_…` de MDA-3 en `tests/test_cerrar_tickets.py`, uno por criterio.
3. **Humo (opcional).** Con Docker andando: `docker compose down -v && docker compose up --build`; crear un ticket de `ana.gomez@example.com`, asignarlo a `Operador Ejemplo`, responderlo, cerrarlo, consultarlo y listar con `cliente=ana.gomez@example.com` (devuelve `[]`). Si no se corre, se anota en el Registro de ejecución y no frena el cierre.
4. **Constitución.** Datos sintéticos y sin secretos en el repo. La casilla de MDA-3 en el backlog no se marca en este plan.
