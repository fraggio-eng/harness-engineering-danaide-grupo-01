import os

DEFAULT_DATABASE_URL = "sqlite:///./mesa_ayuda.db"


def get_database_url() -> str:
    """Devuelve la URL de base de datos desde el entorno o SQLite local por defecto."""
    return os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
