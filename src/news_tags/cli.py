from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
import sys

from news_tags.counter import procesar_noticias
from news_tags.exporter import exportar_salidas
from news_tags.loader import cargar_noticias_fuente, filtrar_noticias_24h, validar_noticias
from news_tags.normalizer import cargar_aliases


RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
RUTA_ALIASES = RAIZ_PROYECTO / "config" / "aliases.json"
RUTA_DATOS = RAIZ_PROYECTO / "data"


class ParserArgumentosEspanol(argparse.ArgumentParser):
    """Parser mínimo con marco de ayuda en español."""

    def format_usage(self) -> str:
        return f"Uso: {self.prog} [-h]\n"

    def format_help(self) -> str:
        return (
            self.format_usage()
            + "\nGenera un diccionario global de tags desde noticias recientes.\n\n"
            + "Opciones:\n"
            + "  -h, --help  Mostrar esta ayuda y salir.\n"
        )

    def error(self, mensaje: str) -> None:
        self.print_usage(sys.stderr)
        if mensaje.startswith("unrecognized arguments: "):
            mensaje_es = "argumentos no reconocidos: " + mensaje.removeprefix(
                "unrecognized arguments: "
            )
        elif mensaje.startswith("the following arguments are required: "):
            mensaje_es = "faltan argumentos obligatorios: " + mensaje.removeprefix(
                "the following arguments are required: "
            )
        else:
            mensaje_es = mensaje
        self.exit(2, f"Error: {mensaje_es}\n")


def crear_parser() -> argparse.ArgumentParser:
    parser = ParserArgumentosEspanol(
        prog="news_tags",
        description="Genera un diccionario global de tags desde noticias recientes.",
        add_help=False,
    )
    parser.add_argument(
        "-h",
        "--help",
        action="help",
        help="Mostrar esta ayuda y salir.",
    )
    return parser


def ejecutar(argumentos: Sequence[str] | None = None) -> int:
    crear_parser().parse_args(argumentos)

    try:
        aliases = cargar_aliases(RUTA_ALIASES)
        noticias_recientes = filtrar_noticias_24h(cargar_noticias_fuente())
        noticias = validar_noticias(noticias_recientes)
        resultado = procesar_noticias(noticias, aliases)
        exportar_salidas(resultado.diccionario, resultado.revision, RUTA_DATOS)
    except (ValueError, OSError, TypeError) as exc:
        print(
            f"Error al generar el diccionario de tags: {exc}",
            file=sys.stderr,
        )
        return 1

    return 0
