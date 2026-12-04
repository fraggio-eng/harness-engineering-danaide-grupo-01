# AGENTS.md

## Qué es

API de tickets de soporte (SLA y escalamiento). Acuerdos en [constitution.md](constitution.md).

## Dónde está cada cosa

| Ruta | Qué es | Cuándo leerlo |
|------|--------|---------------|
| [constitution.md](constitution.md) | Acuerdos estables (misión, stack, calidad, datos) | Antes de cualquier cambio |
| [specs/backlog.md](specs/backlog.md) | Orden de fases (`MDA-n`) | Al elegir o cerrar una fase |
| `specs/NNN-<slug>/spec.md` | Comportamiento y criterios `R<n>` de la fase | Antes de código; si cambia el comportamiento, primero el spec |
| `specs/NNN-<slug>/plan.md` | Decisiones de implementación de la fase | Al planear o revisar diseño |
| `specs/NNN-<slug>/tasks.md` | Tareas TDD (`T1`…) y trazabilidad a `R<n>` | Al implementar, una tarea por vez |
| `app/` | Código FastAPI (config, db, models, schemas, services, repositories, main) | Al escribir o revisar producción |
| `tests/` | Suite pytest (SQLite); un criterio `R<n>` ≥ un test | Al hacer TDD y antes del PR |
| `.env.example`, `compose.yaml`, `Dockerfile` | Entorno y Compose (API + PostgreSQL) | Al correr local o humo con Docker |
| [README.md](README.md) | Fork del grupo, historias Jira y arranque | Al onboardear o abrir el PR al fork |

## Cómo se corre

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -v
.venv/bin/uvicorn app.main:app --reload   # http://127.0.0.1:8000/docs
docker compose up --build                 # API + PostgreSQL
```

Lint: aún no hay comando en el repo; no inventar uno.

## Cómo trabajamos

- Una rama por fase: `MDA-n-<slug>` (ej. `MDA-1-tickets`).
- Un commit por tarea (`MDA-1 T3: …`); TDD: test → falla → código → suite verde.
- Cada `R<n>` del spec tiene test nombrado `test_r<n>_…` (filtro: `pytest -k r5`).
- El PR va al `main` **del fork** del grupo (no al upstream de clase); otro integrante revisa y mergea.
- Datos solo sintéticos; config por env (ver `.env.example`).

## Qué no se toca

- [constitution.md](constitution.md) sin acuerdo del equipo; el stack vive ahí, no en los specs.
- Secretos o datos reales en el repo; borrado físico de tickets (solo lógico, operaciones).
- Alcance de otras fases (`MDA-2`…`MDA-7`) mientras se trabaja la fase en curso.
- `main` del repo de clase (`deployr-ai/…`) como destino del PR.
