from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


FUENTE_URL = (
    "https://raw.githubusercontent.com/Alfesito/ES-News-Topics/refs/heads/main/data/noticias_72h.json"
)
TIMEOUT_HTTP = 30.0
VENTANA_24H = timedelta(hours=24)


@dataclass
class NoticiaValidada:
    """Contenido permitido de una noticia."""

    tags: list[str]
    title: str
    subtitle: str


def _rechazar_constante_json(valor: str) -> None:
    raise ValueError(f"Constante JSON no válida: {valor}")


def _texto_o_vacio(valor: Any) -> str:
    return valor if isinstance(valor, str) else ""


def _tags_validos(valor: Any) -> list[str]:
    if not isinstance(valor, list):
        return []

    return [tag for tag in valor if isinstance(tag, str) and tag.strip()]


def _a_utc(valor: datetime) -> datetime:
    """Convierte una fecha a UTC; las fechas sin zona se interpretan como UTC."""

    if valor.tzinfo is None:
        return valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(timezone.utc)


def _fecha_utc(valor: Any) -> datetime | None:
    """Lee una marca ISO 8601; devuelve `None` si no puede verificarse."""

    if not isinstance(valor, str) or not valor.strip():
        return None

    texto = valor.strip()
    if texto.endswith(("Z", "z")):
        texto = f"{texto[:-1]}+00:00"

    try:
        fecha = datetime.fromisoformat(texto)
        return _a_utc(fecha)
    except (ValueError, OverflowError, OSError):
        return None


def filtrar_noticias_24h(
    raiz: Any,
    ahora: datetime | None = None,
) -> list[dict[str, Any]]:
    """Conserva noticias con `scraped_at` válido dentro de las últimas 24 horas."""

    if not isinstance(raiz, list):
        raise ValueError("La raíz del JSON de noticias debe ser una lista.")

    referencia = _a_utc(ahora) if ahora is not None else datetime.now(timezone.utc)
    limite_inferior = referencia - VENTANA_24H
    noticias_recientes: list[dict[str, Any]] = []

    for indice, entrada in enumerate(raiz):
        if not isinstance(entrada, dict):
            raise ValueError(
                f"Entrada no válida en noticia índice {indice}: se esperaba objeto."
            )

        scraped_at = _fecha_utc(entrada.get("scraped_at"))
        if scraped_at is None:
            continue
        if limite_inferior < scraped_at <= referencia:
            noticias_recientes.append(entrada)

    return noticias_recientes


def validar_noticias(raiz: Any) -> list[NoticiaValidada]:
    """Valida estructura mínima y conserva solo `tags`, `title`, `subtitle`."""

    if not isinstance(raiz, list):
        raise ValueError("La raíz del JSON de noticias debe ser una lista.")

    noticias: list[NoticiaValidada] = []
    for indice, entrada in enumerate(raiz):
        if not isinstance(entrada, dict):
            raise ValueError(
                f"Entrada no válida en noticia índice {indice}: se esperaba objeto."
            )

        noticias.append(
            NoticiaValidada(
                tags=_tags_validos(entrada.get("tags")),
                title=_texto_o_vacio(entrada.get("title")),
                subtitle=_texto_o_vacio(entrada.get("subtitle")),
            )
        )

    return noticias


def descargar_json(timeout: float = TIMEOUT_HTTP) -> Any:
    """Descarga y decodifica el JSON público único, sin scraping."""

    try:
        with urllib.request.urlopen(FUENTE_URL, timeout=timeout) as respuesta:
            status = getattr(respuesta, "status", 200)
            if status < 200 or status >= 300:
                raise ValueError(
                    f"Respuesta HTTP no correcta al descargar noticias: {status}."
                )
            contenido = respuesta.read()
    except ValueError:
        raise
    except urllib.error.HTTPError as exc:
        raise ValueError(
            f"Respuesta HTTP no correcta al descargar noticias: {exc.code}."
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ValueError(f"Error de red o conexión al descargar noticias: {exc}") from exc

    try:
        texto = contenido.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("No se puede decodificar la fuente de noticias como UTF-8.") from exc

    try:
        return json.loads(texto, parse_constant=_rechazar_constante_json)
    except ValueError as exc:
        raise ValueError(f"JSON inválido en la fuente de noticias: {exc}") from exc


def cargar_noticias_fuente() -> list[dict[str, Any]]:
    """Descarga la fuente y devuelve la lista bruta de noticias."""

    datos = descargar_json()
    if not isinstance(datos, list):
        raise ValueError("La raíz del JSON de noticias debe ser una lista.")
    return datos
