import csv
import io
import json
from pathlib import Path

import pytest

from news_tags.exporter import (
    CABECERA_DICCIONARIO,
    CABECERA_REVISION,
    NOMBRE_TOP30,
    TOP_TAGS,
    exportar_salidas,
    seleccionar_top_n,
    serializar_csv_diccionario,
    serializar_csv_revision,
    serializar_json_diccionario,
    serializar_json_top30,
)


DICCIONARIO = {
    "Unión Europea": {"title": 2, "subtitle": 14, "total": 16},
    "Inteligencia artificial": {"title": 5, "subtitle": 9, "total": 14},
    "Rusia - Ucrania": {"title": 1, "subtitle": 0, "total": 1},
}

REVISION = [
    {"observed_tag": "España", "normalized_tag": "espana", "status": "unreviewed"},
    {"observed_tag": "Niño", "normalized_tag": "nino", "status": "unreviewed"},
]


def test_serializar_json_utf8_indentado_y_caracteres_espanoles() -> None:
    contenido = serializar_json_diccionario(DICCIONARIO)

    assert contenido.endswith("\n")
    assert "Unión Europea" in contenido
    assert "España" not in contenido
    assert "\\u" not in contenido
    assert json.loads(contenido) == DICCIONARIO
    assert "\n  \"" in contenido


def test_serializar_csv_diccionario_header_orden_escapado_y_bom() -> None:
    datos = {
        "Rusia": {"title": 1, "subtitle": 0, "total": 1},
        "Nombre, con comas": {"title": 2, "subtitle": 3, "total": 5},
        "Nombre con \"comillas\"": {"title": 0, "subtitle": 0, "total": 0},
        "Salto\nde línea": {"title": 0, "subtitle": 0, "total": 0},
        "Retorno\rde línea": {"title": 0, "subtitle": 0, "total": 0},
        "Separador;": {"title": 0, "subtitle": 0, "total": 0},
        "España ñ ü áéíóú": {"title": 0, "subtitle": 0, "total": 0},
    }

    contenido = serializar_csv_diccionario(datos)

    assert CABECERA_DICCIONARIO == ["tag", "title", "subtitle", "total"]
    assert contenido.startswith("tag,title,subtitle,total")
    lector = list(csv.reader(io.StringIO(contenido)))
    assert lector[0] == CABECERA_DICCIONARIO
    assert any(fila[0] == "Nombre, con comas" for fila in lector)
    assert any(fila[0] == "Nombre con \"comillas\"" for fila in lector)
    assert any(fila[0] == "Salto\nde línea" for fila in lector)
    assert any(fila[0] == "Retorno\rde línea" for fila in lector)
    assert any(fila[0] == "España ñ ü áéíóú" for fila in lector)


def test_serializar_csv_revision_header_orden_escapado_y_vacio() -> None:
    contenido = serializar_csv_revision(
        [
            {"observed_tag": "Nombre, con comas", "normalized_tag": "nombre con comas", "status": "unreviewed"},
            {"observed_tag": "Salto\nlínea", "normalized_tag": "salto linea", "status": "unreviewed"},
            {"observed_tag": "Niño", "normalized_tag": "nino", "status": "unreviewed"},
        ]
    )

    assert CABECERA_REVISION == ["observed_tag", "normalized_tag", "status"]
    lector = list(csv.reader(io.StringIO(contenido)))
    assert lector[0] == CABECERA_REVISION
    assert serializar_csv_revision([]).splitlines()[0] == ",".join(CABECERA_REVISION)
    assert any(fila[0] == "Salto\nlínea" for fila in lector)


def test_serializar_csv_diccionario_vacio() -> None:
    contenido = serializar_csv_diccionario({})

    assert contenido.strip() == ",".join(CABECERA_DICCIONARIO)
    assert serializar_json_diccionario({}) == "{}\n"


def test_seleccionar_top_n_respeta_orden_limite_y_empates() -> None:
    diccionario = {
        "Zeta": {"title": 1, "subtitle": 0, "total": 1},
        "alfa": {"title": 1, "subtitle": 0, "total": 1},
        "Beta": {"title": 1, "subtitle": 0, "total": 1},
        "Mayor": {"title": 2, "subtitle": 1, "total": 3},
        "Cero": {"title": 0, "subtitle": 0, "total": 0},
    }

    top = seleccionar_top_n(diccionario, n=3)

    assert list(top) == ["Mayor", "alfa", "Beta"]
    assert top["alfa"] == {"title": 1, "subtitle": 0, "total": 1}


def test_serializar_json_top30_limita_a_30_y_conserva_formato() -> None:
    diccionario = {
        f"Tag {indice:02d}": {"title": indice, "subtitle": 0, "total": indice}
        for indice in range(40)
    }

    contenido = serializar_json_top30(diccionario)

    assert contenido.endswith("\n")
    assert "\n  \"" in contenido
    assert not contenido.startswith("\ufeff")

    datos = json.loads(contenido)
    assert len(datos) == TOP_TAGS
    assert list(datos)[0] == "Tag 39"
    assert list(datos)[-1] == "Tag 10"
    assert datos["Tag 39"] == {"title": 39, "subtitle": 0, "total": 39}


def test_serializar_json_top30_con_menos_de_top_tags() -> None:
    contenido = serializar_json_top30(DICCIONARIO)
    datos = json.loads(contenido)

    assert list(datos) == list(DICCIONARIO)
    assert datos == DICCIONARIO


def test_exportar_las_cuatro_salidas_utf8_bom_y_top30(tmp_path: Path) -> None:
    salida = tmp_path / "data"

    exportar_salidas(DICCIONARIO, REVISION, salida)

    dictionary_json = salida / "tag_dictionary.json"
    top30_json = salida / NOMBRE_TOP30
    dictionary_csv = salida / "tag_dictionary.csv"
    revision_csv = salida / "tags_to_review.csv"

    assert dictionary_json.is_file()
    assert top30_json.is_file()
    assert dictionary_csv.is_file()
    assert revision_csv.is_file()

    contenido_json = dictionary_json.read_bytes()
    assert not contenido_json.startswith(b"\xef\xbb\xbf")
    assert contenido_json.decode("utf-8") == serializar_json_diccionario(DICCIONARIO)

    contenido_top30 = top30_json.read_bytes()
    assert not contenido_top30.startswith(b"\xef\xbb\xbf")
    assert contenido_top30.decode("utf-8") == serializar_json_top30(DICCIONARIO)
    assert json.loads(contenido_top30) == DICCIONARIO

    contenido_csv = dictionary_csv.read_bytes()
    assert contenido_csv.startswith(b"\xef\xbb\xbf")
    assert contenido_csv.decode("utf-8-sig").startswith("tag,title,subtitle,total")

    contenido_revision = revision_csv.read_bytes()
    assert contenido_revision.startswith(b"\xef\xbb\xbf")
    assert contenido_revision.decode("utf-8-sig").startswith("observed_tag,normalized_tag,status")


def test_exportar_vacio_y_reemplaza_resultado_vacio(tmp_path: Path) -> None:
    salida = tmp_path / "data"

    exportar_salidas(DICCIONARIO, REVISION, salida)
    exportar_salidas({}, [], salida)

    assert json.loads((salida / "tag_dictionary.json").read_text(encoding="utf-8")) == {}
    assert json.loads((salida / NOMBRE_TOP30).read_text(encoding="utf-8")) == {}
    assert (salida / "tag_dictionary.csv").read_bytes().decode("utf-8-sig").strip() == (
        "tag,title,subtitle,total"
    )
    assert (salida / "tags_to_review.csv").read_bytes().decode("utf-8-sig").strip() == (
        "observed_tag,normalized_tag,status"
    )


def test_no_overwriting_si_serializacion_falla(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    salida = tmp_path / "data"
    exportar_salidas(DICCIONARIO, REVISION, salida)
    previos = {
        p: p.read_bytes()
        for p in salida.iterdir()
        if p.is_file()
    }

    def fallar(_: object) -> str:
        raise TypeError("no se puede serializar")

    monkeypatch.setattr("news_tags.exporter.serializar_json_diccionario", fallar)

    with pytest.raises(TypeError):
        exportar_salidas(DICCIONARIO, REVISION, salida)

    for ruta, contenido in previos.items():
        assert ruta.read_bytes() == contenido


def test_no_deja_parciales_ni_mezcla_si_falla_fsync(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    salida = tmp_path / "data"
    exportar_salidas(DICCIONARIO, REVISION, salida)

    rutas = [salida / nombre for nombre in [
        "tag_dictionary.json",
        NOMBRE_TOP30,
        "tag_dictionary.csv",
        "tags_to_review.csv",
    ]]
    previos = {ruta: ruta.read_bytes() for ruta in rutas}

    def fsync_con_fallo(_: int) -> None:
        raise OSError("fallo inyectado de fsync")

    monkeypatch.setattr("news_tags.exporter.os.fsync", fsync_con_fallo)

    with pytest.raises(OSError, match="fsync"):
        exportar_salidas({}, [], salida)

    for ruta in rutas:
        assert ruta.read_bytes() == previos[ruta]


@pytest.mark.parametrize("numero_fallo", [1, 2, 3, 4])
def test_no_deja_parciales_ni_mezcla_si_falla_escritura(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    numero_fallo: int,
) -> None:
    salida = tmp_path / "data"
    exportar_salidas(DICCIONARIO, REVISION, salida)

    rutas = [salida / nombre for nombre in [
        "tag_dictionary.json",
        NOMBRE_TOP30,
        "tag_dictionary.csv",
        "tags_to_review.csv",
    ]]
    previos = {ruta: ruta.read_bytes() for ruta in rutas}

    conteo = {"n": 0}

    replace_original = __import__("os").replace

    def replace_con_fallo(origen: str | Path, destino: str | Path) -> None:
        conteo["n"] += 1
        if conteo["n"] == numero_fallo:
            raise OSError("fallo inyectado de escritura")
        replace_original(origen, destino)

    monkeypatch.setattr("news_tags.exporter.os.replace", replace_con_fallo)

    with pytest.raises(OSError, match="fallo inyectado"):
        exportar_salidas(
            {"Rusia": {"title": 999, "subtitle": 999, "total": 1998}},
            [],
            salida,
        )

    for ruta in rutas:
        assert ruta.read_bytes() == previos[ruta]

    temporales = list(salida.glob("*.tmp")) + list(salida.glob("tmp*"))
    assert temporales == []


def test_no_deja_parciales_ni_mezcla_si_falla_restauracion(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    salida = tmp_path / "data"
    exportar_salidas(DICCIONARIO, REVISION, salida)

    rutas = [salida / nombre for nombre in [
        "tag_dictionary.json",
        NOMBRE_TOP30,
        "tag_dictionary.csv",
        "tags_to_review.csv",
    ]]
    previos = {ruta: ruta.read_bytes() for ruta in rutas}

    replace_original = __import__("os").replace
    estado = {"publicaciones": 0, "restaurando": False}

    def replace_con_fallo_restauracion(origen: str | Path, destino: str | Path) -> None:
        destino_path = Path(destino)
        if not estado["restaurando"]:
            estado["publicaciones"] += 1
            if estado["publicaciones"] == 2:
                estado["restaurando"] = True
                raise OSError("fallo inyectado de publicación")
        elif destino_path.name == "tag_dictionary.json":
            raise OSError("fallo inyectado de restauración")

        replace_original(origen, destino)

    monkeypatch.setattr("news_tags.exporter.os.replace", replace_con_fallo_restauracion)

    with pytest.raises(OSError, match="fallo inyectado"):
        exportar_salidas({}, [], salida)

    for ruta in rutas:
        assert ruta.read_bytes() == previos[ruta]

    temporales = list(salida.glob("*.tmp")) + list(salida.glob("tmp*"))
    assert temporales == []


def test_no_crea_outputs_si_falla_escritura_en_destino_nuevo(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    salida = tmp_path / "data"

    def replace_con_fallo(_: str | Path, __: str | Path) -> None:
        raise OSError("fallo inyectado")

    monkeypatch.setattr("news_tags.exporter.os.replace", replace_con_fallo)

    with pytest.raises(OSError):
        exportar_salidas(DICCIONARIO, REVISION, salida)

    for nombre in ["tag_dictionary.json", NOMBRE_TOP30, "tag_dictionary.csv", "tags_to_review.csv"]:
        assert not (salida / nombre).exists()
