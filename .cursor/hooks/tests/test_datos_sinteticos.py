"""Tests del hook datos_sinteticos, un criterio H<n> por grupo.

Todos los datos son inventados. Este archivo está en EXCEPTUADOS (H6): sin esa excepción, el hook
frenaría la escritura de sus propios casos de prueba.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOOKS))
import datos_sinteticos  # noqa: E402

RUTA_DE_CODIGO = "app/services.py"
MAIL_REAL = "ana.gomez@correo-corporativo.com.ar"


def decidir(texto, ruta=RUTA_DE_CODIGO):
    return datos_sinteticos.decidir([texto], [ruta])


def correr(entrada):
    resultado = subprocess.run([sys.executable, str(HOOKS / "datos_sinteticos.py")], input=entrada,
                               capture_output=True, text=True)
    return json.loads(resultado.stdout)


# H1: mail de un dominio que no es de ejemplo -> deny, y dice qué dato encontró

@pytest.mark.parametrize("texto", [
    f'CLIENTE = "{MAIL_REAL}"',
    "Escribir a soporte.nivel2@mesa-ayuda-demo.com.ar por el ticket",
    "contacto: juan.perez@proveedor-ficticio.net",
])
def test_h1_mail_de_dominio_real_frena(texto):
    permiso, motivo = decidir(texto)
    assert permiso == "deny"
    assert "mail" in motivo.lower()


def test_h1_un_mail_real_entre_mails_de_ejemplo_frena():
    assert decidir(f"ana@example.com, {MAIL_REAL}, ops@example.org")[0] == "deny"


# H2: dominios reservados -> allow

@pytest.mark.parametrize("mail", [
    "ana.gomez@example.com",
    "soporte@example.org",
    "operaciones@example.net",
    "cliente@empresa.test",
    "cliente@mesa-de-ayuda.example",
    "nadie@dominio.invalid",
])
def test_h2_mail_de_dominio_reservado_pasa(mail):
    assert decidir(f'CLIENTE = "{mail}"') == ("allow", "")


@pytest.mark.parametrize("mail", ["ana@example.com.ar", "ana@notexample.com", "ana@empresa.testing"])
def test_h2_dominio_que_solo_se_parece_a_uno_reservado_frena(mail):
    assert decidir(f'CLIENTE = "{mail}"')[0] == "deny"


# H3: número con forma de DNI -> deny

@pytest.mark.parametrize("texto", [
    'documento = "30.123.456"',
    'documento = "3.123.456"',
    "Cliente con DNI 30123456",
    "Cliente con DNI: 30123456",
    "cliente con dni 30123456",
])
def test_h3_numero_con_forma_de_dni_frena(texto):
    assert decidir(texto)[0] == "deny"


# H4: textos que solo se parecen a esos datos -> allow

@pytest.mark.parametrize("texto", [
    "@pytest.mark.skip",
    '@pytest.mark.skip(reason="pendiente")',
    "import pytest\n@pytest.mark.skip\ndef test_x():\n    pass",
    'codigo = "linea\\n@pytest.mark.skip"',
])
def test_h4_decorador_de_pytest_no_es_un_mail(texto):
    assert decidir(texto) == ("allow", "")


@pytest.mark.parametrize("texto", [
    "numero = 30123456",
    "ticket_id = 30123456",
    'id = "00000000-0000-0000-0000-000000000000"',
    "monto = 15000.50",
    "total = 30123456",
    'fecha = "2026-12-16"',
    'fecha = "16/12/2026"',
    'fecha = "16.12.2026"',
])
def test_h4_numeros_sin_forma_de_dni_pasan(texto):
    assert decidir(texto) == ("allow", "")


# H5: si el script falla -> deny (falla cerrado)

def test_h5_json_roto_por_stdin_falla_cerrado():
    assert correr("{roto")["permission"] == "deny"


# H6: el archivo de tests del hook está exceptuado

def test_h6_archivo_de_tests_del_hook_esta_en_exceptuados():
    assert ".cursor/hooks/tests/test_datos_sinteticos.py" in datos_sinteticos.EXCEPTUADOS


def test_h6_escribir_los_tests_del_hook_pasa_aunque_tengan_datos():
    assert decidir(f"{MAIL_REAL} y DNI 30123456", ".cursor/hooks/tests/test_datos_sinteticos.py") == ("allow", "")


def test_h6_otro_archivo_de_tests_no_esta_exceptuado():
    assert decidir(MAIL_REAL, ".cursor/hooks/tests/test_hooks.py")[0] == "deny"


# Casos completos por stdin, como recibe el evento Cursor

def test_h1_por_stdin_frena_y_explica():
    evento = {"tool_name": "Write",
              "tool_input": {"file_path": "app/clientes.py", "content": f'MAIL = "{MAIL_REAL}"'}}
    salida = correr(json.dumps(evento))
    assert salida["permission"] == "deny"
    assert "mail" in salida["user_message"].lower()


def test_h2_por_stdin_deja_pasar():
    evento = {"tool_name": "Write",
              "tool_input": {"file_path": "app/clientes.py", "content": 'MAIL = "ana.gomez@example.com"'}}
    assert correr(json.dumps(evento))["permission"] == "allow"
