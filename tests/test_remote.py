import json
from typing import Any
from urllib.error import HTTPError, URLError

import pytest

from news_tags import loader
from news_tags.loader import FUENTE_URL, cargar_noticias_fuente, descargar_json


class RespuestaFalsa:
    def __init__(self, contenido: str, status: int = 200) -> None:
        self.contenido = contenido
        self.status = status

    def read(self) -> bytes:
        return self.contenido.encode("utf-8")

    def __enter__(self) -> "RespuestaFalsa":
        return self

    def __exit__(self, *_: object) -> None:
        return None


def test_descargar_json_respuesta_valida_timeout_url_unica(monkeypatch: pytest.MonkeyPatch) -> None:
    llamadas: list[tuple[str, float]] = []

    def urlopen_falso(url: str, timeout: float) -> RespuestaFalsa:
        llamadas.append((url, timeout))
        return RespuestaFalsa('[{"tags": []}]')

    monkeypatch.setattr(loader.urllib.request, "urlopen", urlopen_falso)

    assert descargar_json(timeout=12) == [{"tags": []}]
    assert llamadas == [(FUENTE_URL, 12)]


def test_descargar_json_lista_vacia(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(loader.urllib.request, "urlopen", lambda _url, timeout: RespuestaFalsa("[]"))

    assert descargar_json() == []


def test_descargar_json_rechaza_json_invalido(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(loader.urllib.request, "urlopen", lambda _url, timeout: RespuestaFalsa("no json"))

    with pytest.raises(ValueError, match="JSON"):
        descargar_json()


def test_descargar_json_rechaza_nan_infinity(monkeypatch: pytest.MonkeyPatch) -> None:
    for contenido in ["NaN", "Infinity", "-Infinity", "[NaN]", '{"x": Infinity}']:
        monkeypatch.setattr(loader.urllib.request, "urlopen", lambda _url, timeout, c=contenido: RespuestaFalsa(c))

        with pytest.raises(ValueError, match="JSON"):
            descargar_json()


def test_descargar_json_rechaza_http_status_no_correcto(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(loader.urllib.request, "urlopen", lambda _url, timeout: RespuestaFalsa("[]", status=500))

    with pytest.raises(ValueError, match="HTTP|respuesta"):
        descargar_json()


def test_descargar_json_http_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def urlopen_falso(_url: str, timeout: float) -> RespuestaFalsa:
        raise HTTPError(FUENTE_URL, 404, "No encontrado", hdrs=None, fp=None)

    monkeypatch.setattr(loader.urllib.request, "urlopen", urlopen_falso)

    with pytest.raises(ValueError, match="HTTP|respuesta"):
        descargar_json()


def test_descargar_json_url_error_timeout_red(monkeypatch: pytest.MonkeyPatch) -> None:
    def urlopen_falso(_url: str, timeout: float) -> RespuestaFalsa:
        raise URLError("fallo de red")

    monkeypatch.setattr(loader.urllib.request, "urlopen", urlopen_falso)

    with pytest.raises(ValueError, match="red|conexión|timeout"):
        descargar_json()


def test_cargar_noticias_fuente_usa_fuente_unica(monkeypatch: pytest.MonkeyPatch) -> None:
    recibido: list[Any] = []

    def descargar_falso() -> list[dict[str, object]]:
        recibido.append(FUENTE_URL)
        return [{"tags": []}]

    monkeypatch.setattr(loader, "descargar_json", descargar_falso)

    assert cargar_noticias_fuente() == [{"tags": []}]
    assert recibido == [FUENTE_URL]


def test_descargar_json_decodifica_utf8(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        loader.urllib.request,
        "urlopen",
        lambda _url, timeout: RespuestaFalsa(json.dumps([{"title": "España", "subtitle": "Niño ñ ü"}], ensure_ascii=False)),
    )

    assert descargar_json() == [{"title": "España", "subtitle": "Niño ñ ü"}]
