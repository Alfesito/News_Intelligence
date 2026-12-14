# AGENTS.md — Diccionario de tags de noticias

## 1. Objetivo del proyecto

Desarrollar una aplicación pequeña en Python que descargue el JSON público de noticias de las últimas 24 horas y genere un diccionario global de los tags existentes.

La aplicación debe:

1. Leer los tags que ya proporciona cada noticia.
2. Normalizarlos técnicamente para consolidar diferencias de formato y duplicados.
3. Aplicar equivalencias semánticas explícitas definidas en `config/aliases.json`.
4. Buscar las formas canónicas y sus alias en los campos `title` y `subtitle` de todas las noticias incluidas.
5. Contabilizar las apariciones por campo y calcular el total.
6. Exportar el diccionario a JSON y CSV.
7. Generar un JSON con los 20 tags más utilizados (`tags_top20.json`).
8. Generar un CSV de tags observados que todavía no tienen una equivalencia semántica configurada.

El resultado debe ser determinista, fácil de mantener y ejecutable sin servicios externos adicionales ni modelos de IA.

## 2. Fuente y alcance de los datos

Fuente única:

```text
https://raw.githubusercontent.com/Alfesito/ES-News-Topics/refs/heads/main/data/noticias_72h.json
```

El recurso contiene una lista de noticias en formato JSON. El nombre histórico `noticias_72h` no cambia el ámbito de esta aplicación. Los campos relevantes son:

- `scraped_at`: marca temporal UTC usada únicamente para incluir noticias con menos de 24 horas; no se utiliza para extraer, crear, clasificar por contenido ni calcular frecuencias de tags.
- `tags`: lista de etiquetas que se utilizarán para construir el diccionario.
- `title`: texto en el que se buscarán las etiquetas y sus alias.
- `subtitle`: texto en el que se buscarán las etiquetas y sus alias.

Solo se incluyen noticias con `scraped_at` válido y dentro de las últimas 24 horas respecto a la hora UTC de ejecución. Las noticias con `scraped_at` ausente, no válido o fuera de la ventana se excluyen sin aviso. No se utiliza `date` para decidir la ventana temporal.

No utilizar otros campos para extraer, crear, clasificar o contar tags. En particular, no utilizar `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash` ni `scraped_at` para calcular las frecuencias; `scraped_at` solo filtra qué noticias se procesan.

La aplicación solo debe descargar y procesar el JSON indicado. No debe visitar las URL de las noticias ni hacer scraping de las páginas de los periódicos.

El análisis es global: cada tag se busca en los campos `title` y `subtitle` de todas las noticias incluidas del conjunto descargado, no solamente en la noticia que originalmente lo contiene.

## 3. Límites funcionales

### Incluido

- Descarga HTTP del JSON.
- Validación básica del documento y de los campos utilizados.
- Normalización técnica de tags y textos.
- Normalización semántica mediante un fichero JSON editable.
- Conteo de todas las apariciones de cada tag y sus alias en `title` y `subtitle` de las noticias de menos de 24 horas.
- Eliminación de duplicados en el catálogo de tags.
- Filtro local explícito de tags no deseados.
- Exportación a JSON y CSV.
- Informe CSV de tags sin equivalencia semántica configurada.
- Pruebas automatizadas de las reglas principales.

### Fuera de alcance

No implementar en el MVP:

- Extracción automática de tags nuevos a partir del contenido.
- NER, Entity Linking o consultas a Wikidata.
- LLM, IA generativa, embeddings o modelos de clasificación.
- Clustering, relaciones semánticas automáticas o detección de tendencias.
- Bases de datos, SQLite, caché persistente o almacenamiento remoto.
- Scraping de las URL individuales de las noticias.
- Interfaces web, dashboards o aplicaciones gráficas.
- Clasificación temática o creación automática de categorías.

No añadir estas capacidades salvo que el usuario amplíe expresamente el alcance.

## 4. Reglas de normalización

La normalización tendrá dos niveles independientes.

### 4.1. Normalización técnica automática

Debe realizarse sin configuración manual y aplicarse tanto a los tags como al texto en el que se buscan.

Como mínimo:

- Aplicar normalización Unicode (`NFKC` o una estrategia equivalente documentada).
- Eliminar espacios iniciales y finales.
- Convertir secuencias de espacios en blanco Unicode en un único espacio.
- Comparar sin distinguir mayúsculas y minúsculas, preferiblemente mediante `casefold()`.
- Ignorar diferencias de acentuación en la clave interna de búsqueda.
- Tratar de forma uniforme los guiones y otros separadores de puntuación equivalentes.
- Evitar coincidencias parciales dentro de otras palabras.

La normalización usada para comparar no debe alterar innecesariamente la etiqueta legible que se exporta. Para tags sin equivalencia semántica, conservar una forma original limpia y estable como etiqueta visible. No aplicar `title()` de forma indiscriminada: podría alterar siglas y nombres propios.

Ejemplos de equivalencia técnica esperada:

- `Rusia`, ` RUSIA ` y `rusia` deben consolidarse.
- `Guerra Rusia-Ucrania` y `Guerra Rusia - Ucrania` deben consolidarse.
- Las diferencias de espacios repetidos no deben crear tags distintos.

La normalización técnica no debe asumir que dos conceptos relacionados son equivalentes. Por ejemplo, `Europa` y `Unión Europea` son tags distintos.

### 4.2. Normalización semántica mediante aliases.json

Las equivalencias semánticas se mantienen manualmente en `config/aliases.json`. El formato será un objeto cuyo nombre de clave es la etiqueta canónica y cuyo valor es una lista de alias.

Ejemplo:

```json
{
  "Estados Unidos": [
    "EEUU",
    "EE. UU.",
    "EE. UU",
    "USA",
    "U.S.A."
  ],
  "Inteligencia artificial": [
    "IA",
    "AI",
    "Artificial Intelligence"
  ],
  "Guerra Rusia-Ucrania": [
    "Guerra Rusia - Ucrania",
    "Guerra de Rusia y Ucrania"
  ]
}
```

Reglas:

- La clave siempre es el nombre canónico que se mostrará en los resultados.
- El programa debe considerar también la propia clave canónica como una de las formas que debe buscar.
- Los alias se comparan después de aplicar la normalización técnica.
- Los alias no deben añadirse automáticamente al fichero: solo se incorporan mediante una modificación explícita de `aliases.json`.
- Un alias no puede apuntar a dos nombres canónicos diferentes. Si se detecta un conflicto tras normalizar, detener el procesamiento con un error claro que identifique el alias y las claves en conflicto.
- Las variantes técnicamente idénticas dentro de una misma equivalencia deben deduplicarse antes de contar.
- No fusionar conceptos por mera relación temática. Por ejemplo, `Europa` no es alias de `Unión Europea`, ni `Rusia` es alias de `Guerra Rusia-Ucrania`.

Cuando una etiqueta no tenga equivalencia semántica, utilizar su forma técnicamente normalizada como clave interna y conservar una etiqueta original limpia como nombre visible.

### 4.3. Filtro local explícito

`TAGS_EXCLUIDOS`, en `src/news_tags/counter.py`, contiene formas normalizadas adicionales que no deben aparecer como tags. `_tag_excluido(nombre_salida)` se aplica después de resolver aliases canónicos. Un tag se excluye si `normalizar_clave(nombre_salida)` pertenece a `TAGS_EXCLUIDOS`, si `_empieza_por_minuscula(nombre_salida)`, o si el tag está compuesto solo por números (`^\d+$`). La exclusión por minúscula inicial excluye todo tag cuyo primer carácter alfabético esté en minúscula. La exclusión numérica excluye tags como `1`, `23` o `2024`. Las formas incluidas expresamente en `TAGS_EXCLUIDOS` (normalizadas) son:

- `que`, que incluye `qué`;
- `una`;
- `mas`, que incluye `más`;
- `anos`;
- `años`;
- `sobre`;
- `dos`;
- `primera`;
- `electoral`;
- `gobierno`;
- `politica`, que incluye `política`.

Para las formas incluidas explícitamente, las variantes de mayúsculas, minúsculas, acentos y espacios contempladas por `normalizar_clave` se comparan tras normalización. No se excluyen por coincidencia parcial palabras interiores; la exclusión por minúscula inicial mira la primera letra del tag completo. Los tags excluidos no entran en el catálogo, no se buscan en `title`/`subtitle`, no generan contadores ni aparecen en `tags_to_review`, `tag_dictionary.json/csv` ni `tags_top20.json`.

## 5. Reglas de contabilización

Para cada etiqueta canónica, considerando únicamente noticias con menos de 24 horas:

- `title`: número de apariciones encontradas en el conjunto completo de campos `title`.
- `subtitle`: número de apariciones encontradas en el conjunto completo de campos `subtitle`.
- `total`: suma de `title` y `subtitle`.

Se deben buscar la forma canónica y todos sus alias configurados. Para tags sin alias, se busca únicamente su propia forma normalizada.

Reglas de búsqueda:

- Contar todas las apariciones, no solo una aparición por noticia.
- No distinguir mayúsculas y minúsculas.
- No distinguir caracteres acentuados de sus equivalentes sin acento en la comparación.
- Reconocer variantes de espacios y separadores cubiertas por la normalización técnica.
- Exigir límites de palabra/frase para evitar falsos positivos. Por ejemplo, el tag `IA` no debe contar dentro de `familia`.
- Contar coincidencias de frases completas, aunque estén seguidas o precedidas de signos de puntuación.
- No contar coincidencias parciales de una etiqueta dentro de otra palabra.
- Deduplicar las formas de búsqueda equivalentes de una misma etiqueta antes de contar.
- Una aparición presente en `title` y también en `subtitle` cuenta una vez en cada campo. No eliminar duplicados entre campos: los contadores representan apariciones por campo.

Los campos ausentes, nulos o no textuales de `title` y `subtitle` se tratarán como texto vacío. Si `tags` está ausente, es nulo o no es una lista, se tratará como lista vacía sin aviso. Las entradas de `tags` que sean nulas, vacías, no textuales o contengan solo espacios se ignorarán sin aviso.

Si dos etiquetas canónicas diferentes coinciden con el mismo fragmento de texto, cada etiqueta puede contabilizar su propia coincidencia. No aplicar una exclusión global entre tags distintos.

## 6. Formatos de salida

Generar los siguientes ficheros en un directorio `data/`.

### 6.1. `data/tag_dictionary.json`

Objeto JSON en el que cada clave es el nombre canónico del tag y cada valor contiene sus contadores:

```json
{
  "Unión Europea": {
    "title": 2,
    "subtitle": 14,
    "total": 16
  },
  "Inteligencia artificial": {
    "title": 5,
    "subtitle": 9,
    "total": 14
  }
}
```

Requisitos:

- Codificación UTF-8.
- Mantener caracteres españoles legibles (`ensure_ascii=False`).
- JSON indentado para facilitar su lectura.
- Ordenar las entradas por `total` descendente y, en caso de empate, por nombre canónico (`casefold()`).
- Incluir tags aunque su frecuencia sea cero, siempre que procedan del campo `tags` de al menos una noticia, excepto los excluidos por `_tag_excluido`.

### 6.2. `data/tag_dictionary.csv`

CSV tabular con estas columnas y en este orden:

```text
tag,title,subtitle,total
```

Debe utilizar codificación UTF-8 con BOM para compatibilidad con Excel y el mismo orden de clasificación que el JSON. Usar el módulo `csv` de la biblioteca estándar para escapar correctamente comas, comillas y saltos de línea.

### 6.3. `data/tags_to_review.csv`

Informe en codificación UTF-8 con BOM de tags observados no excluidos que todavía no tienen equivalencia semántica explícita en `aliases.json`.

Columnas mínimas:

```text
observed_tag,normalized_tag,status
```

- Una fila por tag técnico distinto no excluido y no cubierto por una clave canónica o alias configurado.
- `observed_tag`: forma legible observada en la fuente.
- `normalized_tag`: representación utilizada para comparaciones técnicas.
- `status`: valor fijo `unreviewed`.
- Ordenar alfabéticamente por `normalized_tag`.
- Si todos los tags observados están excluidos o cubiertos por `aliases.json`, generar igualmente el fichero con cabecera y sin filas.

Este informe no debe inventar equivalencias ni sugerir fusiones automáticas. Su función es facilitar la revisión manual y la ampliación progresiva de `aliases.json`.

### 6.4. `data/tags_top20.json`

JSON con los 20 tags más utilizados del diccionario global.

Requisitos:

- Mismo formato que `tag_dictionary.json`: objeto JSON donde cada clave es el nombre canónico del tag y cada valor contiene `title`, `subtitle` y `total`.
- Codificación UTF-8, indentado, `ensure_ascii=False`.
- Mismo orden de clasificación que el diccionario completo: `total` descendente y, en caso de empate, por nombre canónico (`casefold()`).
- Contener como máximo 20 entradas. Si el diccionario tiene menos de 20 tags, incluir todos.
- Si no hay tags, generar `{}`.
- Debe derivarse del mismo resultado ya ordenado; no recalcular contadores ni aplicar reglas distintas.

## 7. Arquitectura y estructura recomendada

Mantener una arquitectura pequeña. No introducir capas, patrones o abstracciones que no aporten valor al alcance descrito.

Estructura objetivo:

```text
News_Intelligence/
├── AGENTS.md
├── README.md
├── pyproject.toml
├── config/
│   └── aliases.json
├── src/
│   └── news_tags/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── loader.py
│       ├── normalizer.py
│       ├── counter.py
│       └── exporter.py
├── tests/
│   ├── test_loader.py
│   ├── test_normalizer.py
│   ├── test_counter.py
│   └── test_exporter.py
└── data/
```

Responsabilidades:

- `loader.py`: descargar el JSON, decodificarlo y validar la estructura mínima.
- `normalizer.py`: normalización técnica, carga/validación de aliases y resolución de nombres canónicos.
- `counter.py`: preparar las formas de búsqueda y calcular los contadores `title`, `subtitle` y `total`.
- `exporter.py`: generar los cuatro ficheros de salida.
- `cli.py`: coordinar el flujo y proporcionar una interfaz de línea de comandos sencilla.
- `__main__.py`: permitir la ejecución mediante `python -m news_tags` delegando en `cli.py`.

No duplicar reglas de normalización en varios módulos. Mantener una única implementación reutilizable.

## 8. Ejecución y configuración

La aplicación debe poder ejecutarse desde la raíz del proyecto mediante un comando documentado en el README. Preferencia:

```bash
python -m news_tags
```

Si se utiliza un `src/` layout, configurar correctamente el paquete en `pyproject.toml` para que ese comando funcione después de instalar el proyecto. También puede ofrecerse un comando de consola equivalente.

Requisitos de ejecución:

- La URL de origen debe estar definida en un único punto de configuración, no repetida por varios módulos.
- Permitir un timeout HTTP razonable.
- Comprobar el código HTTP y mostrar errores comprensibles ante fallos de red, JSON inválido o estructura inesperada.
- Cargar `config/aliases.json` desde una ruta estable relativa al proyecto, no desde el directorio de trabajo accidental.
- Crear `data/` si no existe.
- No sobrescribir los resultados hasta haber descargado, validado y procesado correctamente la entrada.
- La ejecución debe ser repetible y producir los mismos resultados para la misma entrada, configuración y hora de referencia.

## 9. Dependencias y restricciones técnicas

- Utilizar Python 3.11 o superior.
- Priorizar la biblioteca estándar de Python (`json`, `urllib`, `unicodedata`, `re`, `csv`, `argparse`, `pathlib`, `collections`, `logging`, etc.).
- No añadir dependencias de ejecución externas para el MVP.
- Se permite utilizar `pytest` como dependencia de desarrollo si se justifica; alternativamente, utilizar `unittest`.
- No introducir frameworks web, bases de datos ni servicios de terceros.
- Añadir type hints a funciones y estructuras públicas.
- Mantener funciones pequeñas, con responsabilidades claras y nombres descriptivos.
- Gestionar errores de entrada y red explícitamente; evitar capturar excepciones genéricas sin registrar contexto.
- Utilizar `logging` o mensajes de CLI claros; evitar `print()` dispersos por la lógica de negocio.

## 10. Pruebas obligatorias

Las pruebas deben utilizar fixtures locales y no depender de la disponibilidad de GitHub ni de la red.

Cubrir como mínimo:

### Normalización técnica

- Diferencias de mayúsculas/minúsculas.
- Espacios iniciales, finales y repetidos.
- Diferencias entre caracteres acentuados y no acentuados.
- Variantes de guiones y espacios alrededor de guiones.
- Deduplicación de tags técnicamente equivalentes.
- Conservación de una etiqueta visible legible.

### Normalización semántica

- Resolución de varios alias al mismo nombre canónico.
- Búsqueda de la forma canónica además de sus alias.
- Detección de alias duplicados que apuntan a canónicos distintos.
- No fusionar conceptos distintos que solo están relacionados.
- Funcionamiento con `aliases.json` vacío.

### Conteo

- Varias apariciones del mismo tag en un `title`.
- Apariciones en varios `title` y `subtitle`.
- Cálculo correcto de `total`.
- Búsqueda sin distinguir mayúsculas ni acentos.
- Coincidencias de frases completas y rechazo de coincidencias dentro de otras palabras (por ejemplo, `IA` dentro de `familia`).
- Conteo de alias y forma canónica sin duplicar una misma forma normalizada.
- Campos ausentes o nulos.
- Tag no excluido presente en la lista `tags` pero no encontrado en los textos: debe aparecer con contadores a cero.
- Los tags excluidos por `_tag_excluido`, incluidos `qué`, `una`, `más`, `anos`, `años`, `sobre`, `dos`, `primera`, `electoral`, `gobierno`, `política`, cualquier tag con primera letra minúscula, cualquier tag compuesto solo por números y los incluidos en `TAGS_EXCLUIDOS`, no aparecen en el diccionario, en la revisión ni en `tags_top20.json`, aunque existan en `tags`, `title` o `subtitle`.
- Una noticia con menos de 24 horas aporta sus tags no excluidos y sus apariciones; una noticia con más de 24 horas no aporta ninguna, aunque contenga formas conocidas.
- Solo contribuyen noticias con `scraped_at` válido dentro de las últimas 24 horas; las antiguas, futuras, ausentes o no válidas no aportan tags, textos ni conteos.
- Una noticia con `scraped_at` antiguo o no válido no provoca error si el resto de la estructura es válida; no se utiliza `date` como sustituto.

### Entrada y exportación

- JSON válido con varias noticias.
- JSON inválido o estructura raíz inesperada.
- Campos `tags` ausentes, nulos o de tipo incorrecto.
- Generación de JSON y CSV con acentos y caracteres especiales.
- Orden por frecuencia y desempate alfabético.
- Generación del informe de revisión vacío y no vacío.

## 11. Criterios de aceptación

El MVP se considera terminado cuando:

1. Descarga correctamente el JSON de la URL configurada.
2. Procesa únicamente noticias con `scraped_at` válido dentro de las últimas 24 horas.
3. Extrae únicamente los tags de `tags` y utiliza únicamente `title` y `subtitle` para los conteos; `scraped_at` solo filtra noticias.
4. Consolida duplicados mediante normalización técnica.
5. Consolida alias semánticos configurados en `aliases.json`.
6. No fusiona automáticamente conceptos por similitud o relación temática.
7. Busca las formas canónicas y sus alias como frases completas en todas las noticias incluidas.
8. Calcula correctamente los contadores `title`, `subtitle` y `total`.
9. Genera `tag_dictionary.json`, `tag_dictionary.csv`, `tags_to_review.csv` y `tags_top20.json`.
10. Funciona sin API keys, modelos, bases de datos ni dependencias de ejecución externas.
11. Incluye pruebas automatizadas que cubren las reglas obligatorias.
12. Incluye instrucciones suficientes en `README.md` para instalar, configurar aliases y ejecutar el programa.

## 12. Forma de trabajo del agente de programación

Antes de implementar:

1. Inspeccionar el repositorio y respetar los archivos y convenciones existentes.
2. Comprobar la estructura real del JSON de origen usando una muestra o fixture; no asumir que todas las noticias tienen todos los campos.
3. Proponer un plan breve y señalar cualquier contradicción con este documento.
4. Mantener el alcance del MVP. No añadir funcionalidades no solicitadas.

Durante la implementación:

1. Implementar primero la normalización técnica y sus pruebas.
2. Añadir después la resolución de aliases y validar conflictos.
3. Implementar el conteo global y sus pruebas.
4. Implementar las exportaciones.
5. Integrar todo mediante la CLI.
6. Actualizar el README con las instrucciones reales de ejecución.

Al finalizar:

1. Ejecutar toda la batería de pruebas.
2. Ejecutar el programa con un fixture local representativo.
3. Verificar que se producen los cuatro ficheros de salida y que sus recuentos son coherentes (incluido `tags_top20.json` como top 20 del diccionario).
4. Informar de los archivos creados o modificados, las pruebas ejecutadas y cualquier limitación conocida.

Si una decisión no está especificada, elegir la opción más sencilla que respete este documento. No introducir dependencias o complejidad adicional sin una justificación concreta.
