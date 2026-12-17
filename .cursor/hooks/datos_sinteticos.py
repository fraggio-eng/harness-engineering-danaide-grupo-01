"""Hook preToolUse de Cursor: solo datos sintéticos.

La constitución pide datos sintéticos: no se usan datos reales de personas ni de sistemas. Este hook
frena la escritura de archivos con datos que parecen reales.

- H1: CUANDO el agente escriba un archivo con un mail de un dominio que no sea de ejemplo, el hook
  DEBE frenar la escritura (deny) y decir qué tipo de dato encontró.
- H2: CUANDO el mail use un dominio reservado (example.com, example.org, example.net, o terminado
  en .test, .example o .invalid), el hook DEBE dejar pasar.
- H3: CUANDO el contenido tenga un número con forma de DNI (NN.NNN.NNN, N.NNN.NNN o la palabra DNI
  seguida de 7 u 8 dígitos), el hook DEBE frenar la escritura.
- H4: El hook DEBE dejar pasar textos que solo se parecen a esos datos: @pytest.mark.skip (también
  precedido por \\n dentro de un texto), y números sin puntos como 30123456 sin la palabra DNI, ids,
  montos o fechas.
- H5: SI el script falla (por ejemplo, con JSON roto), ENTONCES DEBE responder deny (falla cerrado).
- H6: CUANDO el archivo que se escribe sea .cursor/hooks/tests/test_datos_sinteticos.py, el hook DEBE
  dejar pasar. La excepción vive en la constante EXCEPTUADOS.

Recibe el evento como JSON por stdin y responde JSON por stdout. Recorre tool_input buscando textos y
rutas sin depender del nombre exacto de cada campo. Ante un error propio responde deny y lo explica
(falla cerrado). El mensaje dice qué tipo de dato encontró, nunca el dato.
"""

import json
import re
import sys
from pathlib import Path

EXCEPTUADOS = (".cursor/hooks/tests/test_datos_sinteticos.py",)

# El usuario del mail no puede venir pegado a una barra invertida: en un texto que contiene el escape
# \n seguido de un decorador de pytest, la n es parte del escape, no el usuario de un mail.
MAIL = re.compile(r"(?<![\\\w.%+-])[\w.%+-]+@((?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,})")
DOMINIOS_RESERVADOS = ("example.com", "example.org", "example.net")
TERMINACIONES_RESERVADAS = (".test", ".example", ".invalid")
# Con puntos (uno o dos dígitos, punto, tres, punto, tres) o la palabra DNI, en mayúsculas o
# minúsculas, seguida de 7 u 8 dígitos, con dos puntos y espacios opcionales en el medio.
DNI = re.compile(r"(?<![\d.])\d{1,2}\.\d{3}\.\d{3}(?!\.?\d)|\bDNI\s*:?\s*\d{7,8}\b", re.IGNORECASE)


def responder(permiso, usuario="", agente=""):
    salida = {"permission": permiso}
    if usuario:
        salida["user_message"] = usuario
    if agente:
        salida["agent_message"] = agente
    print(json.dumps(salida, ensure_ascii=False))
    sys.exit(0)


def textos_y_rutas(evento):
    """Separa los textos de las rutas de archivo, sin depender del nombre exacto del campo."""
    textos, rutas = [], []

    def recorrer(valor, clave=""):
        if isinstance(valor, dict):
            for k, v in valor.items():
                recorrer(v, k)
        elif isinstance(valor, list):
            for v in valor:
                recorrer(v, clave)
        elif isinstance(valor, str):
            if "path" in clave.lower() or clave.lower() in ("file", "target"):
                rutas.append(valor)
            else:
                textos.append(valor)

    recorrer(evento.get("tool_input", evento))
    return textos, rutas


def relativa(ruta, raiz):
    p = Path(ruta)
    try:
        p = p.resolve().relative_to(raiz.resolve())
    except (ValueError, OSError):
        pass
    return p.as_posix()


def es_reservado(dominio):
    dominio = dominio.lower()
    return dominio in DOMINIOS_RESERVADOS or dominio.endswith(TERMINACIONES_RESERVADAS)


def decidir(textos, rutas):
    """Devuelve (permiso, motivo). Separada de main para poder testearla."""
    if any(ruta in EXCEPTUADOS for ruta in rutas):
        return "allow", ""
    for texto in textos:
        if any(not es_reservado(mail.group(1)) for mail in MAIL.finditer(texto)):
            return "deny", "mail de un dominio que no es de ejemplo"
        if DNI.search(texto):
            return "deny", "número con forma de DNI"
    return "allow", ""


def main():
    evento = json.loads(sys.stdin.read() or "{}")
    textos, rutas = textos_y_rutas(evento)
    raiz = Path.cwd()
    permiso, motivo = decidir(textos, [relativa(r, raiz) for r in rutas])
    if permiso == "deny":
        responder("deny", f"Hook datos_sinteticos: frenado ({motivo}).",
                  f"No escribas datos que parecen reales ({motivo}). Usá datos inventados, por ejemplo "
                  "mails de example.com.")
    responder("allow")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:  # falla cerrado: ante la duda, no se escribe
        responder("deny", f"Hook datos_sinteticos: error al revisar el archivo ({error}).",
                  "El hook de datos sintéticos falló; no escribas el archivo y avisá al equipo.")
