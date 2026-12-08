from pathlib import Path

from news_tags.normalizer import cargar_aliases, construir_mapa_aliases


RAIZ_PROYECTO = Path(__file__).resolve().parents[1]


def test_aliases_configurado() -> None:
    ruta = RAIZ_PROYECTO / "config" / "aliases.json"

    assert ruta.is_file()
    aliases = cargar_aliases(ruta)
    mapa = construir_mapa_aliases(aliases)
    assert mapa.por_forma
    assert not mapa.por_forma.get("no-existe", None)


def test_aliases_vacio_local(tmp_path: Path) -> None:
    ruta = tmp_path / "aliases.json"
    ruta.write_text("{}", encoding="utf-8")

    assert cargar_aliases(ruta) == {}
