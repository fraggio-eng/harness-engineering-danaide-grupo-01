# MDA-1 · Cierre de la fase: renombrar tests y tachar

Plan para cerrar MDA-1. No agrega comportamiento: alinea los nombres de los tests con los criterios
del [spec](spec.md) para que el gate de trazabilidad (`gates/trazabilidad.py`) dé verde al tachar la fase.

## Por qué

El gate busca, para cada criterio `R<n>` de una fase tachada, un test cuyo nombre empiece con
`test_r<n>_`. Solo cuenta el **primer** número: `test_r3_r4_...` cubre R3, no R4.
Hoy ningún test lleva el número, así que tachar MDA-1 sin renombrar pone el gate en rojo.

## Decisiones

1. **Tests que cubren varios criterios:** se nombran por el criterio principal y no se parten.
   Lo que cubren de más se documenta en el PR.
2. **R5:** lo cubre el test de la base (`test_repository_tickets.py`), que pasa a llamarse `test_r5_...`.
   No se agrega un test nuevo en esta tarea.
3. **Formato del nombre:** `test_r<n>_<acción>_<qué verifica>`.

## Tabla de renombre

| Criterio | Archivo | Nombre actual | Nombre nuevo | También cubre |
|---|---|---|---|---|
| R1 | `tests/test_crear_tickets.py` | `test_crear_ticket_rechaza_campo_faltante` | `test_r1_crear_rechaza_campo_faltante` | — |
| R1 | `tests/test_crear_tickets.py` | `test_crear_ticket_rechaza_campos_con_solo_espacios_nulos_o_tipo_invalido` | `test_r1_crear_rechaza_campos_vacios_nulos_o_tipo_invalido` | — |
| R2 | `tests/test_crear_tickets.py` | `test_crear_ticket_rechaza_prioridad_fuera_de_catalogo_exacto` | `test_r2_crear_rechaza_prioridad_fuera_de_catalogo` | — |
| R3 | `tests/test_crear_tickets.py` | `test_crear_ticket_recorta_espacios_laterales_al_guardar_y_devolver` | `test_r3_crear_recorta_espacios_al_guardar_y_devolver` | — |
| R3 | `tests/test_crear_tickets.py` | `test_crear_ticket_acepta_categoria_libre_no_vacia` | `test_r3_crear_acepta_categoria_libre` | — |
| R4 | `tests/test_crear_tickets.py` | `test_crear_ticket_valido_devuelve_201_y_persiste_valores_iniciales` | `test_r4_crear_valido_asigna_valores_iniciales` | R3, R5 |
| R4 | `tests/test_crear_tickets.py` | `test_crear_ticket_fuerza_valores_iniciales_e_ignora_campos_de_sistema` | `test_r4_crear_ignora_campos_de_sistema` | R5 |
| R5 | `tests/test_repository_tickets.py` | `test_ticket_nuevo_tiene_valores_iniciales_y_sin_vencimiento_sla` | `test_r5_ticket_nuevo_sin_vencimiento_sla` | R4 |
| R6 | `tests/test_crear_tickets.py` | `test_crear_ticket_dos_veces_con_mismos_datos_genera_tickets_distintos` | `test_r6_crear_mismos_datos_genera_tickets_distintos` | — |
| R6 | `tests/test_repository_tickets.py` | `test_crear_dos_tickets_con_mismos_datos_genera_registros_distintos` | `test_r6_repositorio_genera_registros_distintos` | — |
| R7 | `tests/test_consultar_tickets.py` | `test_consultar_ticket_existente_devuelve_detalle_completo` | `test_r7_consultar_existente_devuelve_detalle` | — |
| R8 | `tests/test_consultar_tickets.py` | `test_consultar_ticket_inexistente_o_formato_desconocido_devuelve_404` | `test_r8_consultar_inexistente_devuelve_404` | — |
| R9 | `tests/test_listar_tickets.py` | `test_listar_tickets_ordena_por_prioridad_y_antiguedad` | `test_r9_listar_ordena_por_prioridad_y_antiguedad` | — |
| R9 | `tests/test_listar_tickets.py` | `test_listar_tickets_desempata_misma_prioridad_y_fecha_por_orden_de_alta` | `test_r9_listar_desempata_por_orden_de_alta` | — |
| R9 | `tests/test_listar_tickets.py` | `test_listar_tickets_incluye_campos_requeridos_e_identificador` | `test_r9_listar_incluye_campos_requeridos` | — |
| R9 | `tests/test_listar_tickets.py` | `test_listar_tickets_sin_datos_devuelve_lista_vacia` | `test_r9_listar_sin_datos_devuelve_vacio` | — |

**No se renombran** (no prueban un criterio, prueban la aplicación y el entorno):
`tests/test_humo.py`, `tests/test_app_config.py`, `tests/test_docker_y_e2e.py` y
`test_get_db_entrega_y_cierra_sesion` en `tests/test_repository_tickets.py`.

Total: 16 renombrados, 7 sin tocar, ninguno borrado.

## Pasos y verificación

| Paso | Qué se hace | Cómo se verifica |
|---|---|---|
| 1 | Correr la suite antes de tocar nada | Anotar la cantidad de tests aprobados (línea final de pytest) |
| 2 | Renombrar solo la línea `def` de los 16 tests de la tabla | `git diff` muestra únicamente cambios de nombre: ningún cuerpo, assert ni parametrize cambia |
| 3 | Correr la suite otra vez | Misma cantidad de tests aprobados que en el paso 1, ninguno fallado |
| 4 | Correr `python gates/trazabilidad.py` | Ya no lista criterios "sin test" para MDA-1 |
| 5 | Marcar `[x]` en MDA-1 en `specs/backlog.md` | Solo cambia esa casilla |
| 6 | Correr `python gates/trazabilidad.py` con la fase tachada | Termina sin error (verde) |

No aplica el paso "ver en rojo" de TDD: no hay comportamiento nuevo. Los tests están en verde antes y siguen en verde después.

## Pendiente para la siguiente fase

**Test de persistencia entre sesiones (fila "Persistencia entre llamadas independientes" de [plan.md](plan.md)).**

- El plan nombraba `test_ticket_creado_persiste_en_base_de_datos_entre_sesiones`, pero ese test nunca se escribió:
  no aparece en `tests/` en ningún commit.
- Ningún test actual lo cubre del todo: `test_r7_consultar_existente_devuelve_detalle` crea y consulta en
  requests distintos, pero todos los tests de la API comparten la misma sesión de base (`tests/conftest.py`).
- Se resuelve al empezar la siguiente fase, en una tarea propia con TDD: escribir el test, verlo en rojo
  por la razón correcta si corresponde, y actualizar la fila del plan con el nombre real.
- El nombre sigue el formato `test_r<n>_...` con el criterio principal que se acuerde (cubre R3, R6 y R7).

## Fuera de alcance

- Partir tests o escribir tests nuevos.
- Tocar código de `app/` o el spec.
- Actualizar el `AGENTS.md` (la línea de lint desactualizada queda para otra tarea).
