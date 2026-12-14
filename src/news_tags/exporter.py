from __future__ import annotations

import csv
import io
import json
import os
from pathlib import Path
import shutil
import tempfile

from news_tags.counter import Contadores, EntradaRevision


CABECERA_DICCIONARIO = ["tag", "title", "subtitle", "total"]
CABECERA_REVISION = ["observed_tag", "normalized_tag", "status"]

NOMBRE_JSON = "tag_dictionary.json"
NOMBRE_CSV = "tag_dictionary.csv"
NOMBRE_REVISION = "tags_to_review.csv"
NOMBRE_TOP20 = "tags_top20.json"
TOP_TAGS = 20


def _ordenado(diccionario: dict[str, Contadores]) -> list[tuple[str, Contadores]]:
    return sorted(
        diccionario.items(),
        key=lambda item: (-item[1]["total"], item[0].casefold()),
    )


def seleccionar_top_n(
    diccionario: dict[str, Contadores],
    n: int = TOP_TAGS,
) -> dict[str, Contadores]:
    """Selecciona los `n` tags más utilizados con el orden determinista del diccionario."""

    return dict(_ordenado(diccionario)[:n])


def serializar_json_diccionario(diccionario: dict[str, Contadores]) -> str:
    """Serializa el dictionary ordenado en JSON UTF-8 legible."""

    ordenado = dict(_ordenado(diccionario))
    return json.dumps(ordenado, ensure_ascii=False, indent=2) + "\n"


def serializar_json_top20(diccionario: dict[str, Contadores], n: int = TOP_TAGS) -> str:
    """Serializa el top `n` de tags más utilizados en JSON UTF-8 legible."""

    return json.dumps(seleccionar_top_n(diccionario, n=n), ensure_ascii=False, indent=2) + "\n"


def serializar_csv_diccionario(diccionario: dict[str, Contadores]) -> str:
    """Serializa el dictionary ordenado con cabecera y escapado CSV."""

    salida = io.StringIO(newline="")
    escritor = csv.writer(salida, lineterminator="\r\n")
    escritor.writerow(CABECERA_DICCIONARIO)

    for nombre, contadores in _ordenado(diccionario):
        escritor.writerow(
            [
                nombre,
                contadores["title"],
                contadores["subtitle"],
                contadores["total"],
            ]
        )

    return salida.getvalue()


def serializar_csv_revision(revision: list[EntradaRevision]) -> str:
    """Serializa el informe `unreviewed`, ordenado por clave normalizada."""

    salida = io.StringIO(newline="")
    escritor = csv.writer(salida, lineterminator="\r\n")
    escritor.writerow(CABECERA_REVISION)

    for entrada in sorted(revision, key=lambda fila: fila["normalized_tag"]):
        escritor.writerow(
            [
                entrada["observed_tag"],
                entrada["normalized_tag"],
                entrada["status"],
            ]
        )

    return salida.getvalue()


def _restaurar(
    rutas: list[Path],
    previos: dict[Path, bytes | None],
    restaurar_dir: Path,
) -> list[Exception]:
    errores: list[Exception] = []

    for indice, ruta in enumerate(reversed(rutas)):
        contenido_previo = previos[ruta]
        try:
            if contenido_previo is None:
                if ruta.exists() or ruta.is_symlink():
                    ruta.unlink()
                continue

            # Restaura bytes previos sin pasar por serialización nueva.
            temporal = restaurar_dir / f"restaurar-{indice}.tmp"
            with temporal.open("wb") as fichero:
                fichero.write(contenido_previo)
                fichero.flush()
                os.fsync(fichero.fileno())
            try:
                os.replace(temporal, ruta)
            except Exception:
                # Último intento sin ocultar el error si la restauración tampoco funciona.
                ruta.write_bytes(contenido_previo)
        except Exception as exc:  # pragma: no cover - rollback defensivo
            errores.append(exc)

    return errores


def exportar_salidas(
    diccionario: dict[str, Contadores],
    revision: list[EntradaRevision],
    directorio_salida: Path,
) -> None:
    """Publica cuatro salidas completas, preservando resultados anteriores ante error."""

    # Toda serialización se completa antes de tocar cualquier output.
    contenidos: list[tuple[Path, bytes]] = []

    salida = Path(directorio_salida)
    contenidos.append(
        (salida / NOMBRE_JSON, serializar_json_diccionario(diccionario).encode("utf-8"))
    )
    contenidos.append(
        (salida / NOMBRE_TOP20, serializar_json_top20(diccionario).encode("utf-8"))
    )
    contenidos.append(
        (
            salida / NOMBRE_CSV,
            serializar_csv_diccionario(diccionario).encode("utf-8-sig"),
        )
    )
    contenidos.append(
        (salida / NOMBRE_REVISION, serializar_csv_revision(revision).encode("utf-8-sig"))
    )

    rutas = [ruta for ruta, _ in contenidos]
    directorio_existia = salida.exists()

    if directorio_existia and not salida.is_dir():
        raise OSError(f"El destino de salida no es un directorio: {salida}")

    # Leer outputs anteriores es parte de la validación previa; no se pisa nada si falla.
    previos: dict[Path, bytes | None] = {}
    for ruta in rutas:
        if ruta.exists() or ruta.is_symlink():
            if not ruta.is_file() and not ruta.is_symlink():
                raise OSError(f"La salida existente no es un fichero: {ruta}")
            previos[ruta] = ruta.read_bytes()
        else:
            previos[ruta] = None

    directorio_creado = not directorio_existia
    salida.mkdir(parents=True, exist_ok=True)

    temporales_dir = Path(tempfile.mkdtemp(prefix=".tmp-tags-", dir=salida))
    temporales: list[Path] = []

    try:
        for indice, (ruta_destino, contenido) in enumerate(contenidos):
            temporal = temporales_dir / f"salida-{indice}.tmp"
            with temporal.open("wb") as fichero:
                fichero.write(contenido)
                fichero.flush()
                os.fsync(fichero.fileno())
            temporales.append(temporal)

        try:
            for (ruta_destino, _), temporal in zip(contenidos, temporales):
                os.replace(temporal, ruta_destino)
        except Exception as exc:
            errores_recuperacion = _restaurar(rutas, previos, temporales_dir)
            if errores_recuperacion:
                raise OSError(
                    "No se ha podido publicar las salidas ni restaurar completamente "
                    f"los resultados anteriores: {errores_recuperacion}"
                ) from exc
            raise
    finally:
        shutil.rmtree(temporales_dir, ignore_errors=True)

        # Si la publicación falla antes de restaurar, el `except` interno lo hace;
        # este bloque limpia temporales sin tocar outputs ya restaurados.
        if directorio_creado:
            try:
                salida.rmdir()
            except OSError:
                pass
