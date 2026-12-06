from datetime import date
from types import SimpleNamespace

import pytest
import requests

from ecobici import historical


def test_baja_el_mes_una_sola_vez(monkeypatch, tmp_path):
    urls = []

    def fake_get(url, **kwargs):
        urls.append(url)
        return SimpleNamespace(content=b"datos")

    monkeypatch.setattr(historical.http, "get", fake_get)

    first = historical.download_month(2026, 9, "red", tmp_path)
    second = historical.download_month(2026, 9, "red", tmp_path)

    assert first == second
    assert first.read_bytes() == b"datos"
    assert urls == [f"{historical.BASE_URL}/2026/202609-red-stats.parquet"]


def test_si_la_descarga_falla_no_queda_archivo(monkeypatch, tmp_path):
    def fake_get(url, **kwargs):
        raise requests.ConnectionError("sin red")

    monkeypatch.setattr(historical.http, "get", fake_get)

    with pytest.raises(requests.ConnectionError):
        historical.download_month(2026, 9, "red", tmp_path)
    assert not list(tmp_path.rglob("*.parquet"))


def _http_error(status):
    response = requests.Response()
    response.status_code = status
    return requests.HTTPError(response=response)


def test_saltea_el_mes_que_todavia_no_esta_publicado(monkeypatch, tmp_path):
    def fake_get(url, **kwargs):
        if "202611" in url:
            raise _http_error(404)
        return SimpleNamespace(content=b"datos")

    monkeypatch.setattr(historical.http, "get", fake_get)

    paths = historical.download_available(
        date(2026, 10, 1), date(2026, 12, 6), "red", tmp_path
    )

    assert [p.name for p in paths] == ["202610-red-stats.parquet"]


def test_otros_errores_http_no_se_ocultan(monkeypatch, tmp_path):
    def fake_get(url, **kwargs):
        raise _http_error(403)

    monkeypatch.setattr(historical.http, "get", fake_get)

    with pytest.raises(requests.HTTPError):
        historical.download_available(
            date(2026, 10, 1), date(2026, 11, 5), "red", tmp_path
        )


def test_cruza_el_cambio_de_anio(monkeypatch, tmp_path):
    monkeypatch.setattr(
        historical.http, "get", lambda url, **kwargs: SimpleNamespace(content=b"x")
    )

    paths = historical.download_available(
        date(2026, 12, 1), date(2027, 2, 10), "red", tmp_path
    )

    assert [p.name[:6] for p in paths] == ["202612", "202701"]
