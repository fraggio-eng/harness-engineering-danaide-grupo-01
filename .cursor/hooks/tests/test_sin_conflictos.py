import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOOKS))
import sin_conflictos  # noqa: E402

CONFLICTO = "<<<<<<< HEAD\nuno\n=======\ndos\n>>>>>>> 14702cb\n"


def git(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "test@example.com")
    git(tmp_path, "config", "user.name", "Test")
    (tmp_path / "app.py").write_text("x = 1\n", encoding="utf-8")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-q", "-m", "inicio")
    return tmp_path


def correr_hook(comando, cwd):
    evento = json.dumps({"command": comando, "cwd": str(cwd)})
    salida = subprocess.run([sys.executable, str(HOOKS / "sin_conflictos.py")], input=evento,
                            capture_output=True, text=True, encoding="utf-8")
    return json.loads(salida.stdout)


# --- Se frena ---

def test_commit_con_marcadores_en_el_stage_se_frena(repo):
    (repo / "app.py").write_text(CONFLICTO, encoding="utf-8")
    git(repo, "add", "app.py")
    respuesta = correr_hook('git commit -m "merge"', repo)
    assert respuesta["permission"] == "deny"
    assert "app.py:1" in respuesta["user_message"]


def test_commit_a_mira_los_modificados_sin_stage(repo):
    (repo / "app.py").write_text(CONFLICTO, encoding="utf-8")
    assert correr_hook('git commit -am "merge"', repo)["permission"] == "deny"


# --- Pasa ---

def test_commit_limpio_pasa(repo):
    (repo / "app.py").write_text("x = 2\n", encoding="utf-8")
    git(repo, "add", "app.py")
    assert correr_hook('git commit -m "cambio"', repo)["permission"] == "allow"


def test_marcadores_fuera_del_commit_no_frenan(repo):
    # Sin -a, un archivo modificado pero no agregado no entra al commit.
    (repo / "app.py").write_text(CONFLICTO, encoding="utf-8")
    (repo / "otro.py").write_text("y = 1\n", encoding="utf-8")
    git(repo, "add", "otro.py")
    assert correr_hook('git commit -m "otro"', repo)["permission"] == "allow"


def test_separador_markdown_no_es_conflicto(repo):
    (repo / "spec.md").write_text("Título\n=======\n\ntexto\n", encoding="utf-8")
    git(repo, "add", "spec.md")
    assert correr_hook('git commit -m "spec"', repo)["permission"] == "allow"


@pytest.mark.parametrize("comando", ["git status", "python -m pytest -q", "git log --oneline"])
def test_lo_que_no_es_commit_pasa_sin_mirar(comando):
    assert sin_conflictos.decidir(comando, ["app.py:1"])[0] == "allow"


def test_si_el_hook_falla_deja_pasar(tmp_path):
    # tmp_path no es un repo git: el hook no puede revisar y falla abierto.
    assert correr_hook('git commit -m "x"', tmp_path)["permission"] == "allow"
