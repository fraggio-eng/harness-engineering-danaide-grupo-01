# Plan de implementación · MDA-6 — SLA vencido: marcar el ticket y escalarlo

Basado en [constitution.md](../../constitution.md) y [specs/006-sla-vencido/spec.md](spec.md).

## Enfoque

MDA-6 suma dos marcas al ticket y una operación que revisa todos los tickets, sobre la API ya existente (FastAPI, SQLAlchemy, SQLite en tests, PostgreSQL en Compose). No se reabre el stack. Cada criterio R1–R12 tiene un test `test_r<n>_…` escrito y visto en rojo por la razón indicada en la tarea antes del código que lo pone verde.

## Marcar y escalar en una sola transacción

Hoy `escalar_ticket_en_bd` hace su propio commit y solo acepta En proceso. Si la revisión marcara primero y después la llamara, un error en el medio dejaría un ticket marcado y sin escalar. Como solo se escala con la primera marca, ese ticket no se escalaría nunca. Por eso la revisión **no la llama**: usa una función nueva, `revisar_sla_en_bd(db, ahora) -> tuple[int, int]`, con dos UPDATE condicionales y **un solo commit al final**.

| Paso | A qué tickets alcanza | Qué escribe |
| :--- | :--- | :--- |
| UPDATE 1 | Con una marca nueva **y** escalables: sin marcas previas, en Abierto, En proceso o Derivado, y en nivel 1 o 2 | En la misma sentencia: las marcas, `nivel + 1`, Derivado y asignación vacía |
| UPDATE 2 | Con una marca nueva y **no** escalables: ya marcados, Bloqueados o en nivel 3 | Solo las marcas |
| Commit | — | Confirma los dos juntos |

Por qué alcanza:

1. **Un ticket no puede quedar marcado y sin escalar.** Las dos cosas se escriben en la misma sentencia, y las condiciones de los dos UPDATE son opuestas: salen de una única definición de «escalable».
2. **Todo o nada.** Si algo falla antes del commit, la sesión se cierra sin confirmar y no queda ningún cambio de esa revisión. Se puede volver a ejecutar.
3. **Un ticket no pasa por los dos UPDATE.** El primero escribe todas las marcas que corresponden, con el mismo `ahora`. Al llegar al segundo, ese ticket ya no tiene marcas nuevas.
4. **No pisa otras operaciones.** Las condiciones se evalúan al escribir, no en una lectura previa (el patrón del cierre). Si otra persona cierra el ticket antes, el UPDATE no lo alcanza. Si dos personas ejecutan la revisión a la vez, la segunda encuentra los tickets ya marcados.

`escalar_ticket_en_bd` conserva su firma, su condición y su commit. Lo único compartido son los valores que escribe un escalamiento (`nivel + 1`, Derivado, sin asignación), que pasan a una definición común para que las dos vías escalen igual.

## Decisiones por defecto

| Decisión | Por qué | Alternativa descartada | R<n> |
| :--- | :--- | :--- | :--- |
| Dos columnas booleanas no nulas, con default falso: `sla_primera_respuesta_vencida` y `sla_resolucion_vencida` | Una por SLA (S2), con los nombres de las fechas que ya existen | Guardar la fecha de la marca (fuera de alcance) o una sola columna | R1, R2, R11 |
| `POST /tickets/revision-sla`, sin cuerpo. Responde `200` con `{"marcados": n, "escalados": m}` | Cambia datos, por eso `POST`. Recorre todos los tickets (S5) | `POST /tickets/{id}/revision-sla`, de a uno | R1–R9, R12 |
| `marcados` es la suma de filas de los dos UPDATE; `escalados`, las del primero | Salen de lo que se escribió, sin consultas extra | Contar con lecturas antes y después | R12 |
| Vencida: `vencimiento < ahora`, y para la primera respuesta también `primera_respuesta_en` nula. Comparación estricta | S1: en el instante exacto no está vencido. Un vencimiento nulo no cumple la condición (S8) | `<=` | R1–R3 |
| `ahora` se toma una vez en el servicio, en UTC, y se pasa a la función | Un solo instante para toda la revisión, y los tests pueden fijarlo | Usar la hora de la base en cada sentencia | R1–R3 |
| Las marcas se escriben con un `CASE`: verdadero si está vencida; si no, el valor que ya tenía | Conserva la marca de una primera respuesta que llegó tarde cuando después vence la resolución. También evita escribir un nulo si falta un vencimiento | Escribir el resultado de la condición, que borraría la marca | R10 |
| Los UPDATE van con `synchronize_session=False` y al final `expire_all()` | SQLite devuelve fechas sin zona: si SQLAlchemy comparara en memoria con `ahora`, podría fallar. Vencer la sesión evita leer datos viejos | La sincronización automática | R1–R9 |
| Las marcas van en `TicketDetalleResponse` y no en `TicketResumenResponse` | S2 | Sumarlas al listado | R11 |
| `docker compose down -v` o borrar `mesa_ayuda.db` antes de levantar | `create_all` no agrega columnas a una tabla existente. No se suman migraciones. Se actualiza el aviso del README | Migración con Alembic | — |

## Trazabilidad

Un test por criterio, en `tests/test_sla_vencido.py`. Los vencimientos pasados se siembran en la base: no se espera ni se cambia el reloj.

| Criterio | Test | Casos borde dentro del test |
| :--- | :--- | :--- |
| R1 | `test_r1_revision_marca_primera_respuesta_vencida` | Abierto y En proceso, sin respuesta |
| R2 | `test_r2_revision_marca_resolucion_vencida_por_separado` | Solo primera respuesta vencida; solo resolución vencida, con respuesta a tiempo; las dos |
| R3 | `test_r3_revision_no_toca_tickets_sin_sla_vencido` | En plazo; respondido a tiempo; respondido tarde sin marca (S3); sin vencimientos (S8); instante exacto (S1) |
| R4 | `test_r4_revision_no_toca_tickets_cerrados` | Cerrado con los dos plazos pasados y sin respuesta |
| R5 | `test_r5_primera_marca_sube_un_solo_nivel` | Abierto, En proceso y Derivado, en nivel 1 y 2; con los dos SLA vencidos sube uno |
| R6 | `test_r6_primera_marca_pasa_a_derivado_sin_asignacion_ni_otros_cambios` | Los tres estados; con respuestas y `primera_respuesta_en`; el resto de las columnas queda igual |
| R7 | `test_r7_nivel_3_solo_se_marca` | Abierto, En proceso con asignación y Derivado |
| R8 | `test_r8_bloqueado_solo_se_marca` | Nivel 1 y 2, con asignación |
| R9 | `test_r9_ticket_ya_marcado_no_vuelve_a_escalar` | Repetir la revisión; vence el otro SLA después de reasignar; Bloqueado marcado que vuelve a En proceso (S6) |
| R10 | `test_r10_responder_o_cerrar_conserva_las_marcas` | Responder tarde y cerrar; responder tarde y que después venza la resolución |
| R11 | `test_r11_consultar_devuelve_las_dos_marcas` | Falsas al crear; cada una por separado; el listado no las trae |
| R12 | `test_r12_revision_devuelve_marcados_y_escalados` | Mezcla de escalables, nivel 3, Bloqueado y en plazo; segunda revisión 0 y 0; base sin tickets; un cuerpo se ignora |

Además, sin prefijo `test_r<n>_`, en `tests/test_repository_tickets.py`:

- `test_revision_condicional_no_pisa_un_cierre` (T5): otra sesión cierra el ticket antes de la revisión.
- `test_revision_marca_y_escala_en_una_transaccion` (T8): el segundo UPDATE falla y no queda nada del primero.

## Tests existentes que se modifican

| Test | Cambio | Tarea |
| :--- | :--- | :--- |
| `test_r7_consultar_existente_devuelve_detalle` (`tests/test_consultar_tickets.py`, MDA-1) | Suma las dos marcas en `False` al detalle esperado | T1 (R11) |

Es el único: es el que compara el detalle completo. Los dos que comparan ítems completos del listado no cambian, porque el listado no trae las marcas. Los de `tests/test_escalar_tickets.py` tampoco: el escalamiento manual no cambia.

## Riesgos y puntos detectados

1. **Carrera con responder.** Responder sigue leyendo y escribiendo en dos pasos: una respuesta puede quedar en un ticket recién marcado y escalado. Queda para MDA-8.
2. **PostgreSQL.** Los tests usan SQLite. Los UPDATE condicionales con `CASE` y dos revisiones simultáneas quedan sin probar en PostgreSQL, salvo que se corra el humo. Se suma a lo ya anotado para MDA-8. Si dos revisiones se bloquearan entre sí, la base cancela una entera y se puede repetir.
3. **Gate de trazabilidad.** Junta los `test_rN` de todo el repo: R1–R12 figuran cubiertos aunque falten. Se controla a mano en T13.
4. **La primera revisión puede escalar muchos tickets.** La primera respuesta vence a los 10 minutos: un ticket sin responder sube de nivel en la primera revisión. Es lo que pide el spec.

## Validación

1. **Los 5 comandos:**
   - `python -m pytest -q evals/tests gates/tests .cursor/hooks/tests .cursor/skills/cerrar-fase/tests`
   - `ruff check --select E,F,W --ignore E501 .`
   - `python -m pytest -q tests` (aplicación) y `python -m pytest -q` (total)
   - `python gates/trazabilidad.py`
   - `python evals/eval_spec.py`
2. **Control manual.** Los 12 tests de la tabla existen en `tests/test_sla_vencido.py`, y el único test existente modificado es el listado.
3. **Revisión.** Subagente `revisor` sobre `git diff MDA-1-cierre-vero...HEAD`.
4. **Humo con Docker (opcional).** Si no se corre, se anota en el Registro.
5. **Constitución.** Datos sintéticos y sin secretos. La casilla del backlog no se marca en este plan.
