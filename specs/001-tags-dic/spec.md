# Especificación 001 — Diccionario global de tags

## Contexto y objetivo

Las noticias recientes pueden repetir la misma etiqueta con diferencias de capitalización, acentos, espacios, guiones, nombres alternativos o formas equivalentes. Además, una etiqueta puede aparecer en cualquier noticia aunque no sea la noticia que la declaró originalmente en su lista de tags.

El objetivo de esta funcionalidad es construir, de forma reproducible, un **diccionario global de tags de las noticias de las últimas 24 horas**. Para cada etiqueta canónica se deben conocer sus apariciones en los títulos, sus apariciones en las entradillas o subtítulos, y su total. La funcionalidad también debe facilitar la revisión manual progresiva de tags observados que todavía no tienen equivalencias semánticas configuradas.

Se busca consolidar variantes técnicas y aliases explícitos sin fusionar conceptos distintos por parecido, relación temática, similitud semántica ni criterios automáticos. El resultado debe ser claro, verificable, determinista, utilizable sin servicios externos adicionales ni modelos de inteligencia artificial y repetible con la misma entrada, la misma configuración y la misma hora de referencia.

Esta especificación define **qué** debe hacerse y **por qué**, no el diseño interno ni el plan de implementación. No se escribe código como parte de este trabajo.

### Contradicciones y decisiones ya cerradas

En las instrucciones existentes aparecen referencias contradictorias a `body`, `title`, `subtitle`, `tile`, `tag,body,subtitle,total` y otros nombres. Para esta funcionalidad se aplican las siguientes decisiones confirmadas:

- Para el conteo solo se analizan `title` y `subtitle`; no se analiza `body` ni ningún otro contenido. `scraped_at` se usa únicamente como filtro temporal.
- Los contadores son `title`, `subtitle` y `total`.
- La salida tabular usa las columnas `tag,title,subtitle,total`.
- `title` se refiere al título de cada noticia; `subtitle`, a la entradilla o subtítulo; `body`, `tile` y otras variantes no forman parte del conteo.
- Las salidas en JSON y CSV se denominarán correctamente `title` y `subtitle`, sin conservar nombres erróneos.
- `title` no significa que se deba aplicar una capitalización `title()` a los tags; no se altera innecesariamente la forma visible original.

## Datos utilizados

### Fuente

Fuente única:

```text
https://raw.githubusercontent.com/Alfesito/ES-News-Topics/refs/heads/main/data/noticias_72h.json
```

El recurso contiene una lista de noticias en JSON. El nombre histórico `noticias_72h` no cambia la ventana aplicada por esta funcionalidad: solo se procesan noticias con menos de 24 horas. La aplicación solo debe descargar y procesar esta fuente. No debe visitar las URL individuales de las noticias, páginas de periódicos ni ninguna otra fuente. No debe scraping, extracción adicional ni enriquecimiento externo.

### Datos de cada noticia

Cada entrada de la lista raíz debe ser un objeto de noticia. Antes de extraer contenido se filtran las noticias por `scraped_at`. Solo se incluyen entradas con una marca temporal ISO 8601 válida dentro de las últimas 24 horas respecto a la hora UTC de ejecución; con `R` como hora de referencia, la condición es `R - 24h < scraped_at <= R`. Las marcas sin zona horaria se interpretan como UTC. Un `scraped_at` ausente, nulo, no textual, no válido, antiguo, futuro o fuera de ventana excluye la noticia sin aviso. No se utiliza `date` como sustituto. La hora de referencia puede inyectarse en pruebas; la ejecución normal usa `datetime.now(timezone.utc)`. De cada noticia incluida solo se utilizan:

- `scraped_at`: solo decide si la noticia pertenece a la ventana temporal; no afecta tags, conteos, formas visibles ni revisión.
- `tags`: lista de etiquetas ya proporcionadas por la noticia. Sirven para construir el catálogo de tags observados. Solo las entradas que sean cadenas no vacías y contengan contenido distinto de espacios se consideran tags válidos.
- `title`: texto en el que se buscan las formas canónicas y alias conocidos.
- `subtitle`: texto en el que se buscan las formas canónicas y alias conocidos.

No se usan `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash`, ni otros campos para extraer, crear, clasificar, enriquecer o contar tags. Salvo `scraped_at` como filtro temporal, la presencia o contenido de campos adicionales no afecta al resultado. Las noticias excluidas por `scraped_at` no aportan contenido; si otros campos no permitidos están malformados, se ignoran. Una noticia excluida con `scraped_at` inválido no convierte en error su contenido permisivo, pero toda entrada de la lista raíz debe ser un objeto.

El análisis es global: cada tag se busca en `title` y `subtitle` de **todas** las noticias incluidas del conjunto descargado, no solo en la noticia que originalmente declaró el tag. Una noticia sin tags propios puede contar apariciones de tags procedentes de otras noticias. Los campos `title` y `subtitle` ausentes, nulos, vacíos o no textuales se tratan como texto vacío. Si `tags` está ausente, es nulo o no es una lista, se trata como lista vacía sin aviso. Si `tags` es una lista, las entradas que sean `null`, no textuales, cadenas vacías o cadenas con solo espacios se ignoran sin aviso; no se convierten a texto.

### Configuración de equivalencias semánticas

Las equivalencias semánticas se mantienen manualmente en una configuración editable con un objeto cuya clave es la etiqueta canónica y cuyo valor es una lista de aliases. El formato conceptual es:

```text
nombre canónico -> lista de nombres alternativos
```

Reglas:

- La clave canónica siempre es el nombre que se mostrará en los resultados.
- La forma canónica y todos sus aliases se buscan.
- El alias no puede sustituir al nombre canónico de salida.
- Una configuración válida vacía, equivalente a `{}`, funciona y no añade aliases.
- La configuración debe existir, poder leerse y ser válida. Si no existe, no puede leerse o no cumple el formato, la ejecución se aborta con error claro; la ausencia total no equivale silenciosamente a `{}`.
- Las claves canónicas no pueden estar vacías. Cada valor debe ser una lista. Cada alias debe ser una cadena no vacía y con contenido distinto de espacios. Una clave canónica vacía, un valor mal tipado, un alias no textual o un alias vacío invalida la configuración.
- La forma canónica y sus aliases se comparan tras aplicar la normalización técnica. Las variantes técnicamente idénticas dentro de una misma equivalencia se deduplican antes de contar; incluir la propia clave canónica como alias es redundante pero no crea otra coincidencia.
- Un alias normalizado no puede apuntar a dos nombres canónicos diferentes. Si se detecta un conflicto, se detiene con un error claro que identifica el alias y las claves canónicas en conflicto.
- Dos claves canónicas no pueden colisionar tras normalización. Una clave canónica no puede colisionar con un alias perteneciente a otro canónico. Cualquier conflicto se considera configuración inválida y se informa con el alias o forma afectada y las claves canónicas en conflicto.
- No se añaden aliases automáticamente. Solo pueden incorporarse mediante una modificación explícita de la configuración.
- No se fusionan conceptos por relación temática o similitud. Por ejemplo, `Europa` no es alias de `Unión Europea`, `Rusia` no es alias de `Guerra Rusia-Ucrania`, `Estados Unidos` no se equipara automáticamente con otros países y `Inteligencia artificial` no absorbe conceptos relacionados salvo alias configurados explícitamente.

### Datos de salida

Se debe generar un diccionario completo con tres salidas coherentes entre sí:

1. **Diccionario JSON** en UTF-8, indentado, con caracteres españoles legibles. Cada clave es un nombre canónico y cada valor contiene enteros no negativos `title`, `subtitle` y `total`. `total = title + subtitle`. Se incluyen tags observados con contadores a cero.
2. **Diccionario CSV** en UTF-8 con BOM para compatibilidad con Excel, con columnas exactamente `tag,title,subtitle,total`. Debe escapar correctamente comas, comillas, saltos de línea y otros contenidos especiales. Contiene las mismas filas y el mismo orden que el JSON.
3. **Informe de revisión CSV** en UTF-8 con BOM, con columnas mínimas `observed_tag`, `normalized_tag`, `status`. Cada fila corresponde a una clave técnica distinta observada en `tags` que no está cubierta por una clave canónica ni por un alias configurado. `status` siempre vale `unreviewed`. `observed_tag` conserva una forma legible observada, limpiada; `normalized_tag` es la representación técnica usada para comparar. La salida debe incluir la cabecera aunque no haya filas. No inventa equivalencias ni sugiere fusiones automáticas.

El orden del diccionario JSON y CSV es:

- `total` descendente.
- En empate, nombre canónico ascendente usando `casefold()`.

El informe de revisión se ordena alfabéticamente por `normalized_tag`. Las salidas reemplazan el resultado de una ejecución anterior solo tras completar correctamente una ejecución nueva; no se acumulan resultados entre ejecuciones.

## Requisitos funcionales

### RF-01 — Descargar la fuente única de noticias

La funcionalidad debe obtener el documento JSON público desde la fuente única, con un timeout HTTP razonable, comprobar que la respuesta HTTP sea correcta y comprobar que el contenido pueda decodificarse como JSON. Sobre la lista recibida se aplica después el filtro de `scraped_at` de las últimas 24 horas.

**Criterios de aceptación (EARS):**

- **CUANDO** la fuente responde correctamente con un documento JSON válido, **el sistema deberá** procesar todas las noticias recibidas que satisfagan el filtro de las últimas 24 horas.
- **CUANDO** ninguna noticia recibida tiene `scraped_at` válido dentro de las últimas 24 horas, **el sistema deberá** generar un diccionario vacío y outputs vacíos correctos sin tratarlo como error.
- **CUANDO** la respuesta contiene una lista vacía de noticias, **el sistema deberá** generar un diccionario sin tags observados, un CSV de diccionario sin filas y un informe de revisión con cabecera y sin filas, siempre que el resto de entradas sea válida.
- **SI** falla la conexión, se agota el timeout, la respuesta HTTP no es correcta o el contenido no es JSON válido, **ENTONCES el sistema deberá** abortar con un error claro en español que indique qué ha fallado, sin modificar resultados anteriores ni crear resultados parciales.
- **SI** la respuesta contiene una lista vacía, **ENTONCES el sistema deberá** no interpretarla como error; **MIENTRAS** no se haya descargado, validado y procesado correctamente la entrada, **el sistema deberá** no sobrescribir resultados anteriores.
- **SI** se intenta obtener información de cualquier URL distinta de la fuente única, **ENTONCES el sistema deberá** no hacerlo como parte de esta funcionalidad.

### RF-02 — Validar la estructura mínima de entrada

La funcionalidad debe validar que el documento recibido tenga la estructura mínima necesaria sin rechazar noticias por ausencia o mal tipo de campos expresamente permisivos.

**Criterios de aceptación (EARS):**

- **SI** la raíz del JSON no es una lista, **ENTONCES el sistema deberá** abortar con un error claro en español sin modificar resultados anteriores.
- **SI** una entrada de la lista raíz no es un objeto de noticia, **ENTONCES el sistema deberá** abortar con un error claro en español que identifique la entrada problemática, sin procesar salidas parciales ni modificar resultados anteriores.
- **CUANDO** una noticia incluida no contiene `title`, **el sistema deberá** tratar `title` como texto vacío.
- **CUANDO** una noticia incluida no contiene `subtitle`, **el sistema deberá** tratar `subtitle` como texto vacío.
- **SI** `title` o `subtitle` es nulo, no textual, numérico, booleano, lista, objeto, cadena vacía o cualquier otro valor no admisible como texto, **ENTONCES el sistema deberá** tratar ese campo como texto vacío.
- **CUANDO** una noticia incluida no contiene `tags`, **el sistema deberá** tratar `tags` como lista vacía.
- **SI** `tags` es nulo o tiene un tipo incorrecto, incluido texto, número, booleano u objeto, **ENTONCES el sistema deberá** tratar `tags` como lista vacía sin aviso, sin abortar por ese campo.
- **CUANDO** `tags` es una lista, **el sistema deberá** procesar solo las entradas que sean cadenas con contenido distinto de espacios.
- **SI** una entrada de `tags` es nula, no textual, vacía o contiene solo espacios, **ENTONCES el sistema deberá** ignorarla sin aviso, sin abortar y sin crear un tag.
- **CUANDO** una noticia contiene campos no utilizados, **el sistema deberá** ignorarlos aunque sean nulos, no textuales o tengan estructura inesperada.

### RF-03 — Limitar datos utilizados y ámbito de búsqueda

La funcionalidad debe contar únicamente apariciones de tags en `title` y `subtitle`, usando `tags` solo para obtener etiquetas observadas que entren en el catálogo y aplicar equivalencias canónicas.

**Criterios de aceptación (EARS):**

- **MIENTRAS** se construye el diccionario, **el sistema deberá** no extraer tags nuevos a partir de `title`, `subtitle`, `body` ni ningún otro contenido.
- **CUANDO** una palabra o frase aparece en `title` o `subtitle` pero no corresponde a una forma canónica o alias conocido, **el sistema deberá** no crear una nueva etiqueta por esa aparición.
- **CUANDO** una etiqueta válida aparece en `tags` de una noticia incluida, **el sistema deberá** incluir su nombre canónico en el catálogo aunque no aparezca en `title`, `subtitle`, `body` ni otros campos. **MIENTRAS** el conjunto de salida se construye, **el sistema deberá** no incluir una etiqueta solo porque aparezca en `title` o `subtitle`.
- **CUANDO** una etiqueta canónica o alias conocido aparece en `title` o `subtitle` de una noticia incluida, **el sistema deberá** contar la aparición aunque la noticia no tenga `tags` o sus `tags` no incluyan esa etiqueta; esto no incorpora una etiqueta nueva al conjunto de salida.
- **CUANDO** una etiqueta canónica o alias conocido aparece en `title` o `subtitle` de cualquier noticia incluida, **el sistema deberá** contabilizarla para el tag correspondiente en el análisis global.
- **SI** una noticia no pasa el filtro `scraped_at`, **ENTONCES el sistema deberá** no usar sus `tags`, `title`, `subtitle` ni otros contenidos.
- **SI** aparecen campos como `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash` o campos personalizados, **ENTONCES el sistema deberá** no utilizarlos para calcular frecuencias; `title` y `subtitle` son los únicos campos de texto permitidos. `scraped_at` no calcula frecuencias; solo filtra noticias. **EL SISTEMA DEBERÁ** no hacer scraping de ninguna URL.

### RF-04 — Normalizar técnicamente tags y texto sin perder la forma legible

Todos los tags válidos, aliases, claves canónicas, tags observados, `title` y `subtitle` se procesan con una normalización técnica automática común para crear claves de comparación. La normalización no debe alterar innecesariamente la etiqueta legible que se exporta.

**Criterios de aceptación (EARS):**

- **CUANDO** se compara un tag, alias, clave canónica o fragmento de texto, **el sistema deberá** aplicar normalización Unicode NFKC.
- **CUANDO** se compara texto, **el sistema deberá** recortar espacios iniciales y finales.
- **CUANDO** se compara texto, **el sistema deberá** convertir secuencias de espacios repetidos en un único espacio.
- **CUANDO** se compara texto, **el sistema deberá** aplicar `casefold()` o una equivalencia equivalente para no distinguir mayúsculas y minúsculas.
- **CUANDO** se compara texto, **el sistema deberá** no distinguir letras con marcas diacríticas o acentos de su letra base correspondiente, incluidos `á`, `é`, `í`, `ó`, `ú`, `ü` y equivalentes, por ejemplo `á` equivale a `a`, `é` a `e`, `í` a `i`, `ó` a `o`, `ú` a `u`, `ü` a `u`.
- **SI** la diferencia es `ñ` frente a `n`, **ENTONCES el sistema deberá** no considerar ambas formas equivalentes; `ñ` no se reduce a `n`.
- **CUANDO** se comparan guiones, **el sistema deberá** tratar como equivalentes `-`, `‐`, `‑`, `‒`, `–`, `—`, `―`, `−` y las variantes Unicode de guion compatibles tras NFKC.
- **CUANDO** un guion aparece rodeado de espacios, como `Guerra Rusia - Ucrania`, **el sistema deberá** equiparar la forma con `Guerra Rusia-Ucrania`, `Guerra Rusia - Ucrania`, `Guerra Rusia- Ucrania` y `Guerra Rusia -Ucrania`.
- **CUANDO** se compara una frase, **el sistema deberá** tratar los espacios alrededor de los guiones como irrelevantes, sin eliminar espacios entre palabras que no rodean un guion.
- **SI** hay diferencias de puntuación no incluidas en las equivalencias anteriores, como puntos, comas, barras, guiones bajos, dos puntos, paréntesis o comillas, **ENTONCES el sistema deberá** no considerar esas formas equivalentes por sí solas.
- **CUANDO** `Rusia`, ` RUSIA `, `rusia`, `Rúsia` sean procesados, **el sistema deberá** normalizar mayúsculas, espacios y acentos en la clave; `Rusia` y `RUSIA` deben consolidarse; `Rusia` y `Rúsia` deben consolidarse por insensibilidad a marcas diacríticas; `ñ` no debe convertirse en `n`.
- **CUANDO** `Guerra Rusia-Ucrania`, `Guerra Rusia - Ucrania`, ` Guerra   Rusia-Ucrania ` sean procesados, **el sistema deberá** producir la misma clave interna.
- **CUANDO** `Europa` y `Unión Europea` sean procesados, **el sistema deberá** mantener claves y tags distintos.
- **CUANDO** se conserva la forma legible de un tag sin equivalencia semántica, **el sistema deberá** recortar espacios iniciales y finales, colapsar espacios repetidos internos y conservar la primera aparición limpia observada en la fuente.
- **SI** dos tags sin alias tienen la misma clave interna pero distinta capitalización, acentos, espacios, guiones o separadores cubiertos por la normalización, **ENTONCES el sistema deberá** deduplicarlos y conservar como nombre visible la primera aparición limpia observada en la fuente.
- **SI** se exporta un tag, **ENTONCES el sistema deberá** no aplicar `title()`, no eliminar acentos, no cambiar siglas, no cambiar nombres propios, no cambiar mayúsculas originales ni inventar una forma canónica.

### RF-05 — Resolver equivalencias semánticas explícitas

Las equivalencias semánticas solo pueden provenir de la configuración explícita de aliases; no se infieren automáticamente. Una etiqueta canónica o alias observada se resuelve al nombre canónico de su equivalencia; una etiqueta técnica no cubierta permanece como tag propio con su forma legible original limpia.

**Criterios de aceptación (EARS):**

- **CUANDO** una clave canónica `C` tiene aliases `A1`, `A2`, ..., `An`, **el sistema deberá** considerar `C`, `A1`, `A2`, ..., `An` como formas de búsqueda de `C`.
- **CUANDO** una clave canónica también aparece como alias dentro de la misma equivalencia, **el sistema deberá** deduplicar la forma sin contarla dos veces.
- **CUANDO** `A` es alias de `C`, **el sistema deberá** considerar `A` como alias explícito de `C`, no como tag independiente.
- **CUANDO** se observa en `tags` una clave canónica o un alias configurado, **el sistema deberá** registrar como tag observado el nombre canónico `C`.
- **CUANDO** varios aliases o variantes técnicas de `C` se observan, **el sistema deberá** generar una sola entrada canónica `C`.
- **CUANDO** los aliases normalizados contienen duplicados dentro de la misma equivalencia, **el sistema deberá** eliminar duplicados antes de contar.
- **CUANDO** una entrada de `tags` sin equivalencia semántica `X` se observa, **el sistema deberá** usar su clave interna técnica como identidad y conservar una forma original limpia como nombre visible.
- **SI** un alias normalizado apunta a dos nombres canónicos diferentes, **ENTONCES el sistema deberá** detener el procesamiento con un error claro que identifique el alias y las claves en conflicto.
- **SI** dos claves canónicas colisionan tras normalización, **ENTONCES el sistema deberá** detener el procesamiento con un error claro que identifique las claves en conflicto.
- **SI** una clave canónica y un alias de otra equivalencia colisionan tras normalización, **ENTONCES el sistema deberá** detener el procesamiento con un error claro que identifique la forma afectada y las claves canónicas en conflicto.
- **SI** la configuración de aliases es `{}`, **ENTONCES el sistema deberá** funcionar sin equivalencias semánticas y aplicar solo normalización técnica.
- **SI** la configuración de aliases no existe, no puede leerse, no es un objeto, contiene claves canónicas vacías, contiene valores que no son listas, contiene aliases no textuales, contiene aliases vacíos o contiene conflictos, **ENTONCES el sistema deberá** abortar con error claro en español sin modificar resultados anteriores.
- **SI** se reciben aliases nulos, vacíos, no textuales, alias no lista o clave canónica no válida, **ENTONCES el sistema deberá** no ignorarlos silenciosamente; la configuración se considera inválida.
- **SI** hay que ampliar equivalencias, **ENTONCES el sistema deberá** requerir una modificación explícita de la configuración; no debe modificarla automáticamente a partir del informe de revisión.

### RF-06 — Construir el conjunto completo de tags observados, incluidos los de conteo cero

El diccionario contiene todos los tags válidos observados en `tags` de noticias incluidas, canonicalizados mediante aliases y deduplicados por clave técnica/canónica, independientemente de si sus contadores son cero. No contiene claves canónicas configuradas que no hayan sido observadas ni aliases como entradas independientes.

**Criterios de aceptación (EARS):**

- **CUANDO** una etiqueta válida procede del campo `tags` de al menos una noticia incluida, **el sistema deberá** incluirla en el diccionario.
- **SI** una etiqueta incluida no tiene coincidencias en `title` ni en `subtitle`, **ENTONCES el sistema deberá** conservar sus contadores `title = 0`, `subtitle = 0`, `total = 0`.
- **CUANDO** `tags` de noticias incluidas contiene `Rusia`, ` RUSIA `, `rusia`, `Rusia ` o variantes técnicas equivalentes, **el sistema deberá** generar una sola entrada.
- **CUANDO** no hay tags válidos observados, **el sistema deberá** generar un diccionario vacío, incluso si hay configuración de aliases, siempre que la configuración sea válida.
- **SI** una clave canónica de aliases no aparece en `tags` ni como alias observado, **ENTONCES el sistema deberá** no añadirla solo por estar configurada, haya o no coincidencias en `title`/`subtitle`.
- **SI** un tag técnico no cubierto tiene duplicados en `tags` de noticias incluidas, **ENTONCES el sistema deberá** producir una fila por clave interna, usando la primera aparición limpia como nombre visible y sin sumar duplicados procedentes de la lista `tags`, porque `tags` no es un campo de frecuencia sobre `title`/`subtitle`.
- **CUANDO** una etiqueta aparece una vez en `title` y una vez en `subtitle` en la misma noticia incluida o en noticias incluidas distintas, **el sistema deberá** contar una aparición por campo en cada ocurrencia correspondiente, no eliminar duplicados entre campos ni entre noticias.

### RF-07 — Contar apariciones correctamente en `title` y `subtitle`

Para cada tag canónica se cuentan todas las apariciones de su forma canónica y sus aliases configurados en todos los `title` y `subtitle` de noticias incluidas, con límites de palabra/frase, insensibilidad a mayúsculas, acentos, espacios y separadores cubiertos por normalización. No basta con una coincidencia por noticia.

**Criterios de aceptación (EARS):**

- **CUANDO** una forma canónica o alias aparece una o varias veces en el mismo `title`, **el sistema deberá** sumar todas las apariciones, no solo una por noticia.
- **CUANDO** una forma canónica o alias aparece en `title` o `subtitle` de varias noticias, **el sistema deberá** sumar todas las apariciones en el conjunto completo.
- **CUANDO** una forma canónica o alias aparece en `title`, **el sistema deberá** incrementar `title`. **CUANDO** aparece en `subtitle`, **el sistema deberá** incrementar `subtitle`. **CUANDO** aparece en ambos en la misma noticia, **el sistema deberá** incrementar ambos contadores por campo.
- **SI** `title` y `subtitle`, o `subtitle` de varias noticias, contienen la misma forma, **ENTONCES el sistema deberá** contar cada aparición por campo y no deduplicar entre campos ni entre noticias.
- **SI** la misma aparición aparece en `title` y también en `subtitle`, **ENTONCES el sistema deberá** contar una vez en `title` y otra en `subtitle`.
- **SI** `total` se calcula, **ENTONCES el sistema deberá** hacer `total = title + subtitle` para cada etiqueta.
- **CUANDO** se compara, **el sistema deberá** no distinguir mayúsculas ni minúsculas, ni letras con/sin marcas diacríticas o acentos correspondientes, conservando la excepción `ñ` frente a `n`.
- **CUANDO** se compara, **el sistema deberá** reconocer variantes de espacios repetidos, espacios iniciales/finales, espacios alrededor de guiones y variantes de guion cubiertas por la normalización técnica.
- **CUANDO** una etiqueta o frase aparece con puntuación antes o después, como `(IA)`, `IA.`, `IA,`, `IA;`, `IA:`, `IA?`, `IA!`, `IA)` o `¡IA!`, **el sistema deberá** contarla si la puntuación no forma parte de la forma buscada.
- **CUANDO** una frase completa aparece, aunque esté precedida o seguida de signos de puntuación o espacios, **el sistema deberá** contarla.
- **SI** una forma se encuentra dentro de otra palabra, **ENTONCES el sistema deberá** no contarla. Por ejemplo, `IA` no debe contar dentro de `familia`, `IAx`, `xIA`, `IA_2`, `IA2`, `2IA`, `IAñ`, `ñIA`, `IAá`, `áIA`, `IA_`, `_IA`, `IAé`, `éIA`, `IAí`, `íIA`, `IAó`, `óIA`, `IAú`, `úIA`.
- **SI** una forma se encuentra como palabra o frase completa separada por espacios, guiones, puntuación u otros límites no alfanuméricos permitidos, **ENTONCES el sistema deberá** contarla si la forma normalizada coincide.
- **CUANDO** se define el límite de palabra/frase, **el sistema deberá** considerar que letras, incluidas `ñ`, vocales acentuadas, dígitos y `_` forman parte de una palabra y bloquean coincidencias parciales; espacios y puntuación pueden servir como límites externos.
- **CUANDO** dos o más formas normalizadas idénticas pertenecen a la misma etiqueta, **el sistema deberá** buscarlas una sola vez para no contar la misma aparición repetidamente.
- **CUANDO** varias formas distintas de la misma etiqueta pueden coincidir en una región, **el sistema deberá** contar una aparición real por etiqueta canónica y por campo; las formas canónica/alias son alternativas de matching y no crean apariciones extra por sí mismas.
- **CUANDO** el mismo fragmento puede corresponder a dos etiquetas canónicas diferentes, **el sistema deberá** permitir que cada etiqueta contabilice su propia coincidencia.
- **SI** dos etiquetas canónicas diferentes comparten una subcadena, una frase contenida, una región solapada o una coincidencia en el mismo campo, **ENTONCES el sistema deberá** no aplicar exclusión global entre etiquetas distintas.
- **CUANDO** una etiqueta está en `tags` pero no se encuentra en `title` ni `subtitle`, **el sistema deberá** conservarla con contadores a cero.
- **CUANDO** un campo `title` o `subtitle` está ausente, nulo, no textual o vacío, **el sistema deberá** tratarlo como texto vacío y no abortar por ese campo.

### RF-08 — Exportar el diccionario JSON

El resultado JSON debe permitir leer y reutilizar el diccionario sin perder caracteres españoles ni nombres propios, manteniendo orden estable y conteos verificables.

**Criterios de aceptación (EARS):**

- **CUANDO** se genera la salida JSON, **el sistema deberá** crear un objeto en el que cada clave es el nombre canónico del tag.
- **CUANDO** se genera la salida JSON, **el sistema deberá** incluir para cada tag `title`, `subtitle`, `total`.
- **CUANDO** se genera la salida JSON, **el sistema deberá** usar enteros no negativos; `total` será la suma exacta de `title` y `subtitle`.
- **CUANDO** se genera la salida JSON, **el sistema deberá** incluir tags observados con `title`, `subtitle`, `total` iguales a cero si no hay coincidencias.
- **CUANDO** se genera la salida JSON, **el sistema deberá** incluir caracteres españoles legibles, como `á`, `é`, `í`, `ó`, `ú`, `ñ`, `ü`, sin escaparlos innecesariamente.
- **CUANDO** se genera la salida JSON, **el sistema deberá** usar codificación UTF-8 e indentación legible.
- **CUANDO** se ordenan entradas, **el sistema deberá** ordenar por `total` descendente y, en empate, por nombre canónico ascendente usando `casefold()`.
- **SI** un nombre canónico contiene comas, comillas, acentos, saltos de línea, puntuación o espacios, **ENTONCES el sistema deberá** conservar el valor correcto sin inventar transformaciones adicionales.
- **SI** una ejecución anterior tiene resultados, **ENTONCES el sistema deberá** reemplazarlos con el resultado completo de la ejecución actual solo tras procesar correctamente la entrada.

### RF-09 — Exportar el diccionario CSV

El CSV tabular debe contener la misma información que el JSON con formato seguro y columnas estables.

**Criterios de aceptación (EARS):**

- **CUANDO** se genera el CSV de diccionario, **el sistema deberá** usar codificación UTF-8 con BOM para Excel.
- **CUANDO** se genera el CSV de diccionario, **el sistema deberá** incluir exactamente las columnas `tag`, `title`, `subtitle`, `total`, en ese orden.
- **CUANDO** se genera el CSV de diccionario, **el sistema deberá** usar `tag` para el nombre canónico, `title` para apariciones en título, `subtitle` para apariciones en entradilla/subtítulo y `total` para la suma.
- **CUANDO** se ordenan filas, **el sistema deberá** usar `total` descendente y nombre canónico ascendente por `casefold()` en empate, igual que JSON.
- **CUANDO** se escriben filas, **el sistema deberá** escapar correctamente comas, comillas, saltos de línea, caracteres españoles, acentos, `ñ`, `ü`, puntuación y contenido que pueda confundirse con separadores.
- **SI** no hay tags, **ENTONCES el sistema deberá** generar el CSV con cabecera `tag,title,subtitle,total` y sin filas de datos.
- **CUANDO** el JSON contiene `Unión Europea`, `Inteligencia artificial`, `Guerra Rusia-Ucrania`, `Estados Unidos`, `Rusia`, `Ucrania`, `EE. UU.` o nombres con comas/quote, **el sistema deberá** conservarlos correctamente; los nombres observados proceden de `tags`, no de `body` ni otros campos.

### RF-10 — Generar el informe de tags observados sin equivalencia semántica

Se debe listar para revisión humana todo tag técnico observado que no esté cubierto por una clave canónica o alias configurado. No se sugieren aliases, fusiones, categorías ni correcciones automáticas.

**Criterios de aceptación (EARS):**

- **CUANDO** se genera el informe, **el sistema deberá** incluir las columnas `observed_tag`, `normalized_tag`, `status`.
- **CUANDO** un tag válido observado en `tags` no corresponde a una clave canónica ni a un alias configurado, **el sistema deberá** incluir una fila con `status = unreviewed`.
- **CUANDO** un tag válido observado en `tags` corresponde a una clave canónica o alias configurado, **el sistema deberá** no incluirlo en el informe.
- **CUANDO** hay varias apariciones técnicamente equivalentes del mismo tag no cubierto, **el sistema deberá** producir una sola fila por `normalized_tag`, usando la primera forma limpia observada como `observed_tag`.
- **CUANDO** un tag no cubierto aparece con distinta capitalización, acentuación, espacios, guiones o separadores cubiertos por la normalización, **el sistema deberá** normalizar la clave para deduplicar y usar la primera aparición limpia como forma legible.
- **CUANDO** `normalized_tag` se rellena, **el sistema deberá** usar la representación técnica interna usada para comparaciones, sin aplicar `title()`, sin cambiar la etiqueta legible exportada por el diccionario y sin inventar equivalencias.
- **CUANDO** se ordena el informe, **el sistema deberá** ordenar alfabéticamente por `normalized_tag`.
- **SI** todos los tags observados están cubiertos por aliases o claves canónicas, **ENTONCES el sistema deberá** generar igualmente el informe con cabecera y sin filas.
- **SI** no hay tags observados, **ENTONCES el sistema deberá** generar igualmente el informe con cabecera y sin filas.
- **CUANDO** se escribe el informe, **el sistema deberá** escapar correctamente comas, comillas, saltos de línea y otros caracteres especiales; usar codificación UTF-8 con BOM.

### RF-11 — Fallar con errores claros y sin dañar resultados anteriores

La ejecución debe abortar ante errores bloqueantes, con información suficiente para corregir la entrada o configuración, sin producir resultados incompletos ni sobrescribir resultados válidos anteriores.

**Criterios de aceptación (EARS):**

- **SI** ocurre un error de red, timeout, respuesta HTTP no correcta, JSON inválido, estructura inesperada, noticia no objeto, tags de alias no válidos, error de lectura de aliases, alias conflictivo, clave canónica en conflicto, configuración inválida u otro error bloqueante, **ENTONCES el sistema deberá** detener el procesamiento con un mensaje claro en español que indique el problema y el contexto necesario.
- **SI** hay un conflicto de alias, **ENTONCES el sistema deberá** identificar el alias o forma normalizada en conflicto y las claves canónicas implicadas.
- **SI** hay error de estructura en una noticia, **ENTONCES el sistema deberá** indicar qué entrada o campo estructural no puede validarse; no se aplica esta exigencia a campos expresamente permisivos como `tags`, `title`, `subtitle`, tags inválidos dentro de `tags`, `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash` o extras. `scraped_at` inválido excluye la noticia por no poder verificar la ventana temporal; no es un error de estructura.
- **SI** la ejecución termina con error, **ENTONCES el sistema deberá** no modificar resultados anteriores.
- **SI** la ejecución termina con error, **ENTONCES el sistema deberá** no crear resultados parciales ni dejar un conjunto mezclado de salidas nuevas y antiguas.
- **SI** la entrada no se ha descargado, validado y procesado correctamente, **ENTONCES el sistema deberá** no sobrescribir resultados anteriores.
- **SI** la configuración de aliases no se ha leído y validado correctamente, **ENTONCES el sistema deberá** no sobrescribir resultados anteriores.
- **SI** falla la escritura de cualquiera de las salidas, **ENTONCES el sistema deberá** no dejar salidas parciales, no mezclar versiones, no borrar resultados anteriores por una ejecución fallida y no declarar éxito.
- **CUANDO** una ejecución finaliza correctamente, **el sistema deberá** generar las tres salidas completas; no debe publicarse solo una o dos.
- **SI** hay tags inválidos dentro de `tags`, `title`/`subtitle` inválidos, `tags` ausente, nulo o mal tipado, o `tags` contiene entradas no textuales, **ENTONCES el sistema deberá** no abortar por ellos; aplicar las reglas permisivas de RF-02 y RF-04.

### RF-12 — Garantizar resultado determinista, repetible y acotado

La funcionalidad debe producir los mismos resultados para la misma entrada, configuración, orden estable de entrada y hora de referencia, sin aleatoriedad, red adicional, memoria entre ejecuciones ni servicios externos. En particular, para la misma entrada exacta y la misma hora de referencia no puede haber resultados distintos. Ejecuciones reales en momentos distintos pueden excluir noticias que dejen de tener menos de 24 horas.

**Criterios de aceptación (EARS):**

- **CUANDO** se ejecuta la funcionalidad dos veces con la misma entrada, la misma configuración y la misma hora de referencia, **el sistema deberá** producir exactamente los mismos diccionarios, contadores, formas visibles, orden, escapado y contenido en las tres salidas.
- **CUANDO** una ejecución se repite sobre resultados anteriores, **el sistema deberá** no acumular conteos; los resultados se derivan solo de la entrada actual, la configuración actual y la hora de referencia.
- **CUANDO** hay empates, **el sistema deberá** usar los criterios de ordenación especificados; **CUANDO** hay duplicados, **el sistema deberá** usar la primera aparición limpia según el orden de la fuente.
- **SI** hay variantes que no afectan a la clave interna, **ENTONCES el sistema deberá** contar todas sus apariciones en `title`/`subtitle`, pero no crear varias etiquetas.
- **El sistema deberá** poder ejecutarse sin modelos de IA, clustering, embeddings, servicios externos, bases de datos, caché persistente ni API keys.
- **CUANDO** se procesa `body`, `date`, `hash` u otros campos no permitidos si están presentes, **el sistema deberá** no influir en conteos, formas visibles, informe de revisión ni errores de contenido. `scraped_at`, en cambio, influye únicamente en el filtro temporal.
- **SI** la configuración incluye equivalencias, **ENTONCES el sistema deberá** aplicar solo las explícitas; no generar aliases ni canonicalizaciones semánticas nuevas.

## Requisitos no funcionales

- **Idioma único:** documentación, nombres públicos que se definan posteriormente, logs, mensajes informativos y mensajes de error se escribirán en español, conforme a la constitución del proyecto. Los nombres de campos externos (`tags`, `title`, `subtitle`, `observed_tag`, `normalized_tag`, `status`, `tag`, `total`, etc.) permanecen como contrato literal cuando sean necesarios.
- **Sin dependencias ni servicios añadidos:** implementación posterior con biblioteca estándar en la medida de lo posible; no añadir dependencias, servicios, capas o infraestructura sin necesidad demostrable. No usar LLM, IA generativa, embeddings, NER, Entity Linking, Wikidata, clustering ni modelos de clasificación.
- **Separación lógica:** la adquisición, validación, normalización, conteo y exportación no dependerán de componentes visuales, web, dashboards ni otra interfaz. La funcionalidad debe poder probarse y ejecutarse sin interfaz gráfica.
- **Pruebas obligatorias y sin red:** toda implementación debe incluir pruebas automatizadas deterministas, ejecutables sin red ni APIs externas. Las pruebas deben usar fixtures locales, no depender de GitHub, periódicos ni disponibilidad de la fuente remota.
- **Validación:** validar estructura mínima, tipos de campos permitidos, tags inválidos dentro de listas, alias válidos, conflictos normalizados, contadores no negativos, `total`, orden, JSON/CSV y Unicode.
- **Robustez y errores:** errores de entrada y red se tratan explícitamente; no se capturan errores genéricos sin registrar contexto; no se ocultan fallos; no se producen resultados a medias. Los mensajes públicos y logs son claros y en español.
- **Timeout y respuesta HTTP:** el acceso remoto debe tener timeout razonable, verificar respuesta correcta, proporcionar errores comprensibles y no reintentar de forma que cambie la entrada o duplique conteos salvo que una ejecución nueva vuelva a calcular todo desde cero.
- **UTF-8:** entrada/salida UTF-8; JSON mantiene caracteres legibles; CSV UTF-8 con BOM; caracteres españoles, acentos, `ñ`, `ü`, comas, comillas, saltos de línea y puntuación se manejan correctamente.
- **Determinismo:** normalización estable, ordenación estable, no aleatoriedad, no marcas temporales en resultados, no dependencia de directorio de trabajo accidental, no acumulación entre ejecuciones.
- **Configuración humana:** aliases son configuración editable manual, versionada y válida; `{}` significa no hay alias; no se modifican automáticamente; errores identifican qué corregir. No se cambian esquemas ni datos existentes; si se reutilizan, se conservan compatibilidad y validación explícitas.
- **Acotación:** procesar solo la fuente y los campos indicados; no persistencia adicional; no scraping; no clasificación temática; no creación automática de categorías; no análisis de noticias completas más allá de `title` y `subtitle`.
- **Calidad:** código y tests posteriores deben mantener funciones pequeñas, responsabilidades claras, nombres descriptivos en español, type hints y reglas de normalización no duplicadas; una spec aprobada debe reflejarse en código y tests sin añadir funcionalidad no solicitada.

## Casos límite

1. `tags` ausente, nulo, no lista, lista vacía, con `null`, con números, con booleanos, con objetos, con cadenas vacías, con espacios repetidos, con entradas no textuales o con duplicados.
2. `tags` contiene `Rusia`, ` RUSIA `, `rusia`, `Rúsia`, `Rusia -`, `Rusia-`, `Rusia -Ucrania`, `Rusia- Ucrania`, `Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia–Ucrania`, `Rusia—Ucrania`, `Rusia‐Ucrania`, `Rusia‑Ucrania`, `Rusia‒Ucrania`, `Rusia―Ucrania`, `Rusia−Ucrania`, o puntuación adicional; solo las formas técnicamente equivalentes previstas se consolidan; `Rúsia` corresponde a `Rusia` por insensibilidad a acentos. `Rusia -` no es por sí solo `Rusia-Ucrania`, pero `Rusia` cuenta dentro de `Rusia -`, `Rusia-`, `Rusia -Ucrania`, `Rusia- Ucrania`, `Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia–Ucrania`, `Rusia—Ucrania`, `Rusia‐Ucrania`, `Rusia‑Ucrania`, `Rusia‒Ucrania`, `Rusia―Ucrania`, `Rusia−Ucrania` como palabra completa. `Rusia -` no se equipara como tag completo a `Rusia`.
3. `tags` contiene `Guerra Rusia-Ucrania`, `Guerra Rusia - Ucrania`, ` Guerra   Rusia-Ucrania `; se consolidan tras normalización.
4. `tags` contiene `Estados Unidos` y alias `EEUU`, `EE. UU.`, `EE. UU`, `USA`, `U.S.A.`, `EEUU.`, u otros alias; solo cuentan los alias configurados; `U.S.A.` no equivale a `USA` si no está en la misma equivalencia, puntos no se eliminan automáticamente.
5. `tags` contiene `Europa`, `Unión Europea`, `UE`, `Rusia`, `Guerra Rusia-Ucrania`, `Inteligencia artificial`, `IA`, `AI`, `Artificial Intelligence`; no se fusiona nada salvo alias explícitos. `IA`, `AI`, `Artificial Intelligence` no son alias de `Inteligencia artificial` si no están configurados. `UE` no equivale a `Unión Europea` si no está configurado.
6. `title`, `subtitle`, `title` + `subtitle`, `body`, `body` + `subtitle`, `title` + `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash`, `scraped_at` reciente, `scraped_at` antiguo, `scraped_at` inválido, `subtitle` nulo, `subtitle` numérico, `subtitle` objeto, `title` vacío, `title` con espacios repetidos, `subtitle` con acentos o puntuación.
7. Un tag aparece en `title` varias veces, en `subtitle` varias veces, en `title` y `subtitle`, en varias noticias, con puntuación antes/después, con acentos/capitalización/espacios/guiones variantes, con forma canónica + aliases, o con alias duplicado normalizado.
8. Una forma aparece dentro de otra palabra: `IA` en `familia`, `IA` en `familiaIA`, `IA` en `IAmos`, `Rusia` en `RusiaX`, `Rusia` en `Rusia_`, `Rusia` en `Rusia2`, `Unión` en `UniónEuropea`, `Europa` en `EuropaX`, `Estados` en `EstadosUnidos`, `IA` en `IA_`, `IA` en `_IA`, `IA` en `IA2`, `IA` en `2IA`. `Rusia` en `Rusia-Ucrania`, en cambio, es una palabra completa separada por guion y coincide si `Rusia` es una etiqueta conocida; eso no convierte `Rusia` en alias de `Guerra Rusia-Ucrania`.
9. Una frase completa aparece rodeada de puntos, comas, paréntesis, comillas, signos de exclamación, signos de interrogación, dos puntos, punto y coma, espacios o saltos de línea.
10. Una frase contiene espacios iniciales/finales, espacios repetidos, espacio antes/después de guion, guion normal, guion corto, guion medio, guion largo, signo menos o variantes Unicode de guion.
11. Una frase contiene puntuación no normalizada, como puntos, comas, barras, guiones bajos, paréntesis o comillas; no se consideran equivalentes salvo que puedan servir como límite externo.
12. `ñ` frente a `n`, `ñ` frente a `n` + combining tilde, `á` frente a `a`, `é` frente a `e`, `í` frente a `i`, `ó` frente a `o`, `ú` frente a `u`, `ü` frente a `u`, `Rúsia` frente a `Rusia`, `España` frente a `Espana`, `Niño` frente a `Nino`.
13. Nombre visible sin alias con capitalización inusual, sigla, nombre propio, acrónimo, acentos, `ñ`, `ü`, puntuación interna, espacios iniciales/finales o espacios repetidos; se conserva la primera forma limpia, no se aplica `title()`.
14. `aliases` vacío `{}`; `aliases` ausente; `aliases` ilegible; `aliases` con JSON inválido; `aliases` con raíz no objeto; clave canónica vacía; clave canónica válida con lista vacía; valor no lista; valor nulo; lista de aliases con `null`, no textuales, vacíos o solo espacios; alias igual a canonical; alias duplicado; alias duplicado técnico; alias en conflicto con otro canonical; alias en conflicto con otro alias; canonical en conflicto con otro canonical; canonical en conflicto con otro alias; alias con acentos, `ñ`, guiones, espacios o mayúsculas.
15. Canonical o alias con comas, comillas, saltos de línea, puntos, paréntesis, dos puntos, punto y coma, signos de exclamación/interrogación, `á`, `é`, `í`, `ó`, `ú`, `ñ`, `ü`, `EE. UU.`, `Guerra Rusia-Ucrania`, `Unión Europea`.
16. Una etiqueta válida no se encuentra en `title` ni `subtitle`; no queda excluida.
17. No hay noticias; no hay tags válidos; no hay coincidencias; no hay tags no cubiertos; no hay output previo; hay output previo; hay output previo y la ejecución falla.
18. Una lista raíz contiene `null`, cadena, número, booleano, lista, objeto no noticia u otra entrada no objeto; se aborta con error claro.
19. Una lista raíz contiene noticias con campos extra malformados; se ignoran si no son `title`, `subtitle`, `tags`.
20. Una ejecución con input inválido, JSON inválido, error remoto, error HTTP, timeout, error de aliases, conflicto, error de procesamiento o error de escritura no modifica resultados anteriores, no crea resultados parciales, no sobrescribe, no borra y no publica éxito.
21. Una ejecución válida con resultado vacío sí genera todas las salidas vacías correctas y no conserva resultados antiguos.
22. Los contadores `title`, `subtitle`, `total`, incluidos ceros, son enteros; `total` siempre coincide con `title + subtitle`.
23. `title` y `subtitle` contienen el mismo contenido; se cuenta separado por campo. `tags` no incrementa contadores por sí mismo. `body` no incrementa contadores aunque contenga todas las coincidencias.
24. Un mismo tag aparece con forma original distinta en `tags`, pero canónico o alias en `title`/`subtitle`; las apariciones en `title`/`subtitle` se cuentan y la clave canónica se incluye por `tags`.
25. Un mismo fragmento de texto sirve a dos canonicos distintos; ambos pueden contarlo. Un mismo canónico no recibe apariciones adicionales porque varias de sus propias formas se solapen o coincidan con el mismo fragmento.

## Fuera de alcance

No implementar en esta funcionalidad:

- Extracción automática de tags nuevos a partir del contenido, `title`, `subtitle`, `body` ni otros campos.
- NER, Entity Linking, Wikidata, enriquecimiento externo ni verificación de entidades.
- LLM, IA generativa, embeddings, modelos de clasificación ni decisiones asistidas por modelos.
- Clustering, relaciones semánticas automáticas, fusión automática de conceptos, sugerencias de fusiones, sugerencias de aliases, detección de tendencias ni análisis histórico más allá de la entrada de noticias de las últimas 24 horas.
- Clasificación temática, creación automática de categorías, relevancia, sentimiento, ranking temático ni scoring distinto del orden por frecuencia.
- Bases de datos, almacenamiento remoto, servicios externos, caché persistente, memoria entre ejecuciones ni reutilización de resultados anteriores como entrada.
- Scraping de URL individuales de noticias, páginas de periódicos, enlaces, imágenes ni recursos relacionados.
- Análisis de `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash` ni otros campos para calcular frecuencias, crear tags, clasificar o completar aliases. `scraped_at` se usa únicamente como filtro temporal.
- Interfaces web, dashboards, aplicaciones gráficas, componentes visuales, APIs públicas, notificaciones ni automatizaciones recurrentes.
- Modificar automáticamente la configuración de aliases, instrucciones del proyecto, la constitución, datos fuente ni esquemas existentes.
- Añadir dependencias, servicios, capas o abstracciones no necesarias.
- Funcionalidades no solicitadas aunque puedan ser útiles; cualquier ampliación requiere decisión explícita y especificación separada.

## Criterios de finalización

### Para considerar esta especificación completa

- [ ] La constitución del proyecto ha sido respetada.
- [ ] Contexto, objetivo, datos, requisitos funcionales `RF-x`, requisitos no funcionales, casos límite, exclusiones, finalización y dudas abiertas están incluidos.
- [ ] Todos los criterios de aceptación de requisitos funcionales usan notación EARS en español.
- [ ] Queda claro el **qué** y el **por qué**, sin diseño interno, stack, arquitectura ni nombres de ficheros de implementación.
- [ ] Las respuestas del usuario han resuelto contradicciones sobre `title`/`subtitle`, exclusión de `body`, columnas, errores, normalización, aliases, deduplicación, conteo, salida con ceros, exclusiones y ausencia de configuración.
- [ ] No se ha escrito código.

### Para considerar la funcionalidad terminada tras aprobar esta spec

1. Existe una implementación que cumple todos los `RF-x` sin añadir funcionalidad fuera de alcance.
2. Se descarga correctamente la fuente JSON única y se valida la estructura mínima.
3. Se extraen solo los tags de `tags`; solo `title` y `subtitle` se usan para conteos.
4. Se conservan todos los tags válidos observados, incluidos contadores a cero.
5. Se consolidan duplicados técnicos: Unicode, espacios, capitalización, acentos con excepción `ñ`, guiones y separadores cubiertos; no se fusiona `ñ` con `n`.
6. Se consolidan aliases semánticos configurados hacia la clave canónica; el alias implícito incluye la propia clave; `{}` funciona; no se añaden aliases automáticamente.
7. Se valida que `aliases` exista, pueda leerse, tenga formato válido, claves no vacías, valores lista, aliases no vacíos, aliases textuales, sin colisiones ni conflictos tras normalización; un conflicto identifica alias/forma y claves canónicas.
8. Se buscan forma canónica y aliases como palabras/frases completas, en todas las noticias incluidas, en `title` y `subtitle`, con insensibilidad a mayúsculas, acentos cubiertos, espacios y separadores cubiertos, sin coincidencias dentro de otras palabras.
9. No se deja pasar `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash`, ni otros campos en el conteo. `scraped_at` no añade conteos; solo filtra noticias de menos de 24 horas.
10. Se cuentan todas las apariciones, no solo una por noticia; `title`, `subtitle`, `total`; total suma; no se deduplican apariciones reales entre noticias ni entre `title` y `subtitle`; no se doble cuenta una aparición por varias formas; no se excluye entre canónicos distintos; `IA` no coincide dentro de `familia`.
11. Tags incompletos o inválidos en noticias se tratan según RF-02; noticias no objeto, JSON invalido, raíz no lista, errores remotos/HTTP/timeout, errores de aliases y conflictos según RF-11/RF-12.
12. Se generan las tres salidas completas: diccionario JSON, diccionario CSV y revisión `unreviewed`.
13. JSON UTF-8 indentado con caracteres españoles; CSV UTF-8 con BOM; columnas `tag,title,subtitle,total`; informe `observed_tag,normalized_tag,status`.
14. Orden `total` descendente + `casefold()` del nombre; informe por `normalized_tag`; determinismo; misma entrada/configuración/hora de referencia produce misma salida; ejecuciones no acumulan.
15. El informe contiene una fila por tag técnico no cubierto, no inventa alias; informe vacío con cabecera si no hay pendientes; no se usan datos excluidos para sugerir alias.
16. Las salidas no se crean ni modifican ante error; no se escriben resultados parciales; no se sobrescriben resultados anteriores sin ejecución correcta; no se deja conjunto mezclado; resultados previos se conservan si la ejecución falla; ejecución válida vacía reemplaza por resultado vacío correcto.
17. Mensajes de error y logs en español; errores claros, contextuales y bloqueantes donde corresponde; errores permisivos no bloqueantes solo para `tags` inválidos, `title`/`subtitle` no textual, `tags` no lista, `tags` ausente/nulo y `tags` invalidos dentro de lista.
18. No se requieren API keys, modelos, bases de datos, servicios externos, dependencias de ejecución añadidas ni acceso más allá de la fuente única.
19. Pruebas automatizadas deterministas sin red cubren normalización técnica, acentos con `ñ`, guiones, espacios, capitalización, deduplicación, puntuación, límites de palabra, frases, aliases, canonical + aliases, conflictos, `{}` aliases, ausencia/invalidez de aliases, canonical + alias conflicts, alias duplicados, tags invalidos, `title`/`subtitle` invalidos, `tags` invalidos, no objeto raíz, JSON invalido, estructura raíz invalida, campos `title`, `subtitle`, `tags`, campos no utilizados, varias noticias, varias apariciones, `title` + `subtitle`, contadores cero, `total`, orden, Unicode, CSV/JSON, informe vacío/no vacío, errores bloqueantes, preservación de resultados, no resultados parciales, repetibilidad, exclusión de `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash`, filtro y no conteo de `scraped_at`, no scraping, no creación automática, no conceptos relacionados fusionados y no exclusión global entre canónicos.
20. Se ejecuta toda la batería de pruebas.
21. Se ejecuta con un fixture local representativo, sin red, y se verifica que se producen las tres salidas, que los recuentos coinciden con `title`, `subtitle`, `total`, que el orden es correcto, que `total = title + subtitle`, que no hay conteo desde `body`, que `title`/`subtitle` son los únicos textos analizados, que los invalidos se tratan correctamente y que una segunda ejecución no acumula.
22. Se documenta, cuando toque implementar, cómo configurar aliases, cómo expresar `{}` alias vacío, qué formas normalizadas son equivalentes, qué campos no se usan, qué errores son bloqueantes, qué tags se ignoran, qué salidas se generan, qué significa `unreviewed`, qué ordenación se aplica y cómo ejecutar el programa desde el proyecto; no se documenta en esta spec el stack ni la arquitectura interna.
23. Se informa de ficheros creados o modificados, pruebas ejecutadas, resultado real y limitaciones conocidas; no se da por finalizado ningún requisito no verificado.
24. Si algún requisito o contradicción no está resuelto, queda marcado como `[NECESITA ACLARACIÓN]`; no se completa con suposiciones.

## Dudas abiertas

No quedan dudas pendientes dentro del alcance confirmado.

Las contradicciones encontradas quedan resueltas por las respuestas del usuario y por la sección “Contradicciones y decisiones ya cerradas”; no se modifican instrucciones previas. Cualquier ampliación o interpretación no cubierta por esta spec debe marcarse como `[NECESITA ACLARACIÓN]` y no implementarse por suposición.
