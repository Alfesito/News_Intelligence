from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final, TypeAlias, TypedDict

from news_tags.loader import NoticiaValidada
from news_tags.normalizer import (
    construir_mapa_aliases,
    limpiar_tag,
    normalizar_clave,
)


class Contadores(TypedDict):
    title: int
    subtitle: int
    total: int


class EntradaRevision(TypedDict):
    observed_tag: str
    normalized_tag: str
    status: str


AliasCanonico: TypeAlias = str
FormaBusqueda: TypeAlias = str
EntradaDiccionario: TypeAlias = tuple[AliasCanonico, Contadores]


@dataclass
class ResultadoDiccionario:
    diccionario: dict[str, Contadores]
    revision: list[EntradaRevision]


# Filtro local explícito, aplicado a la forma normalizada del tag de salida.
# Además se excluyen todos los tags cuya primera letra sea minúscula y los que
# contienen solo números.
_SOLO_NUMEROS_RE = re.compile(r"^\d+$")
TAGS_EXCLUIDOS: Final[frozenset[str]] = frozenset(
    {
        "que",  # incluye qué/que
        "una",
        "mas",  # incluye más/mas
        "anos",
        "años",
        "sobre",
        "dos",
        "primera",
        "electoral",
        "gobierno",
        "politica",  # incluye política/politica
    }
)


def _contadores_vacios() -> Contadores:
    return {"title": 0, "subtitle": 0, "total": 0}


def _empieza_por_minuscula(texto: str) -> bool:
    """Indica si el primer carácter alfabético está en minúscula."""

    for caracter in texto:
        if caracter.islower():
            return True
        if caracter.isupper():
            return False
    return False


def _tag_excluido(nombre_salida: str) -> bool:
    clave = normalizar_clave(nombre_salida)
    return (
        clave in TAGS_EXCLUIDOS
        or _empieza_por_minuscula(nombre_salida)
        or bool(_SOLO_NUMEROS_RE.fullmatch(nombre_salida.strip()))
    )


def _compilar_patron(formas: list[str]) -> re.Pattern[str]:
    formas_limpias = sorted({forma for forma in formas if forma}, key=len, reverse=True)
    if not formas_limpias:
        return re.compile(r"a^")

    alternativa = "|".join(re.escape(forma) for forma in formas_limpias)
    return re.compile(rf"(?<!\w)(?:{alternativa})(?!\w)")


def _contar(texto: str, patron: re.Pattern[str]) -> int:
    return sum(1 for _ in patron.finditer(texto))


def procesar_noticias(
    noticias: list[NoticiaValidada],
    aliases: dict[str, list[str]],
) -> ResultadoDiccionario:
    """Construye catálogo global, cuenta apariciones y prepara revisión."""

    mapa = construir_mapa_aliases(aliases)
    catalogo: dict[AliasCanonico, Contadores] = {}
    formas_por_salida: dict[AliasCanonico, list[FormaBusqueda]] = {}
    salida_por_clave: dict[FormaBusqueda, AliasCanonico] = {}
    revision_pendiente: dict[FormaBusqueda, EntradaRevision] = {}

    # Primera pasada: inventario de tags realmente observados en `tags`.
    for noticia in noticias:
        for tag_original in noticia.tags:
            tag_limpio = limpiar_tag(tag_original)
            if not tag_limpio:
                continue

            clave_observada = normalizar_clave(tag_limpio)
            if not clave_observada:
                continue

            nombre_canonico = mapa.por_forma.get(clave_observada)
            if nombre_canonico is not None:
                nombre_salida = nombre_canonico
            elif clave_observada in salida_por_clave:
                nombre_salida = salida_por_clave[clave_observada]
            else:
                nombre_salida = tag_limpio

            if _tag_excluido(nombre_salida):
                continue

            if nombre_canonico is not None:
                formas_por_salida[nombre_salida] = list(
                    mapa.formas_por_canonico[nombre_canonico]
                )
            elif clave_observada not in salida_por_clave:
                salida_por_clave[clave_observada] = nombre_salida
                formas_por_salida[nombre_salida] = [clave_observada]
                revision_pendiente[clave_observada] = {
                    "observed_tag": tag_limpio,
                    "normalized_tag": clave_observada,
                    "status": "unreviewed",
                }

            catalogo.setdefault(nombre_salida, _contadores_vacios())

    patrones = {nombre: _compilar_patron(formas) for nombre, formas in formas_por_salida.items()}

    # Segunda pasada: conteo global sobre todos los `title` y `subtitle`.
    for nombre, patron in patrones.items():
        if nombre not in catalogo:
            continue

        contador = catalogo[nombre]
        for noticia in noticias:
            title = normalizar_clave(noticia.title)
            subtitle = normalizar_clave(noticia.subtitle)

            contador["title"] += _contar(title, patron)
            contador["subtitle"] += _contar(subtitle, patron)

    for contador in catalogo.values():
        contador["total"] = contador["title"] + contador["subtitle"]

    diccionario_ordenado = dict(
        sorted(
            catalogo.items(),
            key=lambda item: (-item[1]["total"], item[0].casefold()),
        )
    )
    revision_ordenada = sorted(
        revision_pendiente.values(),
        key=lambda entrada: entrada["normalized_tag"],
    )

    return ResultadoDiccionario(diccionario=diccionario_ordenado, revision=revision_ordenada)
