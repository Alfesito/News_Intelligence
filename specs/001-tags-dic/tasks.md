# Tareas — Diccionario global de tags

**Fuente:** `specs/001-tags-dic/spec.md`
**Plan:** `specs/001-tags-dic/plan.md`
**Spec objetivo:** funcionalidad 001; no incluye funcionalidades fuera de alcance.

Cada tarea está dimensionada para **máximo 30 minutos**. Las tareas aparecen en orden de dependencia. No se considera completada una tarea si su verificación no se ha ejecutado.

---

## 1. Preparación mínima

- [x] **T-001 — Crear el esqueleto mínimo del proyecto**
  - **RF:** RF-01, RF-12
  - **Hecho cuando:** `python -m news_tags --help` funciona desde la raíz en un entorno limpio; no se añaden dependencias; no se modifican datos ni esquemas existentes; `git diff --check` pasa.

- [x] **T-002 — Crear la configuración de aliases vacía sin sobrescribir**
  - **RF:** RF-05
  - **Hecho cuando:** existe `config/aliases.json` con `{}` si no existía; si ya existía, permanece intacto; una prueba local confirma que `{}` es válido.

- [x] **T-003 — Crear fixture local representativo**
  - **RF:** RF-01, RF-02, RF-03, RF-04, RF-05, RF-07
  - **Hecho cuando:** existe un JSON local con varias noticias, `title`, `subtitle`, `tags`, campos no utilizados, alias/canónico, duplicados, acentos, `ñ`, guiones, puntuación, `title`/`subtitle` ausente o nulo y `tags` inválido; no requiere red.

- [x] **T-004 — Crear aliases de prueba local**
  - **RF:** RF-05, RF-07
  - **Hecho cuando:** una fixture contiene al menos `Estados Unidos`, `Inteligencia artificial`, `Guerra Rusia-Ucrania`, aliases con variantes técnicas y conflicto reservado para pruebas; no se modifica la configuración real por estas pruebas.

- [x] **T-005 — Definir contratos internos de datos**
  - **RF:** RF-02, RF-06, RF-07, RF-08, RF-10
  - **Hecho cuando:** están tipadas `NoticiaValidada`, `Contadores`, `EntradaDiccionario`, `EntradaRevision`, `AliasCanonico`, `FormaBusqueda`; `total = title + subtitle`; todos los contadores son enteros no negativos.

---

## 2. Normalización técnica

- [x] **T-006 — Probar clave interna básica**
  - **RF:** RF-04
  - **Hecho cuando:** tests locales fallan para capitalización, espacios iniciales/finales, espacios repetidos, NFKC, `casefold`, acentos, `ñ`, `ñ` vs `n`, `á` vs `a`, `é` vs `e`, `í` vs `i`, `ó` vs `o`, `ú` vs `u`, `ü` vs `u`, `Rusia`, `RUSIA`, `Rúsia`, `Rusia `, `Rusia  `; se ejecutan sin red.

- [x] **T-007 — Implementar normalización básica de clave**
  - **RF:** RF-04
  - **Hecho cuando:** `normalizar_clave` aplica NFKC, recorta, colapsa Unicode whitespace, aplica `casefold`, elimina marcas diacríticas preservando `ñ`, no reduce `ñ` a `n`, no altera la etiqueta legible original; los tests de T-006 pasan.

- [x] **T-008 — Probar variantes de guiones y espacios**
  - **RF:** RF-04, RF-07
  - **Hecho cuando:** tests verifican `Guerra Rusia-Ucrania`, `Guerra Rusia - Ucrania`, `Guerra Rusia- Ucrania`, `Guerra Rusia -Ucrania`, ` Guerra   Rusia-Ucrania `, `Rusia -Ucrania`, `Rusia- Ucrania`, `Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia–Ucrania`, `Rusia—Ucrania`, `Rusia‐Ucrania`, `Rusia‑Ucrania`, `Rusia‒Ucrania`, `Rusia―Ucrania`, `Rusia−Ucrania`, `Rusia\t-\nUcrania`; `Europa` no equivale a `Unión Europea`; `Rusia` no equivale a `Guerra Rusia-Ucrania`.

- [x] **T-009 — Implementar normalización de guiones y espacios**
  - **RF:** RF-04, RF-07
  - **Hecho cuando:** las variantes `-`, `‐`, `‑`, `‒`, `–`, `—`, `―`, `−` y NFKC-compatibles producen la misma clave; los espacios alrededor de guiones se eliminan; los espacios entre palabras sin guion no se eliminan; otros signos de puntuación no se normalizan por sí solos; T-008 pasa.

- [x] **T-010 — Probar limpieza de forma visible**
  - **RF:** RF-04, RF-06, RF-10
  - **Hecho cuando:** tests verifican recorte de bordes, colapso interno, conservación de capitalización, acentos, siglas, nombres propios, `ñ`, `ü`, puntuación interna y orden de primera aparición; no se aplica `title()`.

- [x] **T-011 — Implementar limpieza de forma visible**
  - **RF:** RF-04, RF-06, RF-10
  - **Hecho cuando:** `limpiar_tag` solo recorta y colapsa espacios iniciales/finales/repetidos; conserva el resto; `observed_tag` y `nombre_visible` de tags sin alias usan la primera forma limpia observada; T-010 pasa.

- [x] **T-012 — Probar no coincidencias parciales**
  - **RF:** RF-07
  - **Hecho cuando:** tests verifican que `IA` no coincide en `familia`, `familiaIA`, `IAmos`, `IAx`, `xIA`, `IA_`, `_IA`, `IA2`, `2IA`, `IAñ`, `ñIA`, `IAé`, `éIA`, `IAí`, `íIA`, `IAó`, `óIA`, `IAú`, `úIA`, `IA_2`; `Rusia` no coincide en `RusiaX`, `Rusia_`, `Rusia2`; `Europa` no coincide en `EuropaX`; `Estados` no coincide en `EstadosUnidos`.

- [x] **T-013 — Implementar matching de palabra/frase completa**
  - **RF:** RF-07
  - **Hecho cuando:** se encuentran formas completas con límites externos de espacio, puntuación, inicio/fin; letras incluidas `ñ`, vocales acentuadas, dígitos y `_` bloquean coincidencias parciales; coincidencias precedidas/finales por `.`, `,`, `;`, `:`, `?`, `!`, `(`, `)`, `[`, `]`, `{`, `}`, comillas, `¡`, `¿`, `…`, `-`, `–`, `—`, `\n`, `\r`, `\t` cuentan si la forma normalizada coincide; `IA` no coincide dentro de `familia`.

- [x] **T-014 — Probar puntuación interna sin normalización extra**
  - **RF:** RF-04, RF-07
  - **Hecho cuando:** tests verifican `EE. UU.`, `U.S.A.`, `EE. UU`, `EEUU`, `USA`, `Estados Unidos`, `Guerra Rusia-Ucrania`, `Guerra Rusia - Ucrania`, `Unión Europea`, `Inteligencia artificial`, `IA`, `AI`, `Artificial Intelligence`, `España`, `Niño`, `Canción`, `Pingüino`; puntos, comas, barras, `_`, `:`, `;`, `?`, `!`, comillas, paréntesis no se eliminan por sí solos; `ñ` sigue sin equivaler a `n`.

---

## 3. Aliases y canonicalización

- [x] **T-015 — Validar existencia y lectura de `aliases`**
  - **RF:** RF-05, RF-11
  - **Hecho cuando:** test con `aliases` ausente, ilegible, JSON inválido, UTF-8 inválido, root no objeto, `null`, `[]`, cadena, número, booleano falla con error claro en español; `{}` pasa; no se modifican outputs.

- [x] **T-016 — Validar claves canónicas**
  - **RF:** RF-05, RF-11
  - **Hecho cuando:** clave `""`, `" "`, `"\t"`, `"\n"`, `"\r"`, `"\u00a0"`, `"\u3000"`, espacios Unicode y clave canónica vacía invalida la configuración; una clave no vacía pasa; la clave se conserva verbatim como nombre visible; no se aplica `title()` ni limpieza de salida.

- [x] **T-017 — Validar valores y aliases**
  - **RF:** RF-05, RF-11
  - **Hecho cuando:** valor no lista, `null`, lista con `null`, no textuales, `""`, `" "`, `"\t"`, `"\n"`, `"\r"`, espacios Unicode falla; lista vacía pasa; aliases válidos son cadenas no vacías; entradas inválidas dentro de `aliases` no se ignoran.

- [x] **T-018 — Rechazar claves JSON duplicadas en `aliases`**
  - **RF:** RF-05, RF-11
  - **Hecho cuando:** claves repetidas exactas y claves repetidas tras NFKC/`casefold`/acentos/guiones/espacios se rechazan antes de que el parser pierda información; colisiones tras normalización siguen validándose; no se aplica `last-wins`.

- [x] **T-019 — Construir formas de búsqueda por canónico**
  - **RF:** RF-04, RF-05, RF-07
  - **Hecho cuando:** cada canónico `C` incluye `C` + aliases `A1..An`; todas se normalizan; duplicados técnicos dentro de la misma equivalencia se deduplican; incluir `C` como alias no duplica; `Rusia` + `RUSIA`, `Rusia` + `Rúsia`, `Guerra Rusia-Ucrania` + `Guerra Rusia - Ucrania`, `Rusia-` + `Rusia -` etc. no producen formas extra equivalentes.

- [x] **T-020 — Detectar conflicto alias→canónicos**
  - **RF:** RF-05, RF-11
  - **Hecho cuando:** un alias normalizado que apunte a `C1` y `C2` aborta; error identifica alias/forma normalizada y claves canónicas en conflicto; prueba `Rusia` + `RUSIA`, `Rusia` + `Rúsia`, `Rusia-Ucrania` + `Rusia - Ucrania`, `Estados Unidos` + `Estados  Unidos`, `IA` + `Ia`, `IA` + `IÁ`, `ñ`, `n`, `n\u0303`, `ñ\u0303`, etc.; no se modifican outputs.

- [x] **T-021 — Detectar colisiones canónico-canónico**
  - **RF:** RF-05, RF-11
  - **Hecho cuando:** dos claves canónicas que colisionan por normalización abortan; error identifica claves; pruebas `Rusia`/`RUSIA`, `Rusia`/`Rúsia`, `Rusia `/`Rusia`, `Rusia\t`/`Rusia`, `Rusia-Ucrania`/`Rusia - Ucrania`, `Rusia-Ucrania`/`Rusia–Ucrania`, `Guerra Rusia-Ucrania`/`Guerra Rusia - Ucrania`, `Estados Unidos`/`Estados  Unidos`, `Estados Unidos`/`Estados-Unidos` cuando la normalización aplicable produzca la misma clave.

- [x] **T-022 — Detectar colisiones canónico-alias cruzadas**
  - **RF:** RF-05, RF-11
  - **Hecho cuando:** clave canónica `C2` que colisione con alias de `C1` aborta; clave canónica y alias dentro de la misma equivalencia no crean conflicto si son la propia forma o alias duplicada; error identifica forma afectada y claves canónicas; no hay `[NECESITA ACLARACIÓN]` silenciada.

- [x] **T-023 — Resolver tag observado a canónico**
  - **RF:** RF-04, RF-05, RF-06
  - **Hecho cuando:** tag observado con clave igual a `C` o a `A1..An` normalizados resuelve a `C`; alias no aparece como tag independiente; tag sin equivalencia usa su clave técnica y conserva primera forma limpia; `Europa`, `Unión Europea`, `Rusia`, `Guerra Rusia-Ucrania`, `Estados Unidos`, `EEUU`, `Inteligencia artificial`, `IA` no se fusionan salvo alias explícito.

- [x] **T-024 — Probar aliases no semánticos no se inventan**
  - **RF:** RF-05, RF-12
  - **Hecho cuando:** `Europa` no es alias de `Unión Europea`; `Rusia` no es alias de `Guerra Rusia-Ucrania`; `IA`, `AI`, `Artificial Intelligence` no son alias de `Inteligencia artificial` si no están configurados; `EEUU`, `EE. UU.`, `EE. UU`, `USA`, `U.S.A.`, `EEUU.`, `E.E.U.U.`, `United States` no son alias de `Estados Unidos` si no están configurados; no se sugiere ni añade nada.

---

## 4. Carga y validación de noticias

- [x] **T-025 — Implementar descarga HTTP de la fuente única**
  - **RF:** RF-01
  - **Hecho cuando:** descarga la URL única; timeout razonable; verifica respuesta correcta; errores de conexión, timeout, HTTP no correcto, lectura, encoding y JSON inválido producen mensajes claros en español; test simula respuesta válida, lista vacía, root no lista, JSON inválido, timeout y HTTP error sin red.

- [x] **T-026 — Prohibir fuentes y scraping adicionales**
  - **RF:** RF-01, RF-03, RF-12
  - **Hecho cuando:** test instrumentado confirma que no se piden URLs individuales, periódicos, Google Trends, Wikidata, APIs, `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash`, recursos relacionados ni otras fuentes; solo se accede a la fuente única. `scraped_at` se lee del JSON recibido para filtrar noticias; no implica acceso adicional.

- [x] **T-027 — Validar lista raíz y noticias**
  - **RF:** RF-01, RF-02, RF-11
  - **Hecho cuando:** root `[]` pasa; root `{}`, `null`, `""`, `"..."`, `1`, `true`, `"[]"`, `"Rusia"`, `"null"`, `"true"`, `NaN`, `Infinity`, `-Infinity` fallan; lista con `null`, cadena, número, booleano, lista, objeto no noticia u otra entrada no objeto aborta identificando índice; no hay outputs parciales.

- [x] **T-028 — Validar permisividad de `title`, `subtitle`, `tags`**
  - **RF:** RF-02, RF-11
  - **Hecho cuando:** `title`,`subtitle` ausente, `null`, no textual, numérico, booleano, lista, objeto, vacío, espacios, saltos, tabs, NBSP y `U+3000` no abortan y se tratan como `""`; `tags` ausente, `null`, no lista incluido texto/número/booleano/objeto se trata como `[]` sin aviso; campos extra malformados se ignoran; noticia no objeto no es permisiva.

- [x] **T-029 — Validar entradas dentro de `tags`**
  - **RF:** RF-02, RF-04, RF-11
  - **Hecho cuando:** en `tags`, `null`, no textuales, `""`, `" "`, `"\t"`, `"\n"`, `"\r"`, Unicode whitespace, `1`, `1.5`, `true`, `false`, `[]`, `{}`, números, objetos, booleanos se ignoran sin aviso; no se convierten a string; solo cadenas no vacías con contenido se procesan; cadenas `"Rusia"`, `"Rusia "`, `" Rusia"`, `"Rusia\t"`, `"Rusia\n"`, `"Rusia\u00a0"`, `"RUSIA"`, `"Rúsia"`, `"Rusia-Ucrania"`, `"Rusia - Ucrania"`, `"Rusia–Ucrania"`, `"Rusia—Ucrania"` se limpian/normalizan para matching.

- [x] **T-030 — Extraer solo campos permitidos**
  - **RF:** RF-03, RF-12
  - **Hecho cuando:** test con `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash`, `scraped_at`, `tags`, `title`, `subtitle`, `subtitle`, `body`, `subtitle`, `title`, `id`, `url`, `schema`, `extra`, `body`, `title`, `subtitle`, `tags`, etc. confirma que `scraped_at` solo filtra por ventana; `tags` solo construye catálogo; `title` y `subtitle` solo aportan conteos; nada más influye; no se crean tags desde contenido no listado.

---

## 5. Conteo global

- [x] **T-031 — Construir registro de observados**
  - **RF:** RF-04, RF-06
  - **Hecho cuando:** todos los `tags` válidos de todas las noticias incluidas se incluyen; resueltos por clave canónica; deduplicados; con `title=0`, `subtitle=0`, `total=0`; `Rusia`, `RUSIA`, `Rusia`, `Rusia `, `Rusia\t`, `Rusia\n`, `Rusia\u00a0`, `Rusia  `, `Rusia`, `Rúsia`, `Rusia-Ucrania`, `Rusia-Ucrania`, etc. solo duplican si la normalización los equipara; `Rusia`, `Rusia-`, `Rusia -`, `Rusia -Ucrania`, `Rusia- Ucrania`, `Rusia -Ucrania`, `Rusia-Ucrania`, `Rusia - Ucrania`, `RusiaX`, `Rusia2`, `Rusiaé`, `Rusiañ`, `Rusia.`, `Rusia,`, `Rusia;`, `Rusia:`, `Rusia?`, `Rusia!`, `Rusia(`, `Rusia)`, `Rusia[`, `Rusia]`, `Rusia{`, `Rusia}`, `Rusia'`, `Rusia"`, `Rusia_`, etc. no se fusionan indebidamente.

- [x] **T-032 — Preservar primera forma observada limpia**
  - **RF:** RF-04, RF-06, RF-10
  - **Hecho cuando:** ante duplicados sin alias, se conserva la primera aparición limpia según orden de la fuente; ante `Rusia`, `RUSIA`, `Rusia`, `Rusia `, `Rusia\t`, `Rusia\n`, `Rusia\u00a0`, `Rusia  `, `Rusia`, `Rúsia`, `Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia–Ucrania`, `Rusia—Ucrania`, `Rusia‐Ucrania`, `Rusia‑Ucrania`, `Rusia‒Ucrania`, `Rusia―Ucrania`, `Rusia−Ucrania`, `Rusia -Ucrania`, `Rusia- Ucrania`, `Rusia-Ucrania`, `Rusia -Ucrania`, `Rusia - Ucrania`, `Rusia`, `RUSIA`, `Rusia`, `Rusia`, `Rusia`, etc. la salida es estable; capitalización/acentos/puntuación no se reescriben.

- [x] **T-033 — Excluir canónicos no observados**
  - **RF:** RF-06
  - **Hecho cuando:** claves canónicas de `aliases` no incluidas en `tags`, alias no observados y claves canónicas sin match no aparecen salvo que la etiqueta haya sido observada en `tags`; una coincidencia en `title`/`subtitle` para tag conocido cuenta solo si la etiqueta ya está en salida; una etiqueta válida en `tags` sin match aparece con ceros.

- [x] **T-034 — Confirmar salida exclusivamente por observación en `tags`**
  - **RF:** RF-03, RF-06
  - **Hecho cuando:** test verifica que `title`/`subtitle` no crean etiquetas; que una forma canónica o alias conocida en `title`/`subtitle` cuenta aunque la noticia no tenga `tags`, aunque no incorpore por sí sola una nueva etiqueta; que la salida se construye desde `tags`.

- [x] **T-035 — Contar `title` por etiqueta y campo**
  - **RF:** RF-07
  - **Hecho cuando:** múltiples apariciones en un `title`, en varios `title`, repeticiones con variantes, canónica + aliases, puntuación, acentos, capitalización, espacios, guiones, Unicode whitespace, `Rusia`, `RUSIA`, `Rúsia`, `Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia–Ucrania`, `Rusia—Ucrania`, `Rusia‐Ucrania`, `Rusia‑Ucrania`, `Rusia‒Ucrania`, `Rusia―Ucrania`, `Rusia−Ucrania`, `Rusia -Ucrania`, `Rusia- Ucrania`, `Rusia-Ucrania`, `Rusia -Ucrania`, `Rusia - Ucrania`, `Rusia -`, `Rusia-`, `Rusia`, `Rusia`, etc. se suman; `title=n`; no solo una por noticia.

- [x] **T-036 — Contar `subtitle` por etiqueta y campo**
  - **RF:** RF-07
  - **Hecho cuando:** múltiples apariciones en un `subtitle`, en varios `subtitle`, repeticiones con variantes, canónica + aliases, puntuación, acentos, capitalización, espacios, guiones, Unicode whitespace, `Rusia`, `RUSIA`, `Rúsia`, `Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia–Ucrania`, `Rusia—Ucrania`, `Rusia‐Ucrania`, `Rusia‑Ucrania`, `Rusia‒Ucrania`, `Rusia―Ucrania`, `Rusia−Ucrania`, `Rusia -Ucrania`, `Rusia- Ucrania`, `Rusia-Ucrania`, `Rusia -Ucrania`, `Rusia - Ucrania`, `Rusia -`, `Rusia-`, `Rusia`, `Rusia`, etc. se suman; `subtitle=n`; no se deduplican entre noticias.

- [x] **T-037 — Contar `title` y `subtitle` separados**
  - **RF:** RF-07
  - **Hecho cuando:** misma forma en `title` y `subtitle`, en misma noticia y en noticias distintas, suma en ambos campos; `title`,`subtitle`,`title+subtitle`,`body+subtitle`,`title+body`,`title+subtitle+body` se evalúan según campos; `total=title+subtitle`; no se deduplica entre `title` y `subtitle`; `body` no añade; `tags` no añade.

- [x] **T-038 — Contar matching disjuntos, solapes y canonicos**
  - **RF:** RF-07
  - **Hecho cuando:** tests verifican `IA IA`, `IA IA IA`, `Rusia Rusia`, `Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia-Ucrania`, `Rusia–Ucrania`, `Rusia—Ucrania`, `Rusia‐Ucrania`, `Rusia‑Ucrania`, `Rusia‒Ucrania`, `Rusia―Ucrania`, `Rusia−Ucrania`, `IA.IA`, `IA,IA`, `IA;IA`, `IA:IA`, `IA?IA`, `IA!IA`, `IA-IA`, `IA–IA`, `IA—IA`, `IA_Ucrania`, `IA2`, `IAé`, `IAñ`, `IAñ`, `Rusia-`, `Rusia -`, `Rusia - `, `Rusia -Ucrania`, `Rusia- Ucrania`, `Rusia-Ucrania`, `Rusia -Ucrania`, `Rusia - Ucrania`, `Rusia`, `Rusia`, etc.; una misma región no se cuenta extra por varias formas de la misma canónica; `Rusia` puede contar en `Rusia -`, `Rusia -Ucrania`, `Rusia- Ucrania`, `Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia–Ucrania`, `Rusia—Ucrania`, `Rusia‐Ucrania`, `Rusia‑Ucrania`, `Rusia‒Ucrania`, `Rusia―Ucrania`, `Rusia−Ucrania` como palabra completa; otras canónicas distintas pueden contar el mismo fragmento.

- [x] **T-039 — Cubrir `Rusia -`**
  - **RF:** RF-07
  - **Hecho cuando:** test específico verifica que `Rusia` cuenta dentro de `Rusia -`, porque es palabra completa + puntuación; test específico verifica que `Rusia -` no equivale por sí solo a `Rusia`; `Rusia - `, `Rusia - `, `Rusia -Ucrania`, `Rusia- Ucrania`, `Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia-Ucrania`, `Rusia–`, `Rusia—`, `Rusia‐`, `Rusia‑`, `Rusia‒`, `Rusia―`, `Rusia−`, `Rusia-`, `Rusia-`, `Rusia -`, `Rusia - `, etc. no se confunden con `Rusia-Ucrania` si no hay matching form completa.

- [x] **T-040 — Procesar ausencia y vacío sin perder conteos**
  - **RF:** RF-02, RF-03, RF-06, RF-07
  - **Hecho cuando:** `title`,`subtitle` ausente/nulo/no textual/vacío no bloquean; `tags` ausente/nulo/no lista no bloquean; `tags` `[]` no impide que `title`,`subtitle` cuenten tags conocidos; `title`,`subtitle` vacíos no impiden tags incluidos con ceros; `tags` inválidos dentro de lista no impiden otras entradas; `body` con todas las coincidencias no influye.

- [x] **T-041 — Ordenar resultados deterministamente**
  - **RF:** RF-08, RF-09, RF-10, RF-12
  - **Hecho cuando:** dictionary ordena `total` descendente + `casefold()` nombre canónico ascendente; `tags_to_review` ordena `normalized_tag`; empates `total`, nombre `Rusia`, `RUSIA`, `Rusia `, `Rusia-`, `Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia–Ucrania`, `Rusia—Ucrania`, `Estados Unidos`, `Estados  Unidos`, `Estados-Unidos`, `Inteligencia artificial`, `Inteligencia  artificial`, `Inteligencia\nartificial`, `Unión Europea`, `Union Europea`, `Europa`, `España`, `Espana`, `Niño`, `Nino`, `Rusia`, `Rúsia`, etc. siguen regla; no hay orden aleatorio.

---

## 6. Salidas

- [x] **T-042 — Exportar dictionary JSON**
  - **RF:** RF-08, RF-12
  - **Hecho cuando:** JSON UTF-8 `ensure_ascii=false`, `indent`, claves canónica verbatim; valores `title`,`subtitle`,`total`; `total=title+subtitle`; incluidos ceros; observados; sin tags inventados; sin `body`; orden de T-041; sin marcas temporales; español `á é í ó ú ñ ü`, acentos, siglas, nombres propios, comas, comillas, saltos, puntuación, `\n`, `\r`, `\r\n`, `\t`, `\u0000`, `\u2028`, `\u2029`, `\ufeff`, `Estados Unidos`, `Unión Europea`, `Guerra Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia-Ucrania`, `Rusia`, `RUSIA`, `Rúsia`, `Inteligencia artificial`, `IA`, `EE. UU.`, `España`, `Niño`, `Pingüino`, `Canción`, `ñ`, `ü`; JSON válido.

- [x] **T-043 — Exportar dictionary CSV**
  - **RF:** RF-09, RF-12
  - **Hecho cuando:** CSV UTF-8 con BOM; cabecera exacta `tag,title,subtitle,total`; mismas filas/orden que JSON; `tag`,`title`,`subtitle`,`total`; comas, comillas, saltos `\n`, `\r`, `\r\n`, `\t`, `;`, `:`, `|`, `=`, `+`, `-`, `@`, `\u0000`, `\u2028`, `\u2029`, `\ufeff`, español `á é í ó ú ñ ü`, acentos, `ñ`, `ü`, puntuación, `EE. UU.`, `Guerra Rusia-Ucrania`, `Unión Europea`, `Rusia - Ucrania`, `Rusia-Ucrania`, `Rusia`, `RUSIA`, `Rúsia`, `Estados Unidos`, `Inteligencia artificial`, `IA`, `España`, `Niño`, `Pingüino`, `Canción`, `ñ`, `ü`, `"`, `'`, `(`, `)`, `[`, `]`, `{`, `}` se escapan; salida vacía incluye cabecera.

- [x] **T-044 — Exportar informe `unreviewed`**
  - **RF:** RF-10, RF-12
  - **Hecho cuando:** CSV UTF-8 con BOM; cabecera `observed_tag,normalized_tag,status`; una fila por `normalized_tag` no cubierto; `status=unreviewed`; `observed_tag` primera forma limpia; `normalized_tag` clave técnica; no `title()`; no inventa alias/fusión; orden; salida vacía con cabecera; si todo está cubierto o no hay tags, no hay filas; no se usan `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash`, extras; `scraped_at` solo decide noticias incluidas y no aparece en la salida.

- [x] **T-045 — Crear resultado vacío completo**
  - **RF:** RF-01, RF-06, RF-08, RF-09, RF-10, RF-12
  - **Hecho cuando:** lista raíz `[]`, ninguna noticia dentro de las últimas 24 horas, o noticias incluidas sin tags, genera JSON `{}`, CSV dictionary con cabecera sin filas, review con cabecera sin filas; resultado válido vacío sustituye outputs anteriores tras ejecución correcta; no se conserva output antiguo.

- [x] **T-046 — Publicar las tres salidas de forma atómica**
  - **RF:** RF-11, RF-12
  - **Hecho cuando:** las tres salidas se escriben completas solo tras descarga, validación `aliases`, validación source, procesamiento correcto y serialización; no se crea directorio si la ejecución falla salvo que no sea output; no hay outputs parciales; no se mezcla versión nueva/antigua; outputs previos permanecen intactos ante error; no se borra; no se sobrescribe si entrada/config no validada; no se publica éxito.

- [x] **T-047 — Preservar resultados ante todo error bloqueante**
  - **RF:** RF-01, RF-02, RF-05, RF-11
  - **Hecho cuando:** tests con outputs previos verifican preservación ante error remoto, timeout, HTTP, JSON inválido, root no lista, noticia no objeto, `aliases` ausente/ilegible/no válido, alias conflictivo, clave canónica conflictiva, error de procesamiento, error de serialización y error al escribir cualquiera de las salidas; outputs no creados si no existían; outputs previos no modificados; no outputs parciales.

- [x] **T-048 — Probar escenario de fallo de escritura multi-salida**
  - **RF:** RF-11
  - **Hecho cuando:** inyectando fallo en la escritura/publicación de `tag_dictionary.json`, `tag_dictionary.csv`, `tags_to_review.csv`, serialización, `fsync`, rename o restauración, el test verifica no salidas parciales, no conjunto mezclado, outputs anteriores preservados, no éxito; si rollback no puede garantizarse, la tarea no se marca completada.

- [x] **T-049 — Probar errores claros en español**
  - **RF:** RF-01, RF-02, RF-05, RF-11, RF-12
  - **Hecho cuando:** mensajes/logs públicos son español; incluyen problema, contexto, entrada/clave/fichero/campo/índice relevante; conflictos alias identifican alias/forma + claves canónicas; no se ocultan errores; no se capturan errores genéricos sin contexto; no se abortan por `tags`,`title`,`subtitle`,`body`,`newspaper`,`author`,`url`,`image`,`date`,`hash`, extras permisivos; `scraped_at` inválido excluye por ventana sin error.

---

## 7. CLI, integración y documentación

- [x] **T-050 — Integrar CLI completa**
  - **RF:** RF-01, RF-02, RF-03, RF-04, RF-05, RF-06, RF-07, RF-08, RF-09, RF-10, RF-11, RF-12
  - **Hecho cuando:** `python -m news_tags` ejecuta descarga→validación→aliases→normalización→catálogo→conteo→salidas; `config/aliases.json` se carga relativo al proyecto; `data/` se crea si no existe en ejecución válida; outputs se reemplazan solo tras éxito; CLI devuelve código no cero + error español en error; no imprime resultados dispersos; no hay interfaz web/dashboard; no hay código fuera de esta spec.

- [x] **T-051 — E2E local representativo sin red**
  - **RF:** RF-01, RF-02, RF-03, RF-04, RF-05, RF-06, RF-07, RF-08, RF-09, RF-10, RF-11, RF-12
  - **Hecho cuando:** fixture local con noticias reales-like + aliases se procesa sin red; se producen `tag_dictionary.json`, `tag_dictionary.csv`, `tags_to_review.csv`; `total=title+subtitle`; `total` orden; outputs `title`,`subtitle`,`subtitle`,`total`,`body`,`newspaper`,`author`,`url`,`image`,`date`,`hash`,`scraped_at` tratados correctamente; `Rusia`, `Rusia-`, `Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia–Ucrania`, `Rusia—Ucrania`, `Rusia‐Ucrania`, `Rusia‑Ucrania`, `Rusia‒Ucrania`, `Rusia―Ucrania`, `Rusia−Ucrania`, `Rusia -Ucrania`, `Rusia- Ucrania`, `Rusia-Ucrania`, `Rusia -Ucrania`, `Rusia - Ucrania`, `Guerra Rusia-Ucrania`, `Guerra Rusia - Ucrania`, `Estados Unidos`, `EEUU`, `EE. UU.`, `EE. UU`, `USA`, `U.S.A.`, `Inteligencia artificial`, `IA`, `AI`, `Artificial Intelligence`, `Europa`, `Unión Europea`, `Rusia`, `Ucrania`, `IA`, `familia`, `IA_`, `_IA`, `IA2`, `2IA`, `IAé`, `IAñ`, `ñ`, `n`, `España`, `Espana`, `Niño`, `Nino`, `Canción`, `Cancion`, `Pingüino`, `Pinguino`, `ñ`, `ü`, `á`, `a`, `é`, `e`, `í`, `i`, `ó`, `o`, `ú`, `u`, `Ü`, `U`, `Ñ`, `N`, etc. verificados; segunda ejecución no acumula; ejecución fallida no pisa outputs.

- [x] **T-052 — Documentar uso, aliases, errores y salidas**
  - **RF:** RF-01, RF-02, RF-03, RF-04, RF-05, RF-06, RF-07, RF-08, RF-09, RF-10, RF-11, RF-12
  - **Hecho cuando:** README explica instalar, configurar `aliases`, expresar `{}`, formato canónico→lista, incluir canónica, no aliases automáticos, conflictos, normalización, `ñ`, acentos, guiones, espacios, límites, `title`,`subtitle`, exclusión `body`, salidas, columnas, orden, UTF-8/BOM, `unreviewed`, errores bloqueantes vs permisivos, no overwriting, repetibilidad, ejecución local, tests sin red; documentación en español; no se documenta aquí stack extra ni funcionalidad no solicitada.

- [x] **T-053 — Revisar persistencia y esquemas protegidos**
  - **RF:** RF-11, RF-12
  - **Hecho cuando:** `data/` outputs generados son artefactos regenerables; no se modifican datos fuente, `aliases`, AGENTS, constitución, schemas existentes ni outputs no relacionados; no se introduce migración; no se añade caché/histórico; no se cambia nombre público ni contrato incompatible; `git diff --check` pasa.

- [x] **T-054 — Ejecutar batería completa sin red**
  - **RF:** RF-01, RF-02, RF-03, RF-04, RF-05, RF-06, RF-07, RF-08, RF-09, RF-10, RF-11, RF-12
  - **Hecho cuando:** todos los tests pasan; tests unitarios/integración/E2E usan fixtures locales; no hay tests online obligatorios; no hay API keys; no se añaden dependencias; `python -m news_tags` verificado con fixture; outputs reales verificados; no queda `[NECESITA ACLARACIÓN]` dentro del alcance confirmado; informe final lista archivos, tests ejecutados, resultado real y limitaciones.

---

## Trazabilidad RF

- **RF-01:** T-001, T-003, T-025, T-026, T-027, T-040, T-045, T-050, T-051, T-054
- **RF-02:** T-003, T-005, T-027, T-028, T-029, T-040, T-049, T-050, T-051, T-054
- **RF-03:** T-003, T-005, T-026, T-030, T-034, T-040, T-050, T-051, T-054
- **RF-04:** T-006, T-007, T-008, T-009, T-010, T-011, T-012, T-013, T-014, T-019, T-023, T-029, T-031, T-032, T-040, T-050, T-051, T-054
- **RF-05:** T-002, T-004, T-015, T-016, T-017, T-018, T-019, T-020, T-021, T-022, T-023, T-024, T-049, T-050, T-051, T-052, T-054
- **RF-06:** T-005, T-010, T-011, T-023, T-031, T-032, T-033, T-034, T-040, T-045, T-050, T-051, T-054
- **RF-07:** T-003, T-004, T-008, T-009, T-012, T-013, T-014, T-019, T-035, T-036, T-037, T-038, T-039, T-040, T-041, T-050, T-051, T-054
- **RF-08:** T-005, T-041, T-042, T-045, T-046, T-050, T-051, T-054
- **RF-09:** T-005, T-041, T-043, T-045, T-046, T-050, T-051, T-054
- **RF-10:** T-005, T-010, T-011, T-032, T-041, T-044, T-045, T-046, T-049, T-050, T-051, T-052, T-054
- **RF-11:** T-015, T-017, T-018, T-020, T-021, T-022, T-027, T-028, T-029, T-046, T-047, T-048, T-049, T-053, T-050, T-051, T-054
- **RF-12:** T-001, T-011, T-023, T-024, T-026, T-030, T-041, T-042, T-043, T-044, T-045, T-046, T-047, T-049, T-050, T-051, T-053, T-054
