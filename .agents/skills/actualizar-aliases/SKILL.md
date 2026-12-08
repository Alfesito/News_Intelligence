---
name: actualizar-aliases
description: Analiza data/tags_to_review.csv y actualiza config/aliases.json con equivalencias semánticas explícitas, seguras, validadas y sin conflictos. Usar cuando se pida revisar tags `unreviewed`, ampliar aliases, reducir revisión manual o actualizar canónicos desde el informe de tags.
---

# Actualizar aliases de tags

## Objetivo

Transformar tags `unreviewed` de `data/tags_to_review.csv` en añadidos prudentes a `config/aliases.json`, preservando todo lo existente y reduciendo revisiones futuras sin inventar equivalencias.

Trabajar en español. No modificar código, esquemas, outputs, AGENTS, constitución ni datos fuente salvo que se pida expresamente. No hacer commit ni push sin autorización.

## Entradas

- `data/tags_to_review.csv`, columnas `observed_tag`, `normalized_tag`, `status`.
- `config/aliases.json`, objeto `clave canónica -> lista de aliases`.
- `docs/constitution.md`, `AGENTS.md` y `specs/001-tags-dic/spec.md`, si existen.

Solo considerar filas `status=unreviewed`. No leer `body`, `newspaper`, `author`, `url`, `image`, `date`, `hash`, `scraped_at`, `title`, `subtitle`, `tags`, ni otros campos. No inventar aliases usando noticias externas.

## Conservar

- Todas las claves canónicas y aliases existentes.
- Verbatim las claves canónicas existentes; no renombrar ni reescribir salvo petición explícita.
- Orden y formato UTF-8 si es posible.
- `{}` válido.
- No borrar `unreviewed`, no generar outputs manualmente y no añadir dependencias.

## Analizar candidatos

1. Limpiar solo espacios de `observed_tag`; usar `normalized_tag` como pista, no como sustituto.
2. Descartar ruido: newsletters, `Breaking News`, `actualidad`, `Opinión`, `Branded Content`, tags puramente técnicos, categorías sin equivalencia, nombres propios duplicados o tags no verificables.
3. No necesitan alias las variantes técnicas idénticas: capitalización, acentos cubiertos, espacios repetidos, guiones equivalentes, `Rusia`/`RUSIA`, `Guerra Rusia-Ucrania`/`Guerra Rusia - Ucrania`, etc.
4. Buscar primero si la clave técnica ya está cubierta por una clave canónica o alias. Si está cubierta, no añadir.
5. Para un tag válido no cubierto, preferir:
   - añadir alias a un canónico **inequívocamente igual**;
   - si no existe, crear canónico con `[]`;
   - dejar sin cambios si no hay evidencia suficiente.
6. Nunca fusionar por relación temática ni similitud. Ejemplos obligatorios: `Europa` no es `Unión Europea`; `Rusia` no es `Guerra Rusia-Ucrania`; `Gobierno`, `El Gobierno`, `Gobierno de España`, `Presidencia del Gobierno`, `Gobierno vasco`, `Gobierno de Aragón`, `Gobierno de coalición`, `Conflicto...`, `Guerra...` no son alias indiscriminados.
7. No mezclar homónimos, personas distintas, partidos distintos, instituciones distintas, `Catalunya`, `Cataluña`, `FC Barcelona`, `Barcelona`, `Real Madrid`, `Rusia`, `Guerra Rusia-Ucrania`, `Conflicto Rusia-Ucrania`, etc. salvo equivalencia inequívoca.
8. Si un nombre es ambiguo, conserva caso, `ñ`, `ü`, acentos, puntuación y nombres propios; no aplicar `title()`.
9. Marcar internamente como `[NECESITA ACLARACIÓN]` los casos dudosos en el informe; no introducirlos en `aliases`.
10. No aplicar `aliases` automáticos propuestos por esta skill ni por `tags_to_review`.

## Alias aceptados

Aceptar alias solo con evidencia inequívoca:

- variantes de `Estados Unidos`: `EEUU`, `EE. UU.`, `EE. UU`, `EE UU`, `USA`, `U.S.A.`, `U.S.A`, `U.S.A.`, `U.S. A.`, `U.S. A`, `ee-uu`, `United States`, `United States of America`, `Estados Unidos (EEUU)`, `Estados Unidos de América`;
- `Partido Popular`: `PP`, `P.P.`, `Partido Popular (PP)`, `PP - Partido Popular`, `Partido Popular - PP`, `PP-Partido Popular`, `Partido Popular-PP`, `PP (Partido Popular)`, `PP Andalucía` **no** (territorial, no alias inequívoca);
- `PSOE`: `Partido Socialista Obrero Español`, `Partido Socialista Obrero Español (PSOE)`, `PSOE - Partido Socialista Obrero Español`, `Partido Socialista`, `Socialista`; no mezclar `PSC`, `Podemos`, `Sumar`, `Izquierda Unida`, `Frente Amplio`, `Más Madrid`, `EH Bildu`, `Bildu`;
- `Gobierno`: `El Gobierno`, `Gobierno de España`, `Gobierno español`, `Ejecutivo`, `Presidencia Gobierno`, `Presidencia del Gobierno`, `Presidente del Gobierno`, `El Gobierno de Pedro Sánchez`, `Gobierno de Pedro Sánchez`, `Ejecutivo Pedro Sánchez`, `Gobierno actual`; no mezclar `Gobierno vasco`, `Gobierno de Aragón`, `Gobierno de coalición`, `Presidencia Gobierno` si canónico separado, etc.;
- `Elecciones Generales`: `Elecciones`, **no**, `Elecciones Generales 29N`, `Elecciones Generales 29-N`, `Elecciones Generales 29N 2026`, `Elecciones Generales 29-N 2026`, `Elecciones Generales 2026`, `Elecciones Generales 2026 29N`, `Elecciones 29N`, `Elecciones 29-N`, `Elecciones Generales 29N 2026`, `Elecciones Generales 29-N 2026` si literal; no mezclar `Elecciones municipales`, `Elecciones autonómicas`, `Elecciones en Francia`, `Elecciones`, `Campaña electoral`, `Pactos electorales`, `Resultados electorales`;
- `Congreso de los Diputados`: `Congreso`, `Cámara Baja`, `Congreso de los Diputados`; no mezclar `Senado`, `Cortes Generales`, `Parlamento Europeo`, `Congreso Federal PSOE`, `Congreso Federal PSOE`, `Senado`, `Cámara Alta`;
- `Unión Europea`: `UE`, `U.E.`, `UE - Unión Europea`, `Unión Europea (UE)`, `Union Europea`, `European Union`; no mezclar `Europa`, `Comisión Europea`, `Parlamento Europeo`, `Banco Central Europeo`, `Frente Amplio`, `Europa`;
- `Guerra Rusia-Ucrania`: `Guerra Rusia - Ucrania`, `Guerra Rusia Ucrania`, `Guerra Ucrania - Rusia`, `Guerra Ucrania-Rusia`, `Guerra Ucrania - Rusia`, `Guerra de Ucrania`, `Guerra en Ucrania`, `Guerra de Rusia y Ucrania`, `Guerra ruso-ucraniana`, `Conflicto Rusia-Ucrania`, `Guerra Rusia-Ucrania`, `Rusia-Ucrania` **no**, `Rusia` **no**, `Ucrania` **no**, `Conflicto Palestina-Israel` **no**;
- `Inteligencia artificial`: `IA`, `AI`, `Artificial Intelligence`, `Inteligencia Artificial`; no mezclar `Ciencia`, `Tecnología`, `Machine Learning`, `NLP`, `Robots`, `Chips`, `NVIDIA`, `Tesla`, `Automatización`, `Datos`;
- `Cambio climático`: `Calentamiento global`, `Cambio climático`, `Clima`, `Medio Ambiente` **no**, `Ecologismo` **no**, `Incendios` **no**, `DANA` **no**;
- `Vivienda`: `Vivienda`, `Alquiler`, `Alquiler de viviendas`, `Precio de la vivienda`, `Precio del alquiler`, `Pisos`, `Pisos turísticos`, `Inmobiliarias`, `Mercado inmobiliario`, `Sector inmobiliario` **no**, `Sector inmobiliario` solo alias si inequívoco; no mezclar `Consumo`, `Turismo`, `Viajes`.

No aceptar alias marcados `**no**` en esta lista si no hay confirmación inequívoca. La lista limita ejemplos, no autoriza inventar.

## Evitar conflictos

Construir `por_forma`, mapa de forma técnica normalizada -> canónico, incluyendo clave canónica + aliases + implicit key.

Usar exactamente la normalización del proyecto si está disponible: `normalizar_clave`. Incluye NFKC, `casefold`, recorte/colapso de Unicode whitespace, marcas diacríticas preservando `ñ`, guiones Unicode, espacios alrededor de guiones, `Rusia-Ucrania` = `Rusia - Ucrania`, `Rusia-Ucrania` = `Rusia- Ucrania`, `Rusia-Ucrania` = `Rusia -Ucrania`, etc. No inventar normalización divergente.

Antes de guardar, rechazar sin `last-wins`:

1. clave JSON repetida exacta o tras normalización;
2. alias normalizado apuntando a `C1` y `C2`;
3. clave canónica normalizada colisionando con otra clave canónica;
4. clave canónica colisionando con alias de otra canónica;
5. alias duplicado dentro de la misma canónica, tras normalización; deduplicarlo, no contarlo doble;
6. clave canónica vacía; valor no lista; alias no textual; alias vacío; alias solo espacios; JSON inválido; alias conflictivo;
7. clave canónica `C` + alias `C` dentro de la misma equivalencia no es conflicto; es redundante;
8. alias `A` ya perteneciente a `C1`, nuevo `C2`, es conflicto;
9. clave canónica `C2`, alias `A` en `C1`, `A==C2`, es conflicto;
10. clave canónica `C2`, clave canónica `C1`, `C1==C2`, es conflicto.

En conflicto, abortar con error claro en español identificando forma normalizada/alias + claves canónicas. No resolver borrando aliases existentes, renombrando canónicos, `title()`, rebajar validación, `git checkout`, `git restore`, `git reset`, ni `[NECESITA ACLARACIÓN]` silenciado.

## Procedimiento

1. `git status --short`; no pisar cambios preexistentes. Hacer diff/backup en memoria o temporal seguro.
2. Leer `data/tags_to_review.csv` con `csv`, `encoding="utf-8-sig"`. Validar cabecera y filas; `observed_tag`, `normalized_tag`, `status`. No inventar datos.
3. Leer `config/aliases.json`, rechazando claves JSON duplicadas, `null`, no objeto, valores no lista, aliases inválidos, `NaN`, `Infinity`, `-Infinity`, UTF-8 inválido.
4. Recomputar candidatos desde `observed_tag`/`normalized_tag`; no copiar outputs antiguos ni acumular duplicados.
5. Proponer lista con `clave canónica`, `alias`, `motivo inequívoco`, `fila origen`, `nivel confianza`, `[NECESITA ACLARACIÓN]` si dudoso.
6. Aplicar solo añadidos seguros a `config/aliases.json`; preservar entradas preexistentes. No reemplazar contenido ajeno.
7. Si la validación falla, restaurar solo cambios propios, no contenido preexistente; informar.
8. Validar `cargar_aliases` + `construir_mapa_aliases`. Si no disponible, implementar check temporal externo sin modificar código del repo.
9. Re-escanear `conflicto alias->canónicos`, `canónico->canónico`, `canónico->alias`, `duplicados normalizados`.
10. `pytest -q`.
11. Si se pide regenerar outputs o hay runtime disponible, ejecutar `python -m news_tags`; si no, no inventar resultado.
12. Regenerar `data/tag_dictionary.json`, `data/tag_dictionary.csv`, `data/tags_to_review.csv`; comparar `tags_to_review` antes/después, sin afirmar reducción no medida.
13. `git diff --check`; revisar `git diff -- config/aliases.json data/tag_dictionary.json data/tag_dictionary.csv data/tags_to_review.csv`.
14. Salida final en español: archivos creados/modificados, canónicos + aliases añadidos, tags reasignados, tags no cubiertos, dudosos `[NECESITA ACLARACIÓN]`, conflictos evitados, tests `pytest -q`, resultado real, reducción medida `tags_to_review`, limitaciones. No afirmar “todo incorporado” sin verificación.

## Pruebas obligatorias sin red

Probar `{}`; alias vacío; valor no lista; alias no textual; alias vacío; clave canónica vacía; raw duplicate; conflicto alias->canónicos; canónico->canónico; canónico->alias; duplicado técnico; variantes `Rusia`, `RUSIA`, `Rúsia`, `Rusia -`, `Rusia-`, `Rusia -Ucrania`, `Rusia- Ucrania`, `Rusia-Ucrania`, `Rusia - Ucrania`, `Rusia–Ucrania`, `Rusia—Ucrania`, `Guerra Rusia-Ucrania`, `Guerra Rusia - Ucrania`, `España`, `Espana`, `Niño`, `Nino`, `ñ`, `n`, `á`, `a`, `é`, `e`, `í`, `i`, `ó`, `o`, `ú`, `u`, `ü`, `u`; no fusionar `Europa`, `Unión Europea`, `Rusia`, `Guerra Rusia-Ucrania`, `Gobierno`, `El Gobierno`, `Gobierno vasco`, `FC Barcelona`, `Barcelona`, `Catalunya`, `Cataluña`.

## Fuera de alcance

No NER, Entity Linking, Wikidata, LLM, IA, embeddings, clustering, relaciones automáticas, sugerencias automáticas de alias, scraping, BD, caché, output remoto, migración, stack, arquitectura, canonicalización automática de `tags_to_review`, ni fusionar `Rusia`, `Guerra Rusia-Ucrania`, `Europa`, `Unión Europea`, `Gobierno`, `El Gobierno`, `Conflicto...`, `Guerra...`, `Partido...`, etc. Si no hay evidencia, `[NECESITA ACLARACIÓN]`.
