from news_tags.counter import procesar_noticias
from news_tags.loader import NoticiaValidada


def n(tags: list[str], title: str = "", subtitle: str = "") -> NoticiaValidada:
    return NoticiaValidada(tags=tags, title=title, subtitle=subtitle)


def test_varias_apariciones_en_title_y_subtitle_y_varias_noticias() -> None:
    resultado = procesar_noticias(
        [
            n(["IA"], "IA IA IA", "IA IA"),
            n([], "IA, IA. IA", "IA IA"),
            n(["IA"], "IA", "IA"),
            n([], "familia", "familiaIA"),
        ],
        {},
    )

    assert resultado.diccionario == {"IA": {"title": 7, "subtitle": 5, "total": 12}}


def test_salida_contiene_tags_observados_con_cero() -> None:
    resultado = procesar_noticias([n(["Rusia", "Rusia", "Europa"])], {})

    assert resultado.diccionario == {
        "Europa": {"title": 0, "subtitle": 0, "total": 0},
        "Rusia": {"title": 0, "subtitle": 0, "total": 0},
    }


def test_entrada_vacia_y_sin_tags() -> None:
    assert procesar_noticias([], {}).diccionario == {}
    assert procesar_noticias([n([], "Rusia", "Rusia")], {}).diccionario == {}


def test_filtro_local_excluye_tags_indicados_con_normalizacion() -> None:
    resultado = procesar_noticias(
        [
            n(
                [
                    "qué",
                    " QUE ",
                    "una",
                    "UNA",
                    "más",
                    "MAS",
                    "años",
                    "AÑOS",
                    "anos",
                    "sobre",
                    "Sobre",
                    "dos",
                    "DOS",
                    "Dos",
                    "primera",
                    "PRIMERA",
                    "electoral",
                    "ELECTORAL",
                    "gobierno",
                    "Gobierno",
                    "GOBIERNO",
                    "política",
                    "Politica",
                    "POLÍTICA",
                    "Rusia",
                    "Rusia una cosa",
                ],
                "qué una más años sobre gobierno política Rusia",
                "que una mas anos años sobre Gobierno Politica Rusia",
            )
        ],
        {},
    )

    assert set(resultado.diccionario) == {"Rusia", "Rusia una cosa"}
    assert resultado.diccionario["Rusia"] == {"title": 1, "subtitle": 1, "total": 2}
    assert resultado.diccionario["Rusia una cosa"] == {"title": 0, "subtitle": 0, "total": 0}
    assert {fila["observed_tag"] for fila in resultado.revision} == {"Rusia", "Rusia una cosa"}


def test_filtro_local_excluye_tags_solo_numericos() -> None:
    resultado = procesar_noticias(
        [
            n(
                ["1", "23", "2024", " 7 ", "001", "Rusia", "Rusia 2024"],
                "1 23 2024 7 001 Rusia",
                "1 23 Rusia",
            )
        ],
        {},
    )

    assert set(resultado.diccionario) == {"Rusia", "Rusia 2024"}
    assert resultado.diccionario["Rusia"] == {"title": 1, "subtitle": 1, "total": 2}
    assert resultado.diccionario["Rusia 2024"] == {"title": 0, "subtitle": 0, "total": 0}
    assert {fila["observed_tag"] for fila in resultado.revision} == {"Rusia", "Rusia 2024"}


def test_filtro_local_excluye_cualquier_tag_con_primera_letra_minuscula() -> None:
    resultado = procesar_noticias(
        [
            n(
                [
                    "dos",
                    "otroTag",
                    "otro tag",
                    "ámbito",
                    "ñandú",
                    "café",
                    "(auxiliar)",
                    "¿qué pasa?",
                    "123 ejemplo",
                    "Rusia",
                    "Una cosa",
                    "Rusia una cosa",
                    "123",
                    "¿Qué pasa?",
                ],
                "",
                "",
            )
        ],
        {},
    )

    assert set(resultado.diccionario) == {"Rusia", "Una cosa", "Rusia una cosa", "¿Qué pasa?"}
    assert {fila["observed_tag"] for fila in resultado.revision} == set(resultado.diccionario)


def test_alias_y_canonica_buscan_sin_duplicar_forma_normalizada() -> None:
    aliases = {
        "Estados Unidos": ["EEUU", "EE. UU.", "EE. UU", "USA", "U.S.A.", "Estados Unidos", "EEUU"],
        "Inteligencia artificial": ["IA", "AI", "Artificial Intelligence"],
        "Guerra Rusia-Ucrania": ["Guerra Rusia - Ucrania", "Guerra de Rusia y Ucrania"],
    }
    resultado = procesar_noticias(
        [
            n(
                ["EEUU", "Estados Unidos", "Estados Unidos"],
                "Estados Unidos EEUU EE. UU. EE. UU USA U.S.A. EEUU",
                "Estados unidos EEUU EE. UU.",
            ),
            n(["IA"], "IA AI Artificial Intelligence IA IA", "inteligencia artificial"),
            n(["Guerra Rusia - Ucrania"], "Guerra Rusia-Ucrania Guerra Rusia - Ucrania", ""),
        ],
        aliases,
    )

    assert resultado.diccionario["Estados Unidos"] == {"title": 7, "subtitle": 3, "total": 10}
    assert resultado.diccionario["Inteligencia artificial"] == {"title": 5, "subtitle": 1, "total": 6}
    assert resultado.diccionario["Guerra Rusia-Ucrania"] == {"title": 2, "subtitle": 0, "total": 2}
    assert "EEUU" not in resultado.diccionario
    assert "Estados unidos" not in resultado.diccionario
    assert "IA" not in resultado.diccionario


def test_alias_observado_crea_una_entrada_canonica() -> None:
    resultado = procesar_noticias(
        [n(["EEUU"]), n(["EE. UU.", "USA"])],
        {"Estados Unidos": ["EEUU", "EE. UU.", "USA"]},
    )

    assert list(resultado.diccionario) == ["Estados Unidos"]
    assert resultado.diccionario["Estados Unidos"] == {"title": 0, "subtitle": 0, "total": 0}


def test_tags_sin_alias_conservan_primera_forma_limpia_y_deduplican_tecnico() -> None:
    resultado = procesar_noticias(
        [
            n(["  Rusia   Ucrania  "], "", ""),
            n(["RUSIA UCRANIA", "Rusia-Ucrania"], "", ""),
            n(["Rusia - Ucrania"], "", ""),  # no equivale a Rusia Ucrania sin guion
            n(["rusia ucrania"], "", ""),
        ],
        {},
    )

    assert resultado.diccionario["Rusia Ucrania"] == {"title": 0, "subtitle": 0, "total": 0}
    assert resultado.diccionario["Rusia-Ucrania"] == {"title": 0, "subtitle": 0, "total": 0}


def test_tags_sin_alias_deduplican_case_accent_y_forma_visible() -> None:
    resultado = procesar_noticias(
        [n(["Rusia", "RUSIA", "Rusia ", " Rusia", "Rúsia", "rusia"])],
        {},
    )

    assert list(resultado.diccionario) == ["Rusia"]
    assert resultado.diccionario["Rusia"] == {"title": 0, "subtitle": 0, "total": 0}


def test_conjunto_salida_solo_desde_tags_no_desde_title_subtitle_aliases() -> None:
    aliases = {"Estados Unidos": ["EEUU"], "Inteligencia artificial": ["IA"]}
    resultado = procesar_noticias(
        [
            n([], "Estados Unidos EEUU IA Rusia", "Inteligencia artificial"),
            n(["Rusia"]),
        ],
        aliases,
    )

    assert list(resultado.diccionario) == ["Rusia"]
    assert resultado.diccionario["Rusia"] == {"title": 1, "subtitle": 0, "total": 1}


def test_conteo_para_etiqueta_conocida_sin_tags_en_noticia_y_global() -> None:
    resultado = procesar_noticias(
        [
            n(["Rusia"], "Rusia", "Rusia"),
            n([], "RUSIA", "Rúsia"),
            n([], "Rusia", "Rusia"),
        ],
        {},
    )

    assert resultado.diccionario["Rusia"] == {"title": 3, "subtitle": 3, "total": 6}


def test_case_accent_space_hyphen_punctuation_matching() -> None:
    resultado = procesar_noticias(
        [
            n(
                ["Rusia-Ucrania", "Estados Unidos", "Inteligencia artificial", "España", "Niño"],
                "RUSIA - UCRANIA, Estados   Unidos. familia España Niño",
                "rusia-ucrania Estados-Unidos",  # Estados-Unidos no equivale a Estados Unidos
            ),
        ],
        {"Estados Unidos": ["EEUU"], "Inteligencia artificial": ["IA"]},
    )

    assert resultado.diccionario["Rusia-Ucrania"]["title"] == 1
    assert resultado.diccionario["Rusia-Ucrania"]["subtitle"] == 1
    assert resultado.diccionario["Estados Unidos"]["title"] == 1
    assert resultado.diccionario["Estados Unidos"]["subtitle"] == 0
    # La canónica `Inteligencia artificial` no aparece; alias `IA` no cuenta dentro de `familia`.
    assert resultado.diccionario["Inteligencia artificial"]["title"] == 0
    assert resultado.diccionario["España"]["title"] == 1
    assert resultado.diccionario["Niño"]["title"] == 1


def test_limites_palabra_frase_completa_y_puntuacion() -> None:
    resultado = procesar_noticias(
        [
            n(["IA", "Rusia", "Unión Europea"], "(IA). IA, IA; IA: IA? IA! IA) ¡IA! xIA IAx IA_ _IA IA2 2IA IAé", ""),
            n(["IA"], "IA-Ucrania IA.IA IA,IA IA;IA IA:IA IA?IA IA!IA IA-IA IA–IA IA—IA", ""),
            n(["Unión Europea"], "UniónEuropea Unión EuropeaX Unión Europea. Unión Europea,", ""),
        ],
        {},
    )

    # `IA` + `IA.` etc. cuentan; no se intenta número exacto aquí salvo checks clave.
    assert resultado.diccionario["IA"]["title"] > 0
    assert "IAx" not in resultado.diccionario
    assert resultado.diccionario["Unión Europea"]["title"] == 2


def test_region_no_se_doble_cuenta_por_varias_formas_pero_canonicos_independientes() -> None:
    resultado = procesar_noticias(
        [n(["Rusia", "Rusia-Ucrania"], "Rusia-Ucrania", "Rusia - Ucrania")],
        {},
    )

    # `Rusia` contiene una palabra dentro de `Rusia-Ucrania`; `Rusia-Ucrania` contiene frase completa.
    assert resultado.diccionario["Rusia"]["title"] == 1
    assert resultado.diccionario["Rusia-Ucrania"]["title"] == 1
    assert resultado.diccionario["Rusia-Ucrania"]["subtitle"] == 1
    # `Rusia` también puede contar dentro de `Rusia - Ucrania`.
    assert resultado.diccionario["Rusia"]["subtitle"] == 1


def test_rusia_dentro_rusia_menos_y_variantes_confirmadas() -> None:
    resultado = procesar_noticias(
        [
            n(
                ["Rusia"],
                "Rusia - Rusia- Rusia -Ucrania Rusia- Ucrania Rusia-Ucrania Rusia - Ucrania Rusia–Ucrania Rusia—Ucrania",
                "Rusia - Rusia - Rusia",
            ),
        ],
        {},
    )

    assert resultado.diccionario["Rusia"]["title"] == 8
    assert resultado.diccionario["Rusia"]["subtitle"] == 3


def test_rusia_menos_tag_no_equivale_a_rusia_menos_ucrania() -> None:
    resultado = procesar_noticias([n(["Rusia -"], "", "")], {})
    assert "Rusia -" in resultado.diccionario
    assert resultado.diccionario["Rusia -"] == {"title": 0, "subtitle": 0, "total": 0}


def test_campos_invalidos_ya_filtrados_y_body_no_influyen() -> None:
    resultado = procesar_noticias(
        [
            n(["Rusia"], "Rusia", "Rusia"),
            n(["Rusia"], "", ""),
        ],
        {},
    )

    assert resultado.diccionario["Rusia"] == {"title": 1, "subtitle": 1, "total": 2}


def test_informe_unreviewed_vacio_y_no_vacio() -> None:
    resultado = procesar_noticias(
        [
            n(["Rusia", "Rusia", " RUSIA ", "Estados Unidos", "EEUU", "España", "Espana"], "", ""),
            n(["Rusia-Ucrania", "Rusia - Ucrania"], "", ""),
        ],
        {"Estados Unidos": ["EEUU"]},
    )

    revision = resultado.revision

    assert [fila["normalized_tag"] for fila in revision] == sorted(
        [fila["normalized_tag"] for fila in revision]
    )
    por_normalizado = {fila["normalized_tag"]: fila for fila in revision}

    assert por_normalizado["rusia"]["observed_tag"] == "Rusia"
    assert por_normalizado["rusia"]["status"] == "unreviewed"
    assert por_normalizado["rusia-ucrania"]["observed_tag"] == "Rusia-Ucrania"
    assert por_normalizado["españa"]["observed_tag"] == "España"
    assert por_normalizado["espana"]["observed_tag"] == "Espana"
    assert len([fila for fila in revision if fila["normalized_tag"] == "rusia"]) == 1
    assert "estados unidos" not in por_normalizado
    assert "eeuu" not in por_normalizado

    vacio = procesar_noticias([n(["Rusia"])], {"Rusia": []})
    assert vacio.revision == []
    assert procesar_noticias([], {}).revision == []


def test_orden_por_total_desc_y_nombre_casefold() -> None:
    resultado = procesar_noticias(
        [
            n(["Zeta", "Rusia", "España", "Alfa"], "Rusia Rusia España zeta alfa", ""),
            n(["Rusia", "España"], "Rusia España", "Rusia España"),
            n(["Alfa"], "", ""),
        ],
        {},
    )

    assert list(resultado.diccionario) == ["Rusia", "España", "Alfa", "Zeta"]


def test_repetible_no_acumula_y_no_usa_resultados_anteriores() -> None:
    noticias = [n(["Rusia"], "Rusia", "Rusia")]

    primero = procesar_noticias(noticias, {})
    segundo = procesar_noticias(noticias, {})

    assert primero == segundo
    assert segundo.diccionario["Rusia"]["total"] == 2
