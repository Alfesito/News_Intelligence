import csv
from datetime import datetime, timezone
import json
from pathlib import Path

import pytest

from news_tags import cli


def test_fixture_local_representativo_salidas_conteos_orden_repetible(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    aliases_ruta = tmp_path / "aliases.json"
    aliases_ruta.write_text(
        json.dumps(
            {
                "Estados Unidos": ["EEUU", "EE. UU.", "EE. UU", "USA", "U.S.A."],
                "Inteligencia artificial": ["IA", "AI", "Artificial Intelligence"],
                "Guerra Rusia-Ucrania": ["Guerra Rusia - Ucrania", "Guerra de Rusia y Ucrania"],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    salida = tmp_path / "data"
    scraped_at_reciente = datetime.now(timezone.utc).isoformat()

    noticias = [
        {
            "tags": [
                "Rusia",
                "Rusia",
                " RUSIA ",
                "Rúsia",
                "Estados Unidos",
                "EEUU",
                "Estados Unidos",
                "Inteligencia artificial",
                "IA",
                "España",
                "Espana",
                "Niño",
                "Rusia - Ucrania",
                "Rusia-Ucrania",
                "Rusia -",
                "Rusia -",
            ],
            "title": (
                "Rusia RUSIA Rusia Estados Unidos EEUU EE. UU. IA "
                "Inteligencia artificial España Niño Rusia - Ucrania Rusia-Ucrania Rusia -"
            ),
            "subtitle": "Rusia Estados Unidos IA España Niño Rusia - Ucrania Rusia-Ucrania Rusia -",
            "body": "Rusia Rusia Rusia IA Estados Unidos body no debe contar",
            "newspaper": "Rusia",
            "author": "Rusia",
            "url": "https://ejemplo.invalid/Rusia",
            "date": "Rusia",
            "hash": "Rusia",
            "scraped_at": scraped_at_reciente,
        },
        {
            "scraped_at": scraped_at_reciente,
            "tags": ["Rusia", "Unión Europea", "Europa", "Unión Europea", "Guerra Rusia - Ucrania"],
            "title": "Rusia Unión Europea Europa Rusia - Ucrania Guerra Rusia-Ucrania",
            "subtitle": None,
            "body": "IA Estados Unidos Rusia",
        },
        {
            "scraped_at": scraped_at_reciente,
            "tags": None,
            "title": "Rusia IA familia Rusia_ Rusia2 RusiaX Rusiaé Rusiañ",
            "subtitle": 12,
        },
        {
            "scraped_at": scraped_at_reciente,
            "tags": ["Rusia", None, "", " ", 1, {}, []],
            "title": [],
            "subtitle": {},
        },
    ]

    monkeypatch.setattr(cli, "cargar_noticias_fuente", lambda: noticias)
    monkeypatch.setattr(cli, "RUTA_ALIASES", aliases_ruta)
    monkeypatch.setattr(cli, "RUTA_DATOS", salida)

    assert cli.ejecutar([]) == 0

    dictionary_path = salida / "tag_dictionary.json"
    top30_path = salida / "tags_top30.json"
    csv_path = salida / "tag_dictionary.csv"
    revision_path = salida / "tags_to_review.csv"

    assert dictionary_path.is_file()
    assert top30_path.is_file()
    assert csv_path.is_file()
    assert revision_path.is_file()

    diccionario = json.loads(dictionary_path.read_text(encoding="utf-8"))
    assert diccionario
    assert all(set(valor) == {"title", "subtitle", "total"} for valor in diccionario.values())
    assert all(valor["total"] == valor["title"] + valor["subtitle"] for valor in diccionario.values())

    claves_ordenadas = sorted(
        diccionario,
        key=lambda nombre: (-diccionario[nombre]["total"], nombre.casefold()),
    )
    assert list(diccionario) == claves_ordenadas

    top30 = json.loads(top30_path.read_text(encoding="utf-8"))
    assert list(top30) == claves_ordenadas[:30]
    assert top30 == {k: diccionario[k] for k in claves_ordenadas[:30]}

    with csv_path.open(encoding="utf-8-sig", newline="") as fichero:
        filas_csv = list(csv.DictReader(fichero))
    assert list(filas_csv[0]) == ["tag", "title", "subtitle", "total"]
    assert [fila["tag"] for fila in filas_csv] == list(diccionario)
    assert len(filas_csv) == len(diccionario)

    with revision_path.open(encoding="utf-8-sig", newline="") as fichero:
        filas_revision = list(csv.DictReader(fichero))
    assert list(filas_revision[0]) == ["observed_tag", "normalized_tag", "status"]
    assert [fila["normalized_tag"] for fila in filas_revision] == sorted(
        fila["normalized_tag"] for fila in filas_revision
    )
    assert all(fila["status"] == "unreviewed" for fila in filas_revision)
    normalizados_revision = {fila["normalized_tag"] for fila in filas_revision}
    assert "rusia" in normalizados_revision
    assert len([fila for fila in filas_revision if fila["normalized_tag"] == "rusia"]) == 1
    assert "estados unidos" not in normalizados_revision
    assert "eeuu" not in normalizados_revision
    assert "ia" not in normalizados_revision
    assert "españa" in normalizados_revision
    assert "niño" in normalizados_revision
    assert "union europea" in normalizados_revision
    assert "europa" in normalizados_revision
    assert "espana" in normalizados_revision

    # `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash`, `scraped_at`
    # no pueden crear tags ni inflar contadores.
    assert "no debe contar" not in diccionario
    assert "body" not in diccionario
    assert diccionario["Rusia"]["total"] > 0

    primera = dictionary_path.read_bytes()
    primera_top30 = top30_path.read_bytes()
    primera_csv = csv_path.read_bytes()
    primera_revision = revision_path.read_bytes()

    assert cli.ejecutar([]) == 0

    assert dictionary_path.read_bytes() == primera
    assert top30_path.read_bytes() == primera_top30
    assert csv_path.read_bytes() == primera_csv
    assert revision_path.read_bytes() == primera_revision
