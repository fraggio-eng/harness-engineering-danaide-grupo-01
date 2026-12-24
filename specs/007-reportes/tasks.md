# Tareas · MDA-7 — Reportes para operaciones: abiertos por nivel y cumplimiento de SLA

Plan de trabajo en TDD (*test → ver fallar → código*) derivado de [plan.md](plan.md), [spec.md](spec.md) y [constitution.md](../../constitution.md).

Un commit por tarea, en orden: cada una depende de la anterior. El test se ve en rojo por la razón indicada antes del código. No se adelanta código de tareas siguientes: por eso algunas dejan una versión mínima que la siguiente completa. No se modifica ningún test existente ([plan](plan.md#tests-existentes-que-se-modifican)). Todos los tests van en `tests/test_reportes.py`.

## Bloque A — Fechas en UTC

| Tarea | R | Test | Rojo correcto | Código |
| :--- | :--- | :--- | :--- | :--- |
| **T1** | R12 | `test_r12_fechas_en_utc_con_z` | Las fechas salen sin Z | Tipo de salida `FechaUtc` con `como_utc`, en las fechas de `TicketDetalleResponse` y `TicketResumenResponse` |

## Bloque B — Abiertos por nivel

| Tarea | R | Test | Rojo correcto | Código |
| :--- | :--- | :--- | :--- | :--- |
| **T2** | R1 | `test_r1_abiertos_por_nivel_cuenta_no_cerrados` | No existe la ruta | `GET /reportes/abiertos-por-nivel` con `niveles`: cuenta los no Cerrados y completa con 0 |
| **T3** | R2 | `test_r2_abiertos_por_nivel_devuelve_el_total` | La respuesta no trae `total` | Suma de los tres niveles |

## Bloque C — Clasificar cada ticket

| Tarea | R | Test | Rojo correcto | Código |
| :--- | :--- | :--- | :--- | :--- |
| **T4** | R3 | `test_r3_cumplido_si_la_fecha_no_supera_el_vencimiento` | No existe la ruta | `GET /reportes/cumplimiento-sla` con el `total` de cada SLA y solo `cumplidos`. La ruta toma `ahora` y lo pasa |
| **T5** | R4 | `test_r4_no_cumplido_si_llego_tarde_o_ya_vencio` | La respuesta no trae `no_cumplidos` | Clase no cumplido: fecha posterior, o sin fecha y `vencimiento < ahora` |
| **T6** | R5 | `test_r5_en_plazo_si_no_hay_fecha_y_no_vencio` | La respuesta no trae `en_plazo` | Clase en plazo. Versión mínima: todo lo que no es cumplido ni no cumplido |
| **T7** | R6 | `test_r6_cerrado_sin_respuesta_no_cumple_primera_respuesta` | El Cerrado sin respuesta cuenta como en plazo | En primera respuesta, Cerrado sin fecha es no cumplido |
| **T8** | R9 | `test_r9_sin_vencimiento_no_entra_en_ese_sla` | El ticket sin vencimiento cuenta como en plazo | Sin vencimiento no se cuenta, y se mira antes que las otras reglas |

## Bloque D — Porcentaje y detalle

| Tarea | R | Test | Rojo correcto | Código |
| :--- | :--- | :--- | :--- | :--- |
| **T9** | R7 | `test_r7_porcentaje_con_un_decimal` | La respuesta no trae `porcentaje_cumplimiento` | Cálculo con `Decimal` y `ROUND_HALF_UP`. Versión mínima: si no hay nada para medir, devuelve 0. Antes de darlo por bueno, se comprueba que con `round()` el caso 1 de 16 da rojo |
| **T10** | R8 | `test_r8_porcentaje_vacio_si_no_hay_nada_para_medir` | Devuelve 0 en lugar de vacío | Sin nada para medir, devuelve `None` |
| **T11** | R10 | `test_r10_detalle_por_prioridad_siempre_con_las_cuatro` | La respuesta no trae `por_prioridad` | La consulta agrupa también por prioridad; el servicio arma las cuatro y el total |

## Bloque E — Solo lectura

| Tarea | R | Test | Rojo correcto | Código |
| :--- | :--- | :--- | :--- | :--- |
| **T12** | R11 | `test_r11_los_reportes_no_cambian_los_tickets` | **Se espera que nazca verde** ([plan, riesgo 1](plan.md#riesgos-y-puntos-detectados)). Se comprueba haciendo que cada reporte, por turno, ejecute la revisión de SLA: tiene que dar rojo las dos veces. Después se restaura | Ninguno |

## Bloque F — Verificación

**T13** — R1 a R12. Sin comportamiento nuevo:

1. Correr los 5 comandos de la [validación](plan.md#validación).
2. Control manual: están los 12 tests de MDA-7 y no se modificó ningún test existente.
3. Subagente `revisor` sobre `git diff MDA-1-cierre-vero...HEAD`, y sus hallazgos en el Registro.
4. Anotar si se corrió el humo con Docker. La casilla del backlog queda sin marcar hasta el cierre.

El README no cambia: esta fase no agrega columnas y no hace falta recrear la base.

---

## Registro de ejecución

Se completa durante la implementación. Anotar cada test que nazca verde, con el motivo.

| Tarea | Test | Resultado del primer intento | Motivo |
| :--- | :--- | :--- | :--- |
| T1 | `test_r12_fechas_en_utc_con_z` | Rojo (la fecha de alta no termina en Z) | Las fechas salían como las devuelve la base, sin zona. Aplicación 172. |
| T2 | `test_r1_abiertos_por_nivel_cuenta_no_cerrados` | Rojo (`assert 404 == 200`) | No existía la ruta. Aplicación 173. |
| T3 | `test_r2_abiertos_por_nivel_devuelve_el_total` | Rojo (`assert None == 0`) | La respuesta no traía `total`. Aplicación 174. |
| T4 | `test_r3_cumplido_si_la_fecha_no_supera_el_vencimiento` | Rojo (`assert 404 == 200`) | No existía la ruta. Aplicación 175. |
| T5 | `test_r4_no_cumplido_si_llego_tarde_o_ya_vencio` | Rojo (`(None, None) == (4, 5)`) | La respuesta no traía `no_cumplidos`. Aplicación 176. |
| T6 | `test_r5_en_plazo_si_no_hay_fecha_y_no_vencio` | Rojo (`(None, None) == (1, 2)`) | La respuesta no traía `en_plazo`. Aplicación 177. |
| T7 | `test_r6_cerrado_sin_respuesta_no_cumple_primera_respuesta` | Rojo (`(0, 0) == (1, 0)`) | El Cerrado sin respuesta contaba como en plazo. Aplicación 178. |
| T8 | `test_r9_sin_vencimiento_no_entra_en_ese_sla` | Rojo (`(5, 6) == (1, 2)`) | Los tickets sin vencimiento contaban como en plazo. Aplicación 179. |
| T9 | `test_r7_porcentaje_con_un_decimal` (3 casos) | Rojo en los 3 (`(None, None) == (66.7, 33.3)`) | La respuesta no traía el porcentaje. Con `round()`, el empate 1 de 16 siguió en rojo (6,2 en lugar de 6,3); verde con `ROUND_HALF_UP`. Aplicación 182. |
| T10 | `test_r8_porcentaje_vacio_si_no_hay_nada_para_medir` | Rojo (`(0.0, 0.0) == (None, None)`) | Devolvía 0 en lugar de vacío. Aplicación 183. |
| T11 | `test_r10_detalle_por_prioridad_siempre_con_las_cuatro` | Rojo (ninguna fila en lugar de cuatro) | La respuesta no traía `por_prioridad`. Aplicación 184. |
| T12 | `test_r11_los_reportes_no_cambian_los_tickets` | **Nació verde** (previsto) | Los reportes solo leen: no hay un rojo honesto. Se comprobó que detecta el error: con cada reporte, por turno, ejecutando la revisión de SLA, dio rojo las dos veces (los tickets cambian). Después se restauró. Aplicación 185. |

### T13 · Verificación y revisión

Los 5 comandos de validación dieron verde antes de la revisión y después de los ajustes (aplicación 185, total 282). Eval de los specs: 100/100. Control manual: están los 12 criterios con test en `tests/test_reportes.py` y no se modificó ningún test existente.

Prueba de humo con Docker: no se corrió. Los reportes quedan sin probar en PostgreSQL.

Hallazgos del subagente `revisor` (base `MDA-1-cierre-vero`). Nada bloquea el merge ni se encontraron errores de cálculo. Se arreglaron dos:

1. El pendiente de MDA-8 en el backlog no nombraba la prueba de los reportes en PostgreSQL. Sumado.
2. En el contexto del spec de MDA-6, la frase original y la nota que la corregía se contradecían. Quedó una sola frase.

| Tema de equipo | Decisión |
| :--- | :--- |
| Con S10, 1999 cumplidos de 2000 se muestra como 100 y 1 de 3000 como 0 | Se acepta: las cantidades que acompañan al porcentaje lo aclaran |
| Carrera entre responder y cerrar, anterior a esta fase: una respuesta guardada justo después del cierre y antes del vencimiento cuenta como cumplida | Se acepta hasta MDA-8 |
