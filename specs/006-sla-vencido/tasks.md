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
