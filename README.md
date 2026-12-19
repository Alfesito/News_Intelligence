# News Intelligence

## Diccionario global de tags

Funcionalidad `001-tags-dic`: descarga la fuente pública única, conserva las noticias con menos de 24 horas y genera un diccionario determinista de tags.

### Instalación

```bash
python -m pip install -e .
python -m pip install pytest   # solo para pruebas
```

No se añaden dependencias de ejecución. La aplicación usa la biblioteca estándar. En entornos donde `python` no esté disponible, sustituir `python` por `python3`.

### Ejecución

Desde la raíz del proyecto:

```bash
python -m news_tags
```

La URL de origen es única. No se visitan URLs individuales, no se hace scraping de periódicos y no se usan servicios externos, API keys, modelos de IA ni bases de datos.

### Configuración de aliases

`config/aliases.json` contiene un objeto JSON cuya clave es la etiqueta canónica y cuyo valor es una lista de aliases. `{}` significa que no hay aliases.

```json
{
  "Estados Unidos": ["EEUU", "EE. UU.", "EE. UU", "USA", "U.S.A."],
  "Inteligencia artificial": ["IA", "AI", "Artificial Intelligence"],
  "Guerra Rusia-Ucrania": ["Guerra Rusia - Ucrania", "Guerra de Rusia y Ucrania"]
}
```

Reglas:

- La clave canónica se muestra verbatim; la propia clave siempre se busca además de sus aliases.
- Se compara tras normalización Unicode NFKC, `casefold`, recorte y colapso de espacios Unicode, insensibilidad a marcas diacríticas, normalización de guiones y eliminación de espacios alrededor de guiones.
- Se preserva `ñ`; `ñ` no equivale a `n`. No se aplica `title()`.
- No se añaden aliases automáticamente. No se fusionan conceptos por similitud o relación temática.
- No puede repetirse una clave JSON.
- Una forma normalizada no puede apuntar a dos canónicos; no puede haber colisiones canónico-canónico ni canónico-alias.
- Una clave canónica no puede estar vacía; cada valor debe ser una lista; cada alias debe ser una cadena no vacía.
- Las variantes técnicas idénticas dentro de una misma equivalencia se deduplican.
- Si `aliases` no existe, no puede leerse, es JSON inválido, tiene formato inválido o hay conflictos, la ejecución aborta con error claro en español.

### Datos utilizados

Primero se filtran las noticias por tiempo. Solo se incluyen entradas con `scraped_at` válido, en formato ISO 8601, cuya marca temporal esté dentro de las últimas 24 horas respecto a la hora UTC de ejecución. Las marcas sin zona horaria se interpretan como UTC. Una noticia con `scraped_at` ausente, nulo, no textual, no válido, antiguo, futuro o fuera de ventana se excluye sin aviso; no se usa `date` como sustituto. El resto de la estructura de una noticia excluida no invalida la ejecución, pero toda noticia incluida debe ser un objeto.

Para cada noticia incluida solo se usan:

- `tags`: etiquetas válidas ya proporcionadas; lista ausente, nula o mal tipada se trata como lista vacía; entradas nulas, vacías, no textuales o solo espacios se ignoran; entradas repetidas se deduplican tras normalización. Los tags rechazados por `_tag_excluido` se omiten.
- `title`: texto de búsqueda; ausente, nulo, no textual o vacío se trata como `""`.
- `subtitle`: texto de búsqueda; ausente, nulo, no textual o vacío se trata como `""`.
- `scraped_at`: se usa únicamente para la ventana temporal de 24 horas, no para calcular frecuencias ni crear, clasificar o canonicalizar tags.

No se usan `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash`, ni otros campos. No se crean tags nuevos desde `title`, `subtitle`, `body` ni otros contenidos. Una noticia que no es objeto, JSON inválido, raíz no lista, error remoto, error HTTP, timeout o error de procesamiento aborta sin modificar resultados anteriores. La noticia que no es objeto se aborta también antes de poder evaluar `scraped_at`.

### Filtro local explícito

`_tag_excluido`, en `src/news_tags/counter.py`, es el filtro local explícito. Un tag no puede aparecer si `normalizar_clave(nombre_salida)` pertenece a `TAGS_EXCLUIDOS`, si `_empieza_por_minuscula(nombre_salida)`, o si el tag está compuesto solo por números (`^\d+$`). Por tanto se excluyen **todos los tags cuya primera letra/carácter alfabético sea minúscula**, **los tags numéricos** (p. ej. `1`, `2024`) y además `que` (`qué`), `una`, `mas` (`más`), `anos`/`años`, `sobre`, `dos`, `primera`, `electoral`, `gobierno` y `politica` (`política`). El filtro se aplica después de resolver aliases canónicos. Los tags excluidos no entran en `tag_dictionary`, no se buscan en `title`/`subtitle`, no generan contadores y no aparecen en `tags_to_review` ni en `tags_top30.json`. La exclusión por minúscula inicial no busca palabras interiores; los tags con primera letra mayúscula que contengan formas excluidas no se rechazan por esa coincidencia. Las variantes técnicas contempladas por `normalizar_clave`, como capitalización, acentos y espacios, se comparan tras normalización para las formas incluidas explícitamente.

### Conteo

Cada tag observado en `tags` de una noticia incluida, canonicalizado mediante aliases, aparece en el resultado aunque tenga contadores cero, salvo los excluidos por `_tag_excluido`. Se incluyen tags sin alias con su primera forma limpia observada; claves canónicas no observadas no se incluyen solo por estar configuradas. Los tags y textos de noticias antiguas, futuras, sin `scraped_at` válido o fuera de las últimas 24 horas no contribuyen.

Para todas las noticias incluidas se buscan la forma canónica y sus aliases en `title` y `subtitle`, como palabras/frases completas. Se cuentan todas las apariciones, no solo una por noticia. No se distingue capitalización, acentos cubiertos, espacios repetidos, espacios alrededor de guiones, guiones Unicode equivalentes ni puntuación externa. No se cuentan coincidencias dentro de otra palabra; por ejemplo, `IA` no coincide en `familia`.

- `title`: apariciones en todos los `title`.
- `subtitle`: apariciones en todos los `subtitle`.
- `total`: `title + subtitle`.
- No se deduplican apariciones entre noticias ni entre campos.
- Varias formas de la misma etiqueta no duplican una misma región; las etiquetas canónicas distintas cuentan independientemente.
- No se analiza `body`.
- `Rusia -`, por ejemplo, contiene `Rusia` como palabra completa seguida de puntuación, pero `Rusia -` no es por sí solo `Rusia-Ucrania`.

### Salidas

En `data/`, una ejecución correcta reemplaza las cuatro salidas completas; no se acumulan resultados. Una ejecución correcta vacía sustituye outputs anteriores por resultado vacío. Ante cualquier error, no se crean resultados parciales, no se modifican resultados anteriores, no se borra output previo y no se publica conjunto mezclado.

1. **Diccionario JSON**, UTF-8, indentado, `ensure_ascii=False`, claves canónicas, contadores `title`, `subtitle`, `total`. Orden `total` descendente + nombre `casefold()`. Incluye español `á é í ó ú ñ ü`, acentos, siglas, puntuación, `España`, `Niño`, `Pingüino`, `Unión Europea`, `Guerra Rusia-Ucrania`, `Estados Unidos`, `Inteligencia artificial`, `IA`, `EE. UU.`.
2. **Diccionario CSV**, UTF-8 con BOM, columnas `tag,title,subtitle,total`, mismo orden, escapado CSV; salida vacía incluye cabecera.
3. **Informe CSV**, UTF-8 con BOM, columnas `observed_tag,normalized_tag,status`. Una fila por tag técnico observado no excluido y no cubierto por clave canónica o alias. `status` siempre `unreviewed`. `observed_tag` conserva forma limpia; `normalized_tag` es la clave interna. Orden por `normalized_tag`. Informe vacío incluye cabecera. No inventa aliases, fusiones, categorías ni correcciones.

4. **Top 30 JSON** (`tags_top30.json`), UTF-8, indentado, `ensure_ascii=False`. Contiene los 30 tags más utilizados del diccionario, con el mismo formato de objeto (`tag -> {title, subtitle, total}`) y el mismo orden (`total` descendente + nombre `casefold()`). Si hay menos de 30 tags, incluye todos. Si el resultado está vacío, se genera `{}`.

### Pruebas

```bash
pytest -q
```

Todas las pruebas son deterministas y no requieren red, APIs externas, GitHub ni periódicos; usan fixtures locales. Las pruebas incluyen normalización, `ñ`, acentos, guiones, espacios, puntuación, límites de palabra, frases, aliases, conflictos, `{}` aliases, tags inválidos, `title`, `subtitle`, `tags`, campos no utilizados, varias noticias, apariciones repetidas, `title` + `subtitle`, contadores cero, `total`, orden, Unicode, CSV/JSON, revisión vacía/no vacía, errores bloqueantes, preservación de outputs, no resultados parciales, repetibilidad, exclusión de campos no permitidos y no scraping.

### Restricciones

Fuera de alcance: extracción automática, NER, Entity Linking, Wikidata, LLM, IA generativa, embeddings, modelos de clasificación, clustering, relaciones automáticas, tendencias, categorías, relevancia, sentimiento, bases de datos, SQLite, caché persistente, almacenamiento remoto, scraping, web, dashboards, APIs públicas, automatizaciones, migraciones, dependencias añadidas y funcionalidad no solicitada.

Documentación, nombres públicos, logs, mensajes informativos y errores en español. Spec: `specs/001-tags-dic/spec.md`. Tareas: `specs/001-scraping-mvp/tasks.md`.
