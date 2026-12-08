from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from news_tags.loader import (
    FUENTE_URL,
    NoticiaValidada,
    filtrar_noticias_24h,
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
        "data/noticias_72h.json"
    )


def test_filtrar_noticias_24h_solo_conserva_noticias_recientes() -> None:
    ahora = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)

    def noticia(scraped_at: object, tag: str) -> dict[str, object]:
        return {
            "scraped_at": scraped_at,
            "tags": [tag],
            "title": tag,
            "subtitle": tag,
        }

    reciente = noticia((ahora - timedelta(hours=1)).isoformat(), "Rusia")
    reciente_ahora = noticia(ahora.isoformat(), "Actual")
    reciente_z = noticia((ahora - timedelta(minutes=30)).isoformat().replace("+00:00", "Z"), "IA")
    reciente_con_zona = noticia((ahora - timedelta(hours=1)).astimezone(timezone(timedelta(hours=1))).isoformat(), "España")
    antigua = noticia((ahora - timedelta(hours=24, microseconds=1)).isoformat(), "Europa")
    exactamente_24h = noticia((ahora - timedelta(hours=24)).isoformat(), "Ucrania")
    futura = noticia((ahora + timedelta(microseconds=1)).isoformat(), "Francia")
    invalidas = [
        noticia(None, "nula"),
        noticia("", "vacia"),
        noticia("no-es-fecha", "texto"),
        noticia(123, "numero"),
        noticia(True, "booleano"),
        noticia({}, "objeto"),
        noticia([], "lista"),
    ]
    sin_scraped_at = {"tags": ["Ausente"], "title": "Ausente", "subtitle": ""}
    fecha_reciente_pero_scraped_at_antiguo = {
        **antigua,
        "date": (ahora - timedelta(minutes=1)).isoformat(),
    }

    resultado = filtrar_noticias_24h(
        [
            reciente,
            reciente_ahora,
            reciente_z,
            reciente_con_zona,
            antigua,
            exactamente_24h,
            futura,
            *invalidas,
            sin_scraped_at,
            fecha_reciente_pero_scraped_at_antiguo,
        ],
        ahora=ahora,
    )

    assert resultado == [reciente, reciente_ahora, reciente_z, reciente_con_zona]


def test_filtrar_noticias_24h_noticias_excluidas_no_requieren_otros_campos_validos() -> None:
    ahora = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    antigua_malformada = {
        "scraped_at": (ahora - timedelta(days=3)).isoformat(),
        "tags": {"malformado": True},
        "title": {"malformado": True},
        "subtitle": 12,
        "body": None,
    }

    assert filtrar_noticias_24h([antigua_malformada], ahora=ahora) == []


def test_filtrar_noticias_24h_rechaza_raiz_no_lista_y_entradas_no_objeto() -> None:
    ahora = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)

    for raiz in [None, {}, "", "[]", 1, True]:
        with pytest.raises(ValueError, match="raíz|lista"):
            filtrar_noticias_24h(raiz, ahora=ahora)

    for entrada in [None, "", "Rusia", 1, 1.5, True, [], ["Rusia"]]:
        with pytest.raises(ValueError, match="noticia|objeto|entrada"):
            filtrar_noticias_24h([entrada], ahora=ahora)


def test_filtrar_noticias_24h_marca_sin_zona_se_interpreta_como_utc() -> None:
    ahora = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    noticia = {
        "scraped_at": (ahora - timedelta(hours=1)).replace(tzinfo=None).isoformat(),
        "tags": ["Rusia"],
    }

    assert filtrar_noticias_24h([noticia], ahora=ahora) == [noticia]


def test_filtrar_noticias_24h_hora_referencia_sin_zona_se_interpreta_como_utc() -> None:
    ahora = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
    noticia = {"scraped_at": (ahora - timedelta(hours=1)).isoformat()}

    assert filtrar_noticias_24h([noticia], ahora=ahora.replace(tzinfo=None)) == [noticia]
