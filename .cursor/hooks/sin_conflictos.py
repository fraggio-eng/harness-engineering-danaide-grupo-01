"""Hook beforeShellExecution de Cursor: no se commitea un conflicto sin resolver.

Regla del grupo: si el agente corre `git commit` y alguno de los archivos que entran al commit tiene
marcadores de conflicto (`<<<<<<< ` o `>>>>>>> ` al principio de una línea), el commit se frena.
Con `git commit -a` también se miran los archivos modificados que no están en el stage.

Nace de un hallazgo real: un merge subió marcadores a app/main.py, requirements.txt y a los specs,
y nada lo frenó. Solo cuentan `<<<<<<< ` y `>>>>>>> `: un `=======` suelto es un título en Markdown.

Recibe el evento como JSON por stdin ({"command": ..., "cwd": ...}) y responde JSON por stdout.
Falla abierto (sin failClosed en hooks.json): es un freno de equipo, no un control de seguridad.
Si el script se rompe, deja pasar el commit; el CI (lint y tests) vuelve a mirar después.
"""
import json
import re
import subprocess
import sys

COMMIT = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?commit\b([^\n;&|]*)")
TODO = re.compile(r"\s(?:-[a-zA-Z]*a[a-zA-Z]*|--all)\b")
MARCADOR = r"^(<<<<<<<|>>>>>>>)( |$)"


def responder(permiso, usuario="", agente=""):
    salida = {"permission": permiso}
    if usuario:
        salida["user_message"] = usuario
    if agente:
        salida["agent_message"] = agente
    sys.stdout.reconfigure(encoding="utf-8")  # en Windows la consola no es UTF-8
    print(json.dumps(salida, ensure_ascii=False))
    sys.exit(0)


def es_commit(comando):
    """Devuelve (es_commit, incluye_no_stageados)."""
    coincidencia = COMMIT.search(comando)
    if not coincidencia:
        return False, False
    return True, bool(TODO.search(" " + coincidencia.group(1)))


def git(args, cwd):
    resultado = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", cwd=cwd or None)
    if resultado.returncode not in (0, 1):  # 1 = git grep sin coincidencias
        raise RuntimeError(resultado.stderr.strip() or f"git {args[0]} falló")
    return resultado.stdout


def buscar_marcadores(cwd, incluye_no_stageados):
    """Lista de 'archivo:línea' con marcadores, en lo que entraría al commit."""
    hallados = []
    stageados = git(["diff", "--cached", "--name-only", "--diff-filter=ACMR"], cwd).splitlines()
    if stageados:
        salida = git(["grep", "--cached", "-n", "-I", "-E", MARCADOR, "--", *stageados], cwd)
        hallados += [":".join(linea.split(":", 2)[:2]) for linea in salida.splitlines()]
    if incluye_no_stageados:
        modificados = git(["diff", "--name-only", "--diff-filter=M"], cwd).splitlines()
        if modificados:
            salida = git(["grep", "-n", "-I", "-E", MARCADOR, "--", *modificados], cwd)
            hallados += [":".join(linea.split(":", 2)[:2]) for linea in salida.splitlines()]
    return sorted(set(hallados))


def decidir(comando, hallados):
    """Devuelve (permiso, motivo). Separada de main para poder testearla."""
    if not es_commit(comando)[0] or not hallados:
        return "allow", ""
    muestra = ", ".join(hallados[:5]) + (" y más" if len(hallados) > 5 else "")
    return "deny", f"marcadores de conflicto sin resolver en {muestra}"


def main():
    evento = json.loads(sys.stdin.read() or "{}")
    comando = evento.get("command", "")
    commit, incluye_no_stageados = es_commit(comando)
    hallados = buscar_marcadores(evento.get("cwd"), incluye_no_stageados) if commit else []
    permiso, motivo = decidir(comando, hallados)
    if permiso == "deny":
        responder("deny", f"Hook sin_conflictos: commit frenado ({motivo}).",
                  f"No commitees todavía: hay {motivo}. Resolvé cada conflicto, sacá los marcadores, "
                  "volvé a agregar los archivos y recién ahí commiteá.")
    responder("allow")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:  # falla abierto: es un freno de equipo
        responder("allow", f"Hook sin_conflictos: no pudo revisar el commit ({error}); lo deja pasar.")
