# Plan de implementación · MDA-7 — Reportes para operaciones: abiertos por nivel y cumplimiento de SLA

Basado en [constitution.md](../../constitution.md) y [specs/007-reportes/spec.md](spec.md).

## Enfoque

MDA-7 suma dos consultas de solo lectura y un formato único para las fechas, sobre la API ya existente (FastAPI, SQLAlchemy, SQLite en tests, PostgreSQL en Compose). No se reabre el stack y no se agregan columnas ni dependencias. Cada criterio R1–R12 tiene un test `test_r<n>_…`, visto en rojo por la razón indicada en la tarea antes del código que lo pone verde. La única excepción prevista es R11 (ver [Riesgos](#riesgos-y-puntos-detectados)).

## Rutas y respuestas

Las dos rutas responden `200`, no reciben parámetros y no cambian datos. Los números de los ejemplos son inventados.

`GET /reportes/abiertos-por-nivel`

```json
{
  "niveles": [
    {"nivel": 1, "cantidad": 5},
    {"nivel": 2, "cantidad": 2},
    {"nivel": 3, "cantidad": 1}
  ],
  "total": 8
}
```

`GET /reportes/cumplimiento-sla`

```json
{
  "primera_respuesta": {
    "total": {"cumplidos": 6, "no_cumplidos": 3, "en_plazo": 4, "porcentaje_cumplimiento": 66.7},
    "por_prioridad": [
      {"prioridad": "Crítica", "cumplidos": 3, "no_cumplidos": 1, "en_plazo": 0, "porcentaje_cumplimiento": 75.0},
      {"prioridad": "Alta", "cumplidos": 2, "no_cumplidos": 1, "en_plazo": 1, "porcentaje_cumplimiento": 66.7},
      {"prioridad": "Media", "cumplidos": 1, "no_cumplidos": 1, "en_plazo": 2, "porcentaje_cumplimiento": 50.0},
      {"prioridad": "Baja", "cumplidos": 0, "no_cumplidos": 0, "en_plazo": 1, "porcentaje_cumplimiento": null}
    ]
  },
  "resolucion": {
    "total": {"cumplidos": 4, "no_cumplidos": 2, "en_plazo": 7, "porcentaje_cumplimiento": 66.7},
    "por_prioridad": [
      {"prioridad": "Crítica", "cumplidos": 2, "no_cumplidos": 1, "en_plazo": 1, "porcentaje_cumplimiento": 66.7},
      {"prioridad": "Alta", "cumplidos": 1, "no_cumplidos": 1, "en_plazo": 2, "porcentaje_cumplimiento": 50.0},
      {"prioridad": "Media", "cumplidos": 1, "no_cumplidos": 0, "en_plazo": 3, "porcentaje_cumplimiento": 100.0},
      {"prioridad": "Baja", "cumplidos": 0, "no_cumplidos": 0, "en_plazo": 1, "porcentaje_cumplimiento": null}
    ]
  }
}
```

## Cómo se calcula

**Abiertos por nivel.** Una consulta cuenta los tickets con estado distinto de Cerrado, agrupados por nivel. El servicio completa con 0 los niveles que no aparecen y suma el total.

**Cumplimiento.** Para cada SLA, cada ticket cae en una sola clase. Las reglas se miran en este orden y gana la primera que se cumple:

| Orden | Condición | Clase | R<n> |
| :--- | :--- | :--- | :--- |
| 1 | No hay vencimiento guardado | No se cuenta | R9 |
| 2 | Fecha de cumplimiento anterior o igual al vencimiento | Cumplido | R3 |
| 3 | Fecha de cumplimiento posterior, o sin fecha y `vencimiento < ahora` | No cumplido | R4 |
| 4 | Solo primera respuesta: sin fecha y ticket Cerrado | No cumplido | R6 |
| 5 | Todo lo demás | En plazo | R5 |

La fecha de cumplimiento es `primera_respuesta_en` o `fecha_cierre`, según el SLA. Una sola consulta clasifica los dos SLA y cuenta por prioridad y clase; el servicio arma con eso las cuatro prioridades, el total y los porcentajes. Al ser una sola consulta, los dos SLA salen de la misma foto de los datos.

**La hora actual** se toma una sola vez, en la ruta, y se pasa como parámetro `ahora` al servicio y a la consulta. Los tests llaman al servicio con una hora fija para probar el instante exacto.

**Fechas en UTC.** Un único tipo de salida, `FechaUtc`, en `app/schemas.py`: aplica `como_utc` (de `app/fechas.py`) a cada fecha. Reemplaza a `datetime` en las cinco fechas de `TicketDetalleResponse` y en la de `TicketResumenResponse`. Con la fecha ya en UTC, la salida lleva Z y conserva las fracciones de segundo (comprobado con las versiones instaladas).

## Decisiones por defecto

| Decisión | Por qué | Alternativa descartada | R<n> |
| :--- | :--- | :--- | :--- |
| Dos rutas `GET` bajo `/reportes` | Son dos preguntas distintas. No chocan con `/tickets/{ticket_id}` | Una sola ruta con todo, o colgarlas de `/tickets` | R1–R10 |
| Listas ordenadas para niveles y prioridades | Mantienen el orden (1 a 3; Crítica a Baja) y dicen qué es cada fila | Un objeto con claves `"1"`, `"Crítica"` | R1, R10 |
| Contar en la base | No se traen todos los tickets a memoria | Leer todos y contar en Python | R1–R10 |
| Clasificar en una subconsulta y agrupar afuera | PostgreSQL puede rechazar agrupar por un `CASE` con parámetros repetidos | Repetir el `CASE` en el `GROUP BY` | R3–R6 |
| Comparación estricta: `vencimiento < ahora` | S2: en el instante exacto no está vencido, igual que en MDA-6 | `<=` | R4, R5 |
| No se leen las marcas de MDA-6 | D3: se calcula con las fechas | Usar `sla_*_vencida` | R4 |
| Porcentaje con `Decimal` y `ROUND_HALF_UP`, devuelto como número | S10: 1 de 16 da 6,3. El `round()` de Python da 6,2 | `round()` | R7 |
| Porcentaje vacío = `null` | S5: vacío, no 0 | Omitir el campo | R8 |
| `FechaUtc` solo en los esquemas de salida | Un solo lugar, y no cambia lo guardado | Convertir en cada ruta o en el modelo | R12 |

## Trazabilidad

Un test por criterio, en `tests/test_reportes.py`. Los tickets se siembran directo en la base con fechas fijas: no se espera ni se cambia el reloj.

| Criterio | Test | Casos borde dentro del test |
| :--- | :--- | :--- |
| R1 | `test_r1_abiertos_por_nivel_cuenta_no_cerrados` | Base sin tickets: los tres niveles en 0; los cuatro estados no Cerrados cuentan; un Cerrado no; un nivel sin tickets; ticket sin vencimientos (S6) |
| R2 | `test_r2_abiertos_por_nivel_devuelve_el_total` | Base sin tickets: 0; tickets en varios niveles con Cerrados mezclados |
| R3 | `test_r3_cumplido_si_la_fecha_no_supera_el_vencimiento` | Fecha anterior y fecha igual al vencimiento; fecha posterior no cuenta; un ticket que cumple un SLA y el otro no |
| R4 | `test_r4_no_cumplido_si_llego_tarde_o_ya_vencio` | Tarde sin marca; sin fecha y vencido; tarde con marca; marcado con fecha a tiempo cuenta como cumplido; Bloqueado vencido |
| R5 | `test_r5_en_plazo_si_no_hay_fecha_y_no_vencio` | Vencimiento futuro; instante exacto (en plazo); un microsegundo después (no cumplido) |
| R6 | `test_r6_cerrado_sin_respuesta_no_cumple_primera_respuesta` | Cerrado antes del vencimiento sin respuesta; su resolución cuenta como cumplida; Cerrado con respuesta a tiempo sigue cumplido |
| R7 | `test_r7_porcentaje_con_un_decimal` | 2 de 3 = 66,7; empate 1 de 16 = 6,3; todos cumplidos = 100; ninguno = 0; los que están en plazo no lo cambian |
| R8 | `test_r8_porcentaje_vacio_si_no_hay_nada_para_medir` | Base sin tickets; solo tickets en plazo |
| R9 | `test_r9_sin_vencimiento_no_entra_en_ese_sla` | Sin ningún vencimiento; sin uno solo (el otro sí cuenta); Cerrado sin respuesta y sin vencimiento |
| R10 | `test_r10_detalle_por_prioridad_siempre_con_las_cuatro` | Base sin tickets; una prioridad sin tickets; orden Crítica, Alta, Media, Baja; las cuatro suman el total; porcentaje propio de cada una |
| R11 | `test_r11_los_reportes_no_cambian_los_tickets` | Tickets vencidos sin marca, en los cinco estados; se comparan todas las columnas antes y después de los dos reportes |
| R12 | `test_r12_fechas_en_utc_con_z` | Alta, consulta, listado, asignación, escalamiento y cierre; fracciones de segundo; fecha vacía; fecha con otra zona horaria, probada directo sobre los esquemas porque SQLite no guarda la zona |

## Tests existentes que se modifican

**Ninguno.** Los tests que comparan fechas de la API lo hacen contra otra respuesta de la API, que cambia igual, o las convierten antes de comparar. El `en_utc` de `tests/test_cerrar_tickets.py` no se toca: unificarlo queda para MDA-8. Si durante la implementación alguno fallara, se frena.

## Riesgos y puntos detectados

1. **R11 nace verde.** Pide que algo no pase, y un reporte que solo lee nunca lo hace. No hay un rojo honesto. Se comprueba rompiendo el código a propósito: si el reporte ejecuta la revisión de SLA, el test tiene que dar rojo. Después se restaura y se anota.
2. **Cambia el formato de las fechas.** Quien hoy lee las fechas sin Z las va a recibir con Z. Es lo que pide R12.
3. **PostgreSQL.** Los tests usan SQLite. Las dos consultas quedan sin probar en PostgreSQL, salvo que se corra el humo. Se propone sumarlo al pendiente de MDA-8 en el freno F3.
4. **Redondeo cerca de 100.** 1999 cumplidos de 2000 es 99,95 y se muestra 100 aunque haya uno no cumplido. Es consecuencia de S10; la cantidad de no cumplidos lo aclara.
5. **Gate de trazabilidad.** Junta los `test_rN` de todo el repo: R1–R12 figuran cubiertos aunque falten. Se controla a mano en T13.

## Validación

1. **Los 5 comandos:**
   - `python -m pytest -q evals/tests gates/tests .cursor/hooks/tests .cursor/skills/cerrar-fase/tests`
   - `ruff check --select E,F,W --ignore E501 .`
   - `python -m pytest -q tests` (aplicación) y `python -m pytest -q` (total)
   - `python gates/trazabilidad.py`
   - `python evals/eval_spec.py`
2. **Control manual.** Los 12 tests de la tabla existen en `tests/test_reportes.py` y no se modificó ningún test existente.
3. **Revisión.** Subagente `revisor` sobre `git diff MDA-1-cierre-vero...HEAD`.
4. **Humo con Docker (opcional).** Si no se corre, se anota en el Registro.
5. **Constitución.** Datos sintéticos y sin secretos. La casilla del backlog no se marca en este plan.
