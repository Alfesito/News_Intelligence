from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from news_tags import cli


RAIZ_PROYECTO = Path(__file__).resolve().parents[1]


def scraped_at_reciente() -> str:
    return datetime.now(timezone.utc).isoformat()


def test_ayuda_cli() -> None:
    entorno = os.environ.copy()
    entorno["PYTHONPATH"] = str(RAIZ_PROYECTO / "src")

    resultado = subprocess.run(
        [sys.executable, "-m", "news_tags", "--help"],
        cwd=RAIZ_PROYECTO,
        env=entorno,
        check=False,
        capture_output=True,
        text=True,
    )

    assert resultado.returncode == 0, resultado.stderr
    assert "news_tags" in resultado.stdout
    assert "--help" in resultado.stdout
    assert "Uso:" in resultado.stdout
    assert "Opciones:" in resultado.stdout
    assert "usage:" not in resultado.stdout
    assert "options:" not in resultado.stdout


def test_cli_procesa_fixture_local_sin_red(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    aliases = tmp_path / "aliases.json"
    aliases.write_text(
        '{"Estados Unidos": ["EEUU"], "Inteligencia artificial": ["IA"], "Rusia": ["RUSIA"]}',
        encoding="utf-8",
    )
    salida = tmp_path / "data"

    noticias = [
        {
            "scraped_at": scraped_at_reciente(),
            "tags": ["EEUU", "IA", "Rusia", "España", "Rusia", 1, None, ""],
            "title": "Estados Unidos EEUU IA Rusia RUSIA España",
            "subtitle": "Estados Unidos IA",
            "body": "no se usa",
        },
        {
            "scraped_at": scraped_at_reciente(),
            "tags": ["Europa", "Unión Europea"],
            "title": "Europa Unión Europea",
            "subtitle": "",
        },
    ]

    monkeypatch.setattr(cli, "cargar_noticias_fuente", lambda: noticias)
    monkeypatch.setattr(cli, "RUTA_ALIASES", aliases)
    monkeypatch.setattr(cli, "RUTA_DATOS", salida)

    codigo = cli.ejecutar([])

    capturado = capsys.readouterr()
    assert codigo == 0, capturado.err
    assert (salida / "tag_dictionary.json").is_file()
    assert (salida / "tags_top30.json").is_file()
    assert (salida / "tag_dictionary.csv").is_file()
    assert (salida / "tags_to_review.csv").is_file()


def test_cli_error_spanish_y_no_toca_outputs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    salida = tmp_path / "data"
    salida.mkdir()
    (tmp_path / "aliases.json").write_text("{}", encoding="utf-8")
    outputs = [
        salida / nombre
        for nombre in [
            "tag_dictionary.json",
            "tags_top30.json",
            "tag_dictionary.csv",
            "tags_to_review.csv",
        ]
    ]
    for ruta in outputs:
        ruta.write_bytes(b"anterior\x00")
    previos = {ruta: ruta.read_bytes() for ruta in outputs}

    def fallar() -> list[dict[str, object]]:
        raise ValueError("fallo simulado")

    monkeypatch.setattr(cli, "cargar_noticias_fuente", fallar)
    monkeypatch.setattr(cli, "RUTA_ALIASES", tmp_path / "aliases.json")
    monkeypatch.setattr(cli, "RUTA_DATOS", salida)

    codigo = cli.ejecutar([])

    capturado = capsys.readouterr()
    assert codigo != 0
    assert "Error" in capturado.err
    assert "fallo simulado" in capturado.err or "No se ha podido" in capturado.err
    for ruta in outputs:
        assert ruta.read_bytes() == previos[ruta]


def test_cli_repetible_no_acumula(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    aliases = tmp_path / "aliases.json"
    aliases.write_text("{}", encoding="utf-8")
    salida = tmp_path / "data"

    raw = [
        {
            "scraped_at": scraped_at_reciente(),
            "tags": ["Rusia"],
            "title": "Rusia",
            "subtitle": "Rusia",
        }
    ]
    monkeypatch.setattr(cli, "cargar_noticias_fuente", lambda: raw)
    monkeypatch.setattr(cli, "RUTA_ALIASES", aliases)
    monkeypatch.setattr(cli, "RUTA_DATOS", salida)

    assert cli.ejecutar([]) == 0
    primero = (salida / "tag_dictionary.json").read_bytes()
    primero_top = (salida / "tags_top30.json").read_bytes()
    assert cli.ejecutar([]) == 0
    segundo = (salida / "tag_dictionary.json").read_bytes()
    segundo_top = (salida / "tags_top30.json").read_bytes()

    assert primero == segundo
    assert primero_top == segundo_top
    assert b'"total": 2' in segundo
    assert b'"total": 4' not in segundo
    assert json.loads(segundo_top) == json.loads(segundo)


def test_cli_omite_noticias_sin_menos_de_24_horas(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    aliases = tmp_path / "aliases.json"
    aliases.write_text("{}", encoding="utf-8")
    salida = tmp_path / "data"
    ahora = datetime.now(timezone.utc)
    noticias = [
        {
            "scraped_at": (ahora - timedelta(hours=1)).isoformat(),
            "tags": ["Rusia"],
            "title": "Rusia",
            "subtitle": "Rusia",
        },
        {
            "scraped_at": (ahora - timedelta(hours=24, seconds=1)).isoformat(),
            "tags": ["Europa", "Rusia"],
            "title": "Europa Rusia",
            "subtitle": "Rusia",
        },
        {
            "scraped_at": (ahora - timedelta(minutes=1)).isoformat(),
            "tags": ["Europa"],
            "title": "",
            "subtitle": "",
        },
        {
            "scraped_at": None,
            "tags": ["Ucrania"],
            "title": "Ucrania",
            "subtitle": "Ucrania",
        },
        {
            "date": (ahora - timedelta(minutes=1)).isoformat(),
            "tags": ["Francia"],
            "title": "Francia",
            "subtitle": "Francia",
        },
    ]

    monkeypatch.setattr(cli, "cargar_noticias_fuente", lambda: noticias)
    monkeypatch.setattr(cli, "RUTA_ALIASES", aliases)
    monkeypatch.setattr(cli, "RUTA_DATOS", salida)

    assert cli.ejecutar([]) == 0

    diccionario = json.loads((salida / "tag_dictionary.json").read_text(encoding="utf-8"))
    assert diccionario["Rusia"] == {"title": 1, "subtitle": 1, "total": 2}
    assert diccionario["Europa"] == {"title": 0, "subtitle": 0, "total": 0}
    assert "Ucrania" not in diccionario
    assert "Francia" not in diccionario
