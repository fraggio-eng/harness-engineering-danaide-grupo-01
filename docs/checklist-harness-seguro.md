# Checklist de harness seguro

Los controles que el harness del grupo hace cumplir, y dónde está cada uno. Es la plantilla del
enunciado del TFI (§3.2): la completa el grupo, y puede sumar filas.

La columna **Dónde está** apunta a algo concreto del repo: un archivo, un hook, un paso del pipeline,
una configuración del fork. Si un control solo está escrito en el `AGENTS.md`, es una instrucción:
decirlo así en «Cómo lo resolvemos».

La columna **Capa** dice dónde vive el control: regla (instrucción), hook (máquina de quien lo
tiene), gate (CI, para todos) o persona.

| Control | Capa | Cómo lo resolvemos | Dónde está |
|---|---|---|---|
| Contexto que ve el agente | Hook + config | Cursor no indexa `.env`, `.env.*` (salvo `.env.example`), `secrets/`, `*.pem` ni `*.key`. El hook `contexto` niega leer esos archivos y las credenciales de herramientas, aunque alguien los nombre. Falla cerrado. En Claude Code, los mismos archivos están en `permissions.deny`. | `.cursorignore`, `.cursor/hooks/contexto.py` (`beforeReadFile`, `failClosed: true`), `.claude/settings.json` |
| Secretos fuera del repo | Gate + hook + regla | La configuración va por variables de entorno: `.env` está en el `.gitignore` y solo se versiona `.env.example`. Gitleaks revisa toda la historia de la rama en cada PR. El hook `comandos` frena `cat .env`. La constitución prohíbe secretos en el repo. | `.gitignore`, `.env.example`, job «Secretos (gitleaks)» en `.github/workflows/gates.yml`, `.cursor/hooks/comandos.py`, `constitution.md` |
| Datos personales y redacción | Hook + regla | Solo datos sintéticos. El hook propio `datos_sinteticos` frena escribir archivos con mails de dominios no reservados o con números con forma de DNI, y el mensaje nunca repite el dato. Falla cerrado. El borrado de tickets es lógico: eso es una instrucción de la constitución. Anonimización: al cerrar, el cliente se reemplaza por un valor anónimo fijo (specs/003-cerrar/spec.md, R7). Pendiente: redacción en logs y textos libres. | `.cursor/hooks/datos_sinteticos.py` (`preToolUse` Write, `failClosed: true`) y sus tests, `constitution.md` («Seguridad y datos») |
| Aislamiento de repositorio y entorno | Config del fork | Un fork por grupo, con una rama por fase (`MDA-n-<slug>`). Los tests corren contra SQLite y el entorno local en `.venv` o Docker Compose, sin servicios compartidos. **Pendiente:** sandbox o devcontainer para el agente (por ahora corre en la máquina de cada persona). | Fork `harness-engineering-danaide-grupo-01`, `compose.yaml`, `Dockerfile`, `tests/conftest.py` |
| Niveles de permiso del agente | Hook | Tres carriles en la terminal. Nunca (deny): push a `main`, push forzado, `--no-verify`, `rm -rf`, `curl \| sh` y tocar un `.env`. Con OK (ask): cualquier otro push. El resto pasa solo. El hook `spec_primero` frena editar código fuera de una rama de fase o sin su spec; falla abierto porque es un freno de equipo. **Pendiente:** revisar los permisos efectivos de los MCP que se conecten (Jira, GitHub): por ahora no hay ninguno configurado en el repo. | `.cursor/hooks/comandos.py` (`beforeShellExecution`, `failClosed: true`), `.cursor/hooks/spec_primero.py`, `.cursor/hooks.json` |
| Revisión humana antes del merge | Persona + regla | Todo cambio entra por PR al `main` del fork: otra persona del grupo lo revisa y lo mergea. Operaciones aprueba el comportamiento e ingeniería el código. El subagente `revisor` da una segunda lectura sin editar. Hoy es una instrucción. **Pendiente:** activar branch protection en `main` con al menos una aprobación. | `constitution.md` («Calidad»), `AGENTS.md`, `.cursor/agents/revisor.md`, configuración del fork (pendiente) |
| Hooks y gates en CI | Hook + gate | Hooks locales: `comandos`, `contexto`, `datos_sinteticos`, `sin_conflictos` y `spec_primero`. El hook propio `sin_conflictos` frena commits con marcadores de conflicto, después de que se commiteó uno en MDA-1. En CI, en cada PR y en cada push a `main`: trazabilidad, eval, gitleaks, ruff y pytest. Los hooks tienen tests. **Pendiente:** marcar los checks de `gates` como obligatorios en el fork. | `.cursor/hooks.json`, `.cursor/hooks/*.py`, `.cursor/hooks/tests/`, `.github/workflows/gates.yml`, `gates/trazabilidad.py` |
| Eval de la calidad del trabajo del agente | Gate + persona | Eval determinista del spec (ids, EARS, tamaño, secciones, sin stack), con un umbral de 70. El spec 001 saca 100/100. La eval mide la forma y la revisión del PR mira el sentido. La skill `cerrar-fase` exige un test por criterio antes de tachar la fase. | `evals/eval_spec.py` (`UMBRAL = 70`), job «Eval de los specs», `.cursor/skills/cerrar-fase/` |

La lente de la ISO/IEC 42001 ayuda a ordenar los controles. El checklist es de buenas prácticas:
queda fuera la política de IA o la auditoría.

## Qué dio rojo y qué hicimos

- **Trazabilidad en MDA-1:** la fase estaba implementada, pero los tests no seguían el formato
  `test_r<n>_...`. Renombramos 16 tests sin tocar sus cuerpos (`specs/001-tickets/cierre.md`).
  Ahora: «MDA-1: tachada, 9 criterios con test».
- **Marcadores de conflicto commiteados** en `MDA-1-tickets`: se resolvieron, y para que no se
  repita sumamos el hook `sin_conflictos`.
- **Tests en CI:** `COMANDO_TESTS` venía vacío, así que el check daba verde sin correr nada. Ahora
  corre `python -m pytest -q`.
