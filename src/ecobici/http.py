"""Pedidos HTTP con reintentos."""

import time
from typing import Any

import requests

TRIES = 3
INITIAL_WAIT = 1


def get(url: str, **kwargs: Any) -> requests.Response:
    """Hace un GET y reintenta los errores que suelen ser pasajeros.

    Reintenta problemas de conexión, timeouts, errores 5xx y 429 (demasiados
    pedidos), esperando cada vez el doble. Los demás errores fallan enseguida.
    """
    kwargs.setdefault("timeout", 30)
    for attempt in range(1, TRIES + 1):
        try:
            response = requests.get(url, **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException as error:
            status = getattr(error.response, "status_code", None)
            temporary = status is None or status == 429 or status >= 500
            if not temporary or attempt == TRIES:
                raise
            wait = INITIAL_WAIT * 2 ** (attempt - 1)
            print(f"Intento {attempt} falló ({error}). Reintento en {wait} s")
            time.sleep(wait)
    raise AssertionError("inalcanzable")
