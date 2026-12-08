import json
from pathlib import Path

import pytest

from news_tags.normalizer import (
    MapaAliases,
    cargar_aliases,
    construir_mapa_aliases,
)


def escribir_json(ruta: Path, contenido: str) -> Path:
    ruta.write_text(contenido, encoding="utf-8")
    return ruta


def test_aliases_vacio(tmp_path: Path) -> None:
    ruta = escribir_json(tmp_path / "aliases.json", "{}")

    assert cargar_aliases(ruta) == {}
    assert construir_mapa_aliases({}) == MapaAliases(por_forma={}, formas_por_canonico={})


def test_resuelve_varios_alias_al_mismo_canonico() -> None:
    mapa = construir_mapa_aliases(
        {
            "Estados Unidos": ["EEUU", "EE. UU.", "EE. UU", "USA", "U.S.A.", "Estados Unidos"],
            "Inteligencia artificial": ["IA", "AI", "Artificial Intelligence"],
            "Guerra Rusia-Ucrania": ["Guerra Rusia - Ucrania", "Guerra de Rusia y Ucrania"],
        }
    )

    assert mapa.por_forma["estados unidos"] == "Estados Unidos"
    assert mapa.por_forma["eeuu"] == "Estados Unidos"
    assert mapa.por_forma["ee. uu."] == "Estados Unidos"
    assert mapa.por_forma["ee. uu"] == "Estados Unidos"
    assert mapa.por_forma["usa"] == "Estados Unidos"
    assert mapa.por_forma["u.s.a."] == "Estados Unidos"
    assert mapa.por_forma["ia"] == "Inteligencia artificial"
    assert mapa.por_forma["ai"] == "Inteligencia artificial"
    assert mapa.por_forma["artificial intelligence"] == "Inteligencia artificial"
    assert mapa.por_forma["guerra rusia-ucrania"] == "Guerra Rusia-Ucrania"
    assert mapa.por_forma["guerra de rusia y ucrania"] == "Guerra Rusia-Ucrania"
    assert mapa.formas_por_canonico["Estados Unidos"].count("estados unidos") == 1


def test_busca_forma_canonica_ademas_de_aliases() -> None:
    mapa = construir_mapa_aliases({"Rusia": ["RUSIA", "Rúsia", "Rusia", "Rusia "]})

    assert "rusia" in mapa.formas_por_canonico["Rusia"]
    assert mapa.formas_por_canonico["Rusia"].count("rusia") == 1
    assert mapa.por_forma["rusia"] == "Rusia"


def test_clave_canonica_se_conserva_verbatim_pero_colisiona_normalizada() -> None:
    mapa = construir_mapa_aliases({"  Rusia  Ucrania  ": []})

    assert "  Rusia  Ucrania  " in mapa.formas_por_canonico
    assert mapa.por_forma["rusia ucrania"] == "  Rusia  Ucrania  "


def test_no_fusiona_conceptos_relacionados() -> None:
    mapa = construir_mapa_aliases(
        {
            "Europa": [],
            "Unión Europea": [],
            "Rusia": [],
            "Guerra Rusia-Ucrania": [],
        }
    )

    assert mapa.por_forma["europa"] != mapa.por_forma["union europea"]
    assert mapa.por_forma["rusia"] != mapa.por_forma["guerra rusia-ucrania"]
    assert mapa.por_forma["europa"] == "Europa"
    assert mapa.por_forma["union europea"] == "Unión Europea"


def test_detecta_alias_conflictivo_con_canonicos_distintos() -> None:
    with pytest.raises(ValueError, match="alias.*rusia.*Rusia.*Guerra Rusia-Ucrania"):
        construir_mapa_aliases(
            {
                "Rusia": [],
                "Guerra Rusia-Ucrania": ["Rusia"],
            }
        )


def test_detecta_alias_conflictivo_con_otro_alias() -> None:
    with pytest.raises(ValueError, match="alias.*ia"):
        construir_mapa_aliases(
            {
                "Inteligencia artificial": ["IA"],
                "Otra": ["Ia"],
            }
        )


def test_detecta_colisiones_canonico_canonico() -> None:
    for aliases in [
        {"Rusia": [], "RUSIA": []},
        {"Rusia": [], "Rúsia": []},
        {"Rusia-Ucrania": [], "Rusia - Ucrania": []},
        {"Rusia-Ucrania": [], "Rusia–Ucrania": []},
        {"Guerra Rusia-Ucrania": [], "Guerra Rusia - Ucrania": []},
        {"Estados Unidos": [], "Estados  Unidos": []},
        {"Rusia ": [], "Rusia": []},
    ]:
        with pytest.raises(ValueError, match="canónica|canonical|conflicto|colisión"):
            construir_mapa_aliases(aliases)


def test_detecta_colision_canonico_alias_cruzada() -> None:
    with pytest.raises(ValueError, match="Rusia"):
        construir_mapa_aliases({"Rusia": [], "Otra": ["RUSIA"]})

    with pytest.raises(ValueError, match="Rusia-Ucrania"):
        construir_mapa_aliases({"Rusia-Ucrania": [], "Otra": ["Rusia - Ucrania"]})


def test_acepta_canonico_y_alias_dentro_de_misma_equivalencia() -> None:
    mapa = construir_mapa_aliases({"Rusia": ["Rusia", "RUSIA", "Rusia ", "Rúsia"]})

    assert mapa.formas_por_canonico["Rusia"].count("rusia") == 1


@pytest.mark.parametrize(
    "aliases",
    [
        {"": []},
        {" ": []},
        {"\t": []},
        {"\n": []},
        {"\r": []},
        {"\u00a0": []},
        {"\u3000": []},
        {"Rusia": ""},
        {"Rusia": "RUSIA"},
        {"Rusia": None},
        {"Rusia": {}},
        {"Rusia": [None]},
        {"Rusia": [1]},
        {"Rusia": [1.5]},
        {"Rusia": [True]},
        {"Rusia": [[]]},
        {"Rusia": [{}]},
        {"Rusia": [""]},
        {"Rusia": [" "]},
        {"Rusia": ["\t"]},
        {"Rusia": ["\n"]},
        {"Rusia": ["\r"]},
        {"Rusia": ["\u00a0"]},
        {"Rusia": ["\u3000"]},
        {"Rusia": ["Rusia", 1]},
    ],
)
def test_rechaza_configuracion_invalida(aliases: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        construir_mapa_aliases(aliases)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "contenido",
    [
        "",
        " ",
        "no json",
        "null",
        "[]",
        "\"Rusia\"",
        "1",
        "true",
        "{",
        "{} trailing",
    ],
)
def test_rechaza_json_invalido(tmp_path: Path, contenido: str) -> None:
    ruta = escribir_json(tmp_path / "aliases.json", contenido)

    with pytest.raises(ValueError):
        cargar_aliases(ruta)


def test_rechaza_json_con_nan_infinity(tmp_path: Path) -> None:
    for contenido in ["NaN", "Infinity", "-Infinity", '{"Rusia": [NaN]}']:
        ruta = escribir_json(tmp_path / "aliases.json", contenido)

        with pytest.raises(ValueError):
            cargar_aliases(ruta)


def test_rechaza_aliases_ausente_ilegible(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        cargar_aliases(tmp_path / "no-existe.json")

    ruta = tmp_path / "aliases.json"
    ruta.write_bytes(b"\xff\xfe{}")

    with pytest.raises(ValueError):
        cargar_aliases(ruta)


def test_rechaza_claves_json_duplicadas(tmp_path: Path) -> None:
    ruta = escribir_json(
        tmp_path / "aliases.json",
        '{"Rusia": [], "Rusia": ["RUSIA"]}',
    )

    with pytest.raises(ValueError, match="duplicada"):
        cargar_aliases(ruta)


def test_detecta_duplicados_json_tras_normalizacion(tmp_path: Path) -> None:
    ruta = escribir_json(
        tmp_path / "aliases.json",
        json.dumps({"Rusia": [], "RUSIA": []}, ensure_ascii=False),
    )

    with pytest.raises(ValueError):
        cargar_aliases(ruta) and construir_mapa_aliases(cargar_aliases(ruta))
