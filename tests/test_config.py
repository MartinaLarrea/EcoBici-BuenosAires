import pytest

from ecobici.config import load_settings

VARIABLES = [
    "CITYBIKES_NETWORK",
    "DATA_DIR",
    "POSTGRES_HOST",
    "POSTGRES_PORT",
    "POSTGRES_DB",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
]


@pytest.fixture(autouse=True)
def entorno_limpio(monkeypatch):
    for name in VARIABLES:
        monkeypatch.delenv(name, raising=False)


def test_usa_valores_por_defecto():
    settings = load_settings(env_file=None)
    assert settings.network == "ecobici-buenos-aires"
    assert settings.warehouse_url is None


def test_lee_variables_de_entorno(monkeypatch):
    monkeypatch.setenv("CITYBIKES_NETWORK", "otra-red")
    assert load_settings(env_file=None).network == "otra-red"


def test_lee_el_archivo_env(tmp_path):
    env = tmp_path / ".env"
    env.write_text("CITYBIKES_NETWORK=desde-archivo\n")
    assert load_settings(env_file=env).network == "desde-archivo"


def test_el_entorno_gana_sobre_el_archivo(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("CITYBIKES_NETWORK=desde-archivo\n")
    monkeypatch.setenv("CITYBIKES_NETWORK", "desde-entorno")
    assert load_settings(env_file=env).network == "desde-entorno"


def test_arma_la_url_de_postgres(monkeypatch):
    monkeypatch.setenv("POSTGRES_USER", "u")
    monkeypatch.setenv("POSTGRES_PASSWORD", "p@ss")
    url = load_settings(env_file=None).warehouse_url
    assert url == "postgresql+psycopg://u:p%40ss@localhost:5432/ecobici"
