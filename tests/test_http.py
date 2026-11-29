import pytest
import requests

from ecobici import http


def make_response(status):
    response = requests.Response()
    response.status_code = status
    return response


def fake_api(monkeypatch, *statuses):
    calls = []
    answers = iter(statuses)

    def fake_get(url, **kwargs):
        calls.append(url)
        return make_response(next(answers))

    monkeypatch.setattr(http.requests, "get", fake_get)
    monkeypatch.setattr(http.time, "sleep", lambda seconds: None)
    return calls


def test_reintenta_un_error_pasajero(monkeypatch):
    calls = fake_api(monkeypatch, 503, 200)

    assert http.get("https://example.test").status_code == 200
    assert len(calls) == 2


def test_se_rinde_despues_de_tres_intentos(monkeypatch):
    calls = fake_api(monkeypatch, 500, 500, 500)

    with pytest.raises(requests.HTTPError):
        http.get("https://example.test")
    assert len(calls) == 3


def test_no_reintenta_un_404(monkeypatch):
    calls = fake_api(monkeypatch, 404)

    with pytest.raises(requests.HTTPError):
        http.get("https://example.test")
    assert len(calls) == 1
