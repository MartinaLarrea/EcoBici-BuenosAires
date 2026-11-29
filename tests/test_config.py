from ecobici.config import load_settings


def test_usa_valores_por_defecto(monkeypatch):
    monkeypatch.delenv("CITYBIKES_NETWORK", raising=False)
    assert load_settings().network == "ecobici-buenos-aires"


def test_lee_variables_de_entorno(monkeypatch):
    monkeypatch.setenv("CITYBIKES_NETWORK", "otra-red")
    assert load_settings().network == "otra-red"
