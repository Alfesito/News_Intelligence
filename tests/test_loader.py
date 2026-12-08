from typing import Any

import pytest

from news_tags.loader import (
    FUENTE_URL,
    NoticiaValidada,
    validar_noticias,
)


def test_json_valido_varias_noticias() -> None:
    noticias = validar_noticias(
        [
            {
                "tags": ["Rusia", "Rusia", " RUSIA ", 1, None, "", " "],
                "title": "Rusia en título",
                "subtitle": "Subtítulo",
                "body": "Rusia Rusia",
                "newspaper": "Medio",
                "author": "Autora",
                "url": "https://ejemplo.invalid",
                "image": "imagen.jpg",
                "date": "2026-01-01",
                "hash": "x",
                "scraped_at": "x",
                "extra": {"malformado": True},
            },
            {"tags": ["Europa"], "title": None, "subtitle": 42},
            {"tags": None},
            {},
            {"tags": [], "title": "x", "subtitle": "y", "body": None},
        ]
    )

    assert noticias == [
        NoticiaValidada(
            tags=["Rusia", "Rusia", " RUSIA "],
            title="Rusia en título",
            subtitle="Subtítulo",
        ),
        NoticiaValidada(tags=["Europa"], title="", subtitle=""),
        NoticiaValidada(tags=[], title="", subtitle=""),
        NoticiaValidada(tags=[], title="", subtitle=""),
        NoticiaValidada(tags=[], title="x", subtitle="y"),
    ]


def test_json_valido_lista_vacia() -> None:
    assert validar_noticias([]) == []


@pytest.mark.parametrize(
    "raiz",
    [
        None,
        {},
        "",
        "[]",
        "Rusia",
        "null",
        "true",
        1,
        1.5,
        True,
        False,
        "lista",
        {"tags": []},
    ],
)
def test_rechaza_raiz_no_lista(raiz: Any) -> None:
    with pytest.raises(ValueError, match="raíz|lista"):
        validar_noticias(raiz)


@pytest.mark.parametrize(
    "entrada",
    [
        None,
        "",
        "Rusia",
        1,
        1.5,
        True,
        False,
        [],
        ["Rusia"],
    ],
)
def test_rechaza_entradas_no_objeto(entrada: Any) -> None:
    with pytest.raises(ValueError, match="noticia|objeto|entrada"):
        validar_noticias([entrada])


def test_identifica_indice_noticia_no_objeto() -> None:
    with pytest.raises(ValueError, match="1|índice|entrada"):
        validar_noticias([{}, None])


@pytest.mark.parametrize(
    "campo",
    ["title", "subtitle"],
)
@pytest.mark.parametrize(
    "valor",
    [None, "", 1, 1.5, True, False, [], {}, ["x"], {"x": "y"}],
)
def test_campos_texto_permisivos(campo: str, valor: Any) -> None:
    noticia = {"tags": [], "title": "", "subtitle": ""}
    noticia[campo] = valor

    resultado = validar_noticias([noticia])[0]

    assert getattr(resultado, campo) == ""


@pytest.mark.parametrize("valor", [None, "", "Rusia", 1, 1.5, True, False, {}, {"x": []}])
def test_tags_campo_no_lista(valor: Any) -> None:
    resultado = validar_noticias([{"tags": valor, "title": "x", "subtitle": "y"}])[0]

    assert resultado.tags == []


@pytest.mark.parametrize(
    "valor",
    [None, "", " ", "\t", "\n", "\r", "\u00a0", "\u3000", 1, 1.5, True, False, [], {}],
)
def test_entradas_tags_invalidas_se_ignoran(valor: Any) -> None:
    resultado = validar_noticias(
        [{"tags": ["Rusia", valor, "Europa"], "title": "", "subtitle": ""}]
    )[0]

    assert resultado.tags == ["Rusia", "Europa"]


def test_titulo_y_subtitulo_conservan_espacios_para_matching_pero_no_validan() -> None:
    resultado = validar_noticias(
        [{"tags": ["Rusia"], "title": "  Rusia   Ucrania  ", "subtitle": "\nRusia\t"}]
    )[0]

    assert resultado.title == "  Rusia   Ucrania  "
    assert resultado.subtitle == "\nRusia\t"


def test_fuente_unica_url() -> None:
    assert FUENTE_URL == (
        "https://raw.githubusercontent.com/Alfesito/ES-News-Topics/refs/heads/main/"
        "news_json/noticias_72h.json"
    )
