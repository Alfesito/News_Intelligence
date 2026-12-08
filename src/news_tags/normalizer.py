from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any


# Variantes Unicode de guion contempladas por la especificación.
GUIONES = ("-", "‐", "‑", "‒", "–", "—", "―", "−")
_ESPACIO_RE = re.compile(r"\s+")
_ESPACIO_GUION_RE = re.compile(r"\s*-\s*")


@dataclass
class MapaAliases:
    """Índices construidos a partir de aliases canónicos explícitos."""

    por_forma: dict[str, str]
    formas_por_canonico: dict[str, list[str]]


def _quitar_marcas_diacriticas(texto: str) -> str:
    """Elimina marcas diacríticas, conservando `ñ` y `Ñ`."""

    salida: list[str] = []
    for caracter in texto:
        if caracter in {"ñ", "Ñ"}:
            salida.append(caracter)
            continue

        descompuesto = unicodedata.normalize("NFKD", caracter)
        salida.extend(parte for parte in descompuesto if not unicodedata.combining(parte))

    return "".join(salida)


def normalizar_clave(texto: str) -> str:
    """Normaliza una frase para comparación sin cambiar su forma legible."""

    if not isinstance(texto, str):
        raise TypeError("El texto a normalizar debe ser una cadena.")

    normalizado = unicodedata.normalize("NFKC", texto).casefold()
    normalizado = unicodedata.normalize("NFKC", normalizado)
    normalizado = _quitar_marcas_diacriticas(normalizado)
    normalizado = _ESPACIO_RE.sub(" ", normalizado.strip())

    for guion in GUIONES:
        normalizado = normalizado.replace(guion, "-")

    normalizado = _ESPACIO_GUION_RE.sub("-", normalizado)
    return normalizado


def limpiar_tag(texto: str) -> str:
    """Limpia bordes y espacios repetidos sin alterar la grafía original."""

    if not isinstance(texto, str):
        raise TypeError("El tag debe ser una cadena.")

    return _ESPACIO_RE.sub(" ", texto.strip())


def _rechazar_clave_duplicada(pares: list[tuple[str, Any]]) -> dict[str, Any]:
    resultado: dict[str, Any] = {}
    for clave, valor in pares:
        if clave in resultado:
            raise ValueError(f"Clave JSON duplicada en aliases: {clave!r}")
        resultado[clave] = valor
    return resultado


def _rechazar_constante_json(valor: str) -> None:
    raise ValueError(f"Constante JSON no válida: {valor}")


def cargar_aliases(ruta: Path) -> dict[str, list[str]]:
    """Carga `aliases`, rechaza JSON inválido y claves duplicadas."""

    try:
        contenido = ruta.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"No se puede leer la configuración de aliases: {ruta}") from exc

    try:
        datos = json.loads(
            contenido,
            object_pairs_hook=_rechazar_clave_duplicada,
            parse_constant=_rechazar_constante_json,
        )
    except ValueError as exc:
        if "duplicada" in str(exc):
            raise ValueError(str(exc)) from exc
        raise ValueError(f"JSON inválido en aliases: {exc}") from exc

    if not isinstance(datos, dict):
        raise ValueError("La configuración de aliases debe contener un objeto JSON.")

    return datos


def construir_mapa_aliases(aliases: dict[str, list[str]]) -> MapaAliases:
    """Valida aliases y construye mapas normalizados sin fusionar conceptos."""

    if not isinstance(aliases, dict):
        raise ValueError("Aliases debe ser un objeto canónico -> lista de aliases.")

    por_forma: dict[str, str] = {}
    formas_por_canonico: dict[str, list[str]] = {}

    for canonico, lista_alias in aliases.items():
        if not isinstance(canonico, str) or not normalizar_clave(canonico):
            raise ValueError("La clave canónica de aliases no puede estar vacía.")
        if not isinstance(lista_alias, list):
            raise ValueError(f"La clave canónica {canonico!r} debe tener una lista de aliases.")

        clave_canonica = normalizar_clave(canonico)
        formas_originales: list[tuple[str, bool]] = [(canonico, True)]
        formas_originales.extend((alias, False) for alias in lista_alias)

        for posicion, (forma, es_canonico) in enumerate(formas_originales):
            if posicion > 0 and (not isinstance(forma, str) or not forma.strip()):
                raise ValueError(f"Alias no textual o vacío en {canonico!r}.")
            if not isinstance(forma, str):
                raise ValueError(f"Alias no textual en {canonico!r}.")

            clave = normalizar_clave(forma)
            if not clave:
                raise ValueError(f"Forma vacía en {canonico!r}.")

            anterior = por_forma.get(clave)
            if anterior is None:
                por_forma[clave] = canonico
            elif anterior == canonico:
                # Duplicado técnico dentro de la misma equivalencia.
                pass
            elif es_canonico:
                raise ValueError(
                    "Conflicto de clave canónica "
                    f"{forma!r}: forma normalizada {clave!r} en conflicto entre "
                    f"claves canónicas {anterior!r} y {canonico!r}."
                )
            else:
                raise ValueError(
                    f"Conflicto de alias {forma!r}: forma normalizada {clave!r} "
                    f"en conflicto entre claves canónicas {anterior!r} y {canonico!r}."
                )

        formas_canonico: list[str] = []
        for forma in [canonico, *lista_alias]:
            clave = normalizar_clave(forma)  # type: ignore[arg-type]
            if clave not in formas_canonico:
                formas_canonico.append(clave)

        # `clave_canonica` se mantiene explícita para validar que no quede vacía.
        if not clave_canonica:
            raise ValueError("La clave canónica no puede estar vacía.")

        formas_por_canonico[canonico] = formas_canonico

    return MapaAliases(por_forma=por_forma, formas_por_canonico=formas_por_canonico)
