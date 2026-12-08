import pytest

from news_tags.normalizer import limpiar_tag, normalizar_clave


@pytest.mark.parametrize(
    ("original", "esperado"),
    [
        ("Rusia", "rusia"),
        (" RUSIA ", "rusia"),
        ("rusia", "rusia"),
        ("Rúsia", "rusia"),
        ("Rusia  Ucrania", "rusia ucrania"),
        ("Rusia\t\nUcrania", "rusia ucrania"),
        ("Rusia\u00a0-\u3000Ucrania", "rusia-ucrania"),
        ("Rusia - Ucrania", "rusia-ucrania"),
        ("Rusia- Ucrania", "rusia-ucrania"),
        ("Rusia -Ucrania", "rusia-ucrania"),
        ("Rusia-Ucrania", "rusia-ucrania"),
        ("Rusia – Ucrania", "rusia-ucrania"),
        ("Rusia—Ucrania", "rusia-ucrania"),
        ("Rusia‐Ucrania", "rusia-ucrania"),
        ("Rusia‑Ucrania", "rusia-ucrania"),
        ("Rusia‒Ucrania", "rusia-ucrania"),
        ("Rusia―Ucrania", "rusia-ucrania"),
        ("Rusia−Ucrania", "rusia-ucrania"),
        ("Guerra Rusia-Ucrania", "guerra rusia-ucrania"),
        ("Guerra Rusia - Ucrania", "guerra rusia-ucrania"),
        (" Guerra   Rusia-Ucrania ", "guerra rusia-ucrania"),
        ("Estados Unidos", "estados unidos"),
        ("Estados   Unidos", "estados unidos"),
        ("Estados-Unidos", "estados-unidos"),
        ("España", "españa"),
        ("ESPAÑA", "españa"),
        ("Espana", "espana"),
        ("Niño", "niño"),
        ("Nino", "nino"),
        ("á", "a"),
        ("é", "e"),
        ("í", "i"),
        ("ó", "o"),
        ("ú", "u"),
        ("ü", "u"),
        ("Á", "a"),
        ("É", "e"),
        ("Í", "i"),
        ("Ó", "o"),
        ("Ú", "u"),
        ("Ü", "u"),
        ("a\u0301", "a"),
        ("e\u0301", "e"),
    ],
)
def test_normalizar_clave(original: str, esperado: str) -> None:
    assert normalizar_clave(original) == esperado


def test_espana_conserva_ene() -> None:
    assert normalizar_clave("España") == "españa"
    assert normalizar_clave("España") != normalizar_clave("Espana")
    assert normalizar_clave("España") != normalizar_clave("Espana")


def test_ene_no_equivale_a_n() -> None:
    assert normalizar_clave("ñ") != normalizar_clave("n")
    assert normalizar_clave("Niño") != normalizar_clave("Nino")
    assert normalizar_clave("n\u0303") == normalizar_clave("ñ")
    assert normalizar_clave("n\u0303") != normalizar_clave("n")


def test_otra_puntuacion_no_se_normaliza_por_si_sola() -> None:
    for original in [
        "Rusia_Ucrania",
        "Rusia/Ucrania",
        "Rusia.Ucrania",
        "Rusia,Ucrania",
        "Rusia;Ucrania",
        "Rusia:Ucrania",
        "Rusia?Ucrania",
        "Rusia!Ucrania",
        "Rusia(Ucrania)",
        "Rusia[Ucrania]",
        "Rusia{Ucrania}",
        "Rusia\"Ucrania",
        "Rusia'Ucrania",
    ]:
        assert normalizar_clave(original) != normalizar_clave("Rusia Ucrania")
        assert normalizar_clave(original) != normalizar_clave("Rusia-Ucrania")


def test_limpiar_tag_conserva_forma_legible() -> None:
    original = "  Rúsia   RUSIA\tGuerra Rusia-Ucrania  "

    assert limpiar_tag(original) == "Rúsia RUSIA Guerra Rusia-Ucrania"


def test_limpiar_tag_no_aplica_title_ni_cambia_acentos_o_capitalizacion() -> None:
    assert limpiar_tag("  EE. UU.  ") == "EE. UU."
    assert limpiar_tag("IA") == "IA"
    assert limpiar_tag("inteligencia artificial") == "inteligencia artificial"
    assert limpiar_tag("Ñandú") == "Ñandú"
    assert limpiar_tag("Über") == "Über"
