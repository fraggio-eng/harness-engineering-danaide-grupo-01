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
