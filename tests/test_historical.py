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
