# Tareas · MDA-6 — SLA vencido: marcar el ticket y escalarlo

Plan de trabajo en TDD (*test → ver fallar → código*) derivado de [plan.md](plan.md), [spec.md](spec.md) y [constitution.md](../../constitution.md).

Un commit por tarea, en orden: cada una depende de la anterior. El test se ve en rojo por la razón indicada antes del código. No se adelanta código de tareas siguientes: por eso algunas dejan una versión mínima que la siguiente completa. Los tests existentes se modifican solo como indica el [plan](plan.md#tests-existentes-que-se-modifican). Salvo aclaración, los tests van en `tests/test_sla_vencido.py`.

## Bloque A — Marcar

| Tarea | R | Test | Rojo correcto | Código |
| :--- | :--- | :--- | :--- | :--- |
| **T1** | R11 | `test_r11_consultar_devuelve_las_dos_marcas`. Se suman las dos marcas a `test_r7_consultar_existente_devuelve_detalle` | El detalle no trae las marcas | Dos columnas booleanas (no nulas, default falso) y los dos campos en `TicketDetalleResponse` |
| **T2** | R1 | `test_r1_revision_marca_primera_respuesta_vencida` | No existe la ruta | `POST /tickets/revision-sla`, que responde `200` con `{}`, y `revisar_sla_en_bd(db, ahora)`. Versión mínima: marca la primera respuesta de todos, sin condición |
| **T3** | R3 | `test_r3_revision_no_toca_tickets_sin_sla_vencido` | Marca tickets que no vencieron | Condición: vencimiento anterior a `ahora` y sin primera respuesta |
| **T4** | R2 | `test_r2_revision_marca_resolucion_vencida_por_separado` | La resolución nunca se marca | Condición de la resolución. Cada marca toma el resultado de su propia condición |
| **T5** | R4 | `test_r4_revision_no_toca_tickets_cerrados` y `test_revision_condicional_no_pisa_un_cierre` (`tests/test_repository_tickets.py`) | Marca tickets Cerrados | El UPDATE excluye Cerrado |

## Bloque B — Escalar en la misma transacción

| Tarea | R | Test | Rojo correcto | Código |
| :--- | :--- | :--- | :--- | :--- |
| **T6** | R5 | `test_r5_primera_marca_sube_un_solo_nivel` | El nivel no cambia | El mismo UPDATE suma `nivel + 1`, todavía sin límites |
| **T7** | R6 | `test_r6_primera_marca_pasa_a_derivado_sin_asignacion_ni_otros_cambios` | El estado y la asignación no cambian | Los valores del escalamiento pasan a una definición común, que usan la revisión y `escalar_ticket_en_bd` |
| **T8** | R7 | `test_r7_nivel_3_solo_se_marca` y `test_revision_marca_y_escala_en_una_transaccion` (`tests/test_repository_tickets.py`) | R7: el ticket pasa a nivel 4. Transacción: con una versión mínima que confirma cada UPDATE por separado, lo del primero queda guardado aunque falle el segundo | Dos UPDATE con condiciones opuestas (nivel menor a 3 o no) y un solo commit al final |
| **T9** | R8 | `test_r8_bloqueado_solo_se_marca` | El Bloqueado pasa a Derivado | «Escalable» exige Abierto, En proceso o Derivado |

## Bloque C — Una sola vez, marcas permanentes y resultado

| Tarea | R | Test | Rojo correcto | Código |
| :--- | :--- | :--- | :--- | :--- |
| **T10** | R9 | `test_r9_ticket_ya_marcado_no_vuelve_a_escalar` | La segunda revisión lo escala de nuevo | «Escalable» exige no tener marcas, y los dos UPDATE alcanzan solo tickets con una marca nueva |
| **T11** | R10 | `test_r10_responder_o_cerrar_conserva_las_marcas` | Al vencer la resolución de un ticket respondido tarde, se borra la marca de primera respuesta | Si la condición no se cumple, la marca conserva su valor |
| **T12** | R12 | `test_r12_revision_devuelve_marcados_y_escalados` | La respuesta no trae las cantidades | La función devuelve las cantidades; esquema de salida con `marcados` y `escalados` |

## Bloque D — Verificación

**T13** — R1 a R12. Sin comportamiento nuevo:

1. Actualizar en el README el aviso de recrear la base: pasa de «anterior a MDA-5» a «anterior a MDA-6».
2. Correr los 5 comandos de la [validación](plan.md#validación).
3. Control manual: están los 12 tests de MDA-6 y el único test existente modificado es el del plan.
4. Subagente `revisor` sobre `git diff MDA-1-cierre-vero...HEAD`, y sus hallazgos en el Registro.
5. Anotar si se corrió el humo con Docker. La casilla del backlog queda sin marcar.

---

## Registro de ejecución

Se completa durante la implementación. Anotar cada test que nazca verde, con el motivo.

| Tarea | Test | Resultado del primer intento | Motivo |
| :--- | :--- | :--- | :--- |
| T1 | `test_r11_consultar_devuelve_las_dos_marcas` | Rojo (`TypeError`: el modelo no tiene la marca) | Faltaban las columnas; `test_r7_consultar_existente_devuelve_detalle` dio rojo por lo mismo. Aplicación 151. |
| T2 | `test_r1_revision_marca_primera_respuesta_vencida` | Rojo (`assert 405 == 200`) | No existía la operación. Da `405` y no `404` porque la ruta `GET /tickets/{ticket_id}` coincide con ese camino. Aplicación 152. |
| T3 | `test_r3_revision_no_toca_tickets_sin_sla_vencido` | Rojo (marcó un ticket en plazo) | La versión mínima marcaba todos. Aplicación 153. |
| T4 | `test_r2_revision_marca_resolucion_vencida_por_separado` | Rojo (`(False, False) == (False, True)`) | La resolución nunca se marcaba. Aplicación 154. |
| T5 | `test_r4_revision_no_toca_tickets_cerrados` y `test_revision_condicional_no_pisa_un_cierre` | Rojo en los dos (marcó un Cerrado) | Faltaba excluir Cerrado. Aplicación 156; total 253. |
| T6 | `test_r5_primera_marca_sube_un_solo_nivel` (6 casos) | Rojo en los 6 (el nivel no cambió) | La revisión solo marcaba. Aplicación 162. |
| T7 | `test_r6_primera_marca_pasa_a_derivado_sin_asignacion_ni_otros_cambios` | Rojo (seguía Abierto) | Solo subía el nivel. Aplicación 163. |
| T8 | `test_r7_nivel_3_solo_se_marca` | Rojo (pasó a nivel 4) | Faltaba el límite de nivel. Aplicación 165. |
| T8 | `test_revision_marca_y_escala_en_una_transaccion` | Rojo (el primer UPDATE quedó guardado) | Se vio con la versión mínima, que confirmaba cada UPDATE por separado. Verde con un solo commit al final. |
| T9 | `test_r8_bloqueado_solo_se_marca` | Rojo (pasó a Derivado) | Faltaba la condición de estado. Aplicación 166; total 263. |
| T10 | `test_r9_ticket_ya_marcado_no_vuelve_a_escalar` | Rojo (la segunda revisión lo llevó a nivel 3) | Faltaba mirar las marcas previas. Aplicación 167. |
| T11 | `test_r10_responder_o_cerrar_conserva_las_marcas` | Rojo (`(False, True) == (True, True)`) | Al vencer la resolución se borraba la marca de primera respuesta. Aplicación 168. |
| T12 | `test_r12_revision_devuelve_marcados_y_escalados` | Rojo (respuesta vacía) | Faltaban las cantidades. Aplicación 169; total 266. |
| T13 | `test_r12_revision_cuenta_la_segunda_marca_sin_escalar` | **Nació verde** | Hallazgo 1 del revisor: el código ya contaba bien desde T12 y faltaba el control. Se comprobó que detecta el error: sin sumar los tickets que solo se marcan, da rojo (`marcados` 0 en lugar de 1). Después se restauró. |
| T13 | `test_escalar_a_mano_un_ticket_ya_marcado` | **Nació verde** | Hallazgo 2 del revisor: el escalamiento manual no cambió en esta fase y faltaba el control. Se comprobó que detecta el error: si el escalamiento manual rechaza tickets marcados, da rojo (`409` en lugar de `200`). Después se restauró. |

### T13 · Verificación y revisión

Los 5 comandos de validación dieron verde antes de la revisión (aplicación 169, total 266) y después de los ajustes (aplicación 171, total 268). Eval de los specs: 100/100. Control manual: están los 12 criterios con test en `tests/test_sla_vencido.py` y el único test existente modificado es el del plan.

Prueba de humo con Docker: no se corrió.

Hallazgos del subagente `revisor` (base `MDA-1-cierre-vero`). Nada bloquea el merge. Se arreglaron tres:

1. Ningún test contaba un ticket ya marcado al que le vence el otro SLA. Sumado.
2. Ningún test escalaba a mano un ticket ya marcado (S6). Sumado.
3. El spec todavía daba los supuestos como pendientes de confirmación. Corregido.

| Tema de equipo | Decisión |
| :--- | :--- |
| Revisión de SLA sin probar en PostgreSQL: UPDATE con `CASE` y dos revisiones simultáneas. Si se bloquean entre sí, la base cancela una, que saldría como error 500 y se puede repetir | Queda anotado en el backlog para MDA-8 |
| Carrera marcar/responder: una respuesta puede quedar en un ticket recién marcado y escalado | Se acepta hasta MDA-8, como dice el plan |
