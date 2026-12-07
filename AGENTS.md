# AGENTS.md — News Intelligence

## 1. Propósito del proyecto

**News Intelligence** es un pipeline Python programado mediante GitHub Actions que transforma noticias públicas y señales complementarias de interés en un ranking de tags y tendencias para España. Reconoce entidades con spaCy y Wikidata, agrupa noticias relacionadas, calcula interés y evolución, y detecta acontecimientos de máxima importancia y posibles breaking news. Publica el resultado en un único contrato JSON, `tag_trends.json`, que consumen un frontend y una aplicación independiente de resumen de noticias. No utiliza bases de datos ni recopila contenido de redes sociales.

## 2. Objetivos funcionales

El producto tiene dos capacidades principales e independientes:

### 2.1. Trending Topics

Identificar y ordenar los temas que concentran mayor relevancia informativa en España durante un periodo configurable.

Para cada tema se debe poder mostrar:

- Nombre normalizado del tema.
- Número de noticias relacionadas.
- Número de medios o fuentes independientes.
- Entidades relacionadas, cuando puedan identificarse con suficiente confianza.
- Primera y última detección.
- Evolución del volumen de noticias.
- Señales externas de interés, cuando estén disponibles.
- Puntuación de relevancia y nivel de confianza.

El ranking debe priorizar la relevancia y la evolución, no solo el número bruto de artículos. Debe distinguir entre un tema amplio y persistente (por ejemplo, inteligencia artificial) y un acontecimiento concreto (por ejemplo, la aprobación de una nueva regulación).

### 2.2. Breaking News

Detectar acontecimientos nuevos o en rápida evolución que estén recibiendo una cobertura informativa inusual.

El detector debe considerar, como mínimo:

- **Novedad:** si el acontecimiento acaba de aparecer o representa un cambio significativo respecto a uno conocido.
- **Velocidad:** aumento de noticias relacionadas dentro de ventanas temporales cortas.
- **Diversidad:** presencia de medios realmente independientes, evitando contar como fuentes distintas artículos sindicados o copias de una misma nota.
- **Recencia:** proximidad entre la publicación y el momento de detección.
- **Impacto potencial:** consecuencias políticas, económicas, sociales, científicas o tecnológicas.
- **Corroboración:** existencia de información coincidente en fuentes fiables o primarias.

Estados conceptuales del acontecimiento:

1. `emerging`: señal inicial o acontecimiento potencial.
2. `developing`: la cobertura está creciendo, pero falta corroboración o contexto.
3. `breaking`: acontecimiento reciente, relevante y con corroboración suficiente.
4. `stable`: el ritmo de nuevas informaciones se ha estabilizado o reducido.

No se debe clasificar un acontecimiento como `breaking` únicamente porque acumule muchas noticias. Un pico de publicaciones puede deberse a una noticia antigua que vuelve a circular, una nota de agencia replicada o una cobertura rutinaria.

## 3. Fuentes de información y límites de alcance

### 3.1. Fuente principal de noticias

La fuente principal es el JSON público de ES-News-Topics:

```text
https://raw.githubusercontent.com/Alfesito/ES-News-Topics/refs/heads/main/news_json/noticias_72h.json
```

Este recurso debe implementarse como el conector principal de noticias. Su contenido se debe descargar, validar y transformar al modelo interno de tags y tendencias.

El repositorio documenta campos de noticia como `id`, `newspaper`, `date`, `tags`, `title`, `subtitle`, `url`, `author`, `image`, `body`, `scraped_at` y `hash`. El conector debe comprobar el contenido real recibido y tolerar campos opcionales, ausentes o nulos. No debe fallar todo el proceso por una noticia mal formada.

La aplicación debe conservar, cuando sea posible, la referencia a la noticia original y su URL. No debe presentar como propios los textos de los medios.

### 3.2. Fuentes complementarias

Se podrán integrar conectores independientes para:

- **Google Trends España:** señal de interés de búsqueda. URL de referencia:
  `https://trends.google.com/trending?geo=ES&hl=es&sort=search-volume&hours={hours}` donde "{hours}" es un entero con las horas.

Las fuentes complementarias deben ser opcionales. La aplicación principal debe seguir funcionando aunque una de ellas no responda, cambie su estructura o no esté disponible.

Google Trends sirve para **señales de interés** e identificar una **breaking news**, no artículos periodísticos ni pruebas suficientes de que un hecho haya ocurrido. Las fuentes institucionales pueden actuar como fuentes primarias para confirmar anuncios o decisiones dentro de su ámbito.

## 4. Principios de arquitectura

1. **Sin base de datos:** no utilizar SQLite, PostgreSQL, Redis, MongoDB ni otra base de datos.
2. **JSON como artefacto principal:** `tag_trends.json` es la salida estructurada y el contrato de integración.
3. **Ejecución programada:** GitHub Actions ejecuta periódicamente el pipeline.
4. **Ejecución local reproducible:** el mismo comando debe poder ejecutarse localmente para desarrollo, pruebas y generación manual.
5. **Sin servidor propio:** no introducir FastAPI, Flask ni servicios de backend para el MVP.
6. **Sin almacenamiento de estado auxiliar:** no depender de bases de datos, ficheros de estado no versionados ni cachés del runner para recordar ejecuciones anteriores.
7. **Histórico mediante Git:** cuando se necesite comparar con la ejecución anterior, leer el `tag_trends.json` versionado existente antes de sobrescribirlo. El historial de versiones del repositorio conserva las publicaciones anteriores.
8. **Conectores desacoplados:** cada fuente debe poder activarse o desactivarse desde configuración.
9. **Tolerancia a fallos:** la indisponibilidad de una fuente complementaria no debe impedir producir el resultado principal.
10. **Trazabilidad:** los tags y acontecimientos deben incluir enlaces, medios, fechas y procedencia.
11. **Configuración externa:** país, idioma, ventanas, pesos, umbrales y frecuencia se definen en configuración o en el workflow, no dispersos por el código.
12. **Sin dependencia obligatoria de LLM:** la ingesta, normalización, resolución de entidades, agrupación y puntuación deben funcionar sin un modelo generativo.
13. **Separación de consumidores:** el pipeline genera datos; el frontend y la aplicación de resumen deciden cómo presentarlos o consumirlos.

## 5. Flujo de procesamiento

```text
ES-News-Topics JSON
Google Trends (opcional)
Wikimedia Pageviews (opcional)
RSS institucional (opcional)
          |
          v
      Collectors
          |
          v
 Validación y normalización
          |
          v
  Deduplicación de noticias
          |
          v
 Extracción de tags y keywords
          |
          v
 NER + Entity Linking con Wikidata
          |
          v
 Normalización y agrupación semántica
          |
          v
 Cálculo de interés y evolución
          |
          +--------------------------+
          |                          |
          v                          v
 Ranking de tags             Detección de eventos
          |                          |
          +-------------+------------+
                        |
                        v
           Construcción de tag_trends.json
                        |
                        v
             GitHub Actions publica
                        |
             +----------+-----------+
             |                      |
             v                      v
          Frontend          Aplicación de resúmenes
```

El ranking de tags y la detección de acontecimientos comparten las noticias y las entidades, pero son cálculos distintos. No se debe asumir que el tag con mayor frecuencia representa automáticamente el acontecimiento más importante.

## 6. Reconocimiento y resolución de entidades

Separar dos tareas:

- **NER:** detectar menciones de personas, organizaciones, lugares y otras entidades.
- **Entity Linking:** decidir a qué entidad real corresponde cada mención.

Tecnologías iniciales:

- spaCy para NER en español y, cuando sea necesario, inglés.
- Wikidata para identificadores QID, etiquetas, descripciones y alias.
- Un diccionario en memoria construido durante la ejecución para reutilizar las resoluciones y alias ya consultados.
- Sentence Transformers o técnicas de similitud para ayudar en la desambiguación contextual, como opción configurable.

Proceso:

1. Detectar la mención y conservar su texto original.
2. Normalizar diferencias ortográficas irrelevantes sin destruir el texto original.
3. Buscar primero en el diccionario de alias construido durante la ejecución.
4. Si no existe coincidencia, consultar `wbsearchentities` de Wikidata.
5. Recuperar etiquetas, descripciones, alias y propiedades útiles de los candidatos.
6. Desambiguar mediante idioma, tipo de entidad, contexto y otras entidades presentes en el texto.
7. Asignar QID solo cuando la confianza sea suficiente.
8. Si existe ambigüedad, conservar la mención sin resolver; no asignar automáticamente el primer resultado.

No utilizar coincidencias textuales aisladas como prueba de identidad. Por ejemplo, `Apple` puede referirse a una empresa o a una fruta.

Utilizar la API de búsqueda de Wikidata para consultas textuales y reservar SPARQL para consultas estructuradas sobre entidades ya identificadas. Implementar pausas, timeout, un `User-Agent` identificable y tratamiento de errores. No es necesario mantener una caché persistente entre ejecuciones para el MVP.

## 7. Normalización de tags y keywords

El ranking debe combinar:

1. Tags originales proporcionados por las noticias.
2. Entidades reconocidas en titulares, subtítulos y texto disponible.
3. Keywords o expresiones relevantes extraídas de titulares y contenido permitido.
4. Señales de búsqueda de Google Trends, cuando estén disponibles.
5. Entidades o páginas con aumentos de visitas en Wikimedia, cuando estén disponibles.

La normalización debe:

- Unificar mayúsculas/minúsculas, espacios, signos y variantes Unicode.
- Resolver acentos y variantes ortográficas solo en campos auxiliares; conservar el texto original.
- Unificar sinónimos y traducciones cuando representen el mismo concepto.
- Mantener un nombre canónico legible para mostrar en el frontend.
- Distinguir entidades, tags temáticos y keywords.
- Reducir stopwords, nombres demasiado genéricos y términos sin valor informativo.
- Evitar fusionar homónimos con significados diferentes.

Mantener el diccionario de equivalencias y reglas de normalización en ficheros versionados del repositorio, por ejemplo `config/tag_aliases.yaml`. No se necesita una base de datos para ello.

## 8. Agrupación de temas y acontecimientos

Distinguir:

- **Tag/keyword:** palabra o expresión que describe el contenido.
- **Topic:** tema amplio que puede persistir en el tiempo.
- **Event:** acontecimiento concreto, delimitado por contexto y tiempo.

No agrupar todas las noticias que comparten una entidad. Que varios artículos mencionen al Gobierno, al BCE o a una empresa no significa que hablen del mismo acontecimiento.

Combinar tags normalizados, entidades compartidas, similitud semántica y proximidad temporal. Los umbrales deben ser configurables y validarse con ejemplos reales.

Sentence Transformers puede utilizarse para embeddings multilingües. El modelo, versión y licencia deben documentarse. El sistema básico debe poder ejecutarse con reglas, TF-IDF o similitud léxica si el modelo de embeddings no está instalado.

Los identificadores de eventos deben ser estables entre ejecuciones cuando el acontecimiento sea el mismo. Pueden construirse mediante un hash de una representación canónica de título, entidades principales y fecha aproximada, evitando incluir valores que cambien en cada ejecución.

## 9. Cálculo de interés y ranking

Cada tag recibirá un `interest_score` normalizado entre 0 y 100. El cálculo inicial podrá combinar:

- `article_count`: cantidad de artículos únicos asociados.
- `mention_count`: frecuencia de menciones, con límites para evitar que un artículo largo domine.
- `source_diversity`: número y diversidad de medios independientes.
- `growth`: aceleración o aumento de cobertura frente a ventanas anteriores.
- `recency`: proximidad temporal de las noticias.
- `external_interest`: señales de Google Trends y Wikimedia, si están disponibles.
- `semantic_relevance`: relevancia contextual del tag respecto a las noticias asociadas.

Pesos iniciales orientativos:

```yaml
interest_weights:
  article_count: 0.25
  source_diversity: 0.20
  growth: 0.20
  recency: 0.15
  external_interest: 0.10
  semantic_relevance: 0.10
```

Los pesos deben sumar 1 y vivir en `config/config.yaml`. Deben calibrarse con datos reales. Si una fuente opcional no está disponible, recalcular los pesos sobre los indicadores disponibles o marcar el score como parcial; no tratar datos ausentes como cero.

Controles de calidad:

- Deduplicar artículos antes de contar.
- No contar republicaciones como medios independientes.
- Limitar el peso de tags genéricos.
- No permitir que el volumen bruto sea el único factor.
- Calcular `trend_direction` (`rising`, `stable`, `falling`) a partir de la evolución del interest_score`tag_trends.json` anterior con respecto al nuevo. Para ello se debe descargar en la URL: xxxxxxxx
- Ordenar `tags` siempre por `interest_score` descendente; resolver empates de forma determinista.

Si el histórico de ejecuciones es insuficiente, indicar que la variación no está disponible. No inventar crecimiento.

## 10. Detección de noticias muy importantes y Breaking News

El pipeline agrupará artículos en eventos y calculará al menos dos puntuaciones independientes:

- `importance_score`: consecuencias e impacto potencial.
- `confidence_score`: fiabilidad y corroboración de la evidencia.

Para decidir urgencia, calcular también:

- `growth_score`: aceleración de noticias dentro de ventanas temporales.
- `source_diversity_score`: diversidad de fuentes independientes.

Ventanas configurables iniciales: 15, 60, 360 y 1440 minutos.

Usar una referencia estadística robusta —por ejemplo, mediana y MAD— cuando haya observaciones suficientes. Si no existe histórico, aplicar reglas de arranque y no afirmar que existe una anomalía estadística fiable.

Un evento podrá aparecer en `priority_events` si supera el umbral de importancia configurado. `summary_recommended` solo será `true` si también alcanza el nivel mínimo de confianza y corroboración. Se puede definir una excepción para comunicados de fuentes primarias oficiales cuando el hecho esté dentro de su competencia.

Como valores iniciales orientativos:

```yaml
priority_events:
  min_importance_score: 80
  min_confidence_score: 75
  min_independent_sources: 6
  allow_verified_primary_source_override: true
```

Los valores deben calibrarse con ejemplos históricos. Un evento importante pero poco corroborado puede mostrarse como `developing`, pero no debe recomendarse para un resumen factual definitivo.

## 11. Contrato de salida: `tag_trends.json`

### 11.1. Requisitos generales

- El fichero se llamará exactamente `tag_trends.json`.
- Se ubicará en la raíz del repositorio, salvo que una integración existente exija una ruta pública concreta.
- Será JSON UTF-8 válido.
- Tendrá `schema_version` para gestionar cambios compatibles.
- Incluirá `generated_at` en ISO 8601 UTC.
- Contendrá las fuentes usadas y su estado de ejecución.
- `tags` estará siempre ordenado de mayor a menor `interest_score`.
- `priority_events` contendrá los acontecimientos de mayor importancia y sus referencias a noticias.
- No incluirá artículos completos ni cuerpos enteros de noticias.
- Mantendrá enlaces a las fuentes originales.
- No incluirá secretos, tokens ni credenciales.

### 11.2. Estructura orientativa

Debera ser la minima imprescindible para poder hacer funcionar la logica.

## 12. GitHub Actions y actualización periódica

GitHub Actions será el scheduler y entorno de ejecución del pipeline.

Workflow previsto:

```text
.github/workflows/update-tag-trends.yml
```

Debe:

1. Activarse mediante `schedule` y `workflow_dispatch` para permitir ejecuciones manuales.
2. Ejecutarse en la rama predeterminada.
3. Hacer checkout del repositorio, incluido el `tag_trends.json` de la ejecución anterior.
4. Preparar una versión de Python fijada por configuración del proyecto.
5. Instalar dependencias.
6. Ejecutar el comando de generación.
7. Validar que el JSON nuevo cumple el esquema y los invariantes.
8. No sobrescribir el último JSON válido si falla la descarga de la fuente principal, el resultado está vacío de forma anómala o no supera las validaciones.
9. Publicar el fichero actualizado mediante un commit automatizado en la rama predeterminada, si el contenido ha cambiado.
10. No provocar ejecuciones recursivas: el workflow no debe activarse por el commit que él mismo realiza.

Frecuencia inicial sugerida: cada 1 hora.

## 13. Comparación temporal sin base de datos

No debe introducirse una base de datos para comparar ejecuciones.

Antes de generar el nuevo fichero, el pipeline puede leer el `tag_trends.json` existente en el checkout. Utilizarlo como snapshot anterior para calcular:

- Cambio de puntuación de interés por tag.
- Cambio de posición en el ranking.
- Tags nuevos, desaparecidos o en crecimiento.
- Cambios de estado de acontecimientos.
- Evolución de eventos ya identificados.

El `tag_trends.json` publicado puede contener los campos de comparación de la última ejecución, como `previous_interest_score`, `score_change` y `trend_direction`.

La detección de aceleración dentro de la ventana actual debe calcularse también con las fechas reales de publicación de los artículos. La comparación con el JSON anterior es una señal adicional, no un sustituto de las fechas ni de la corroboración.

No crear ficheros de base de datos, históricos paralelos ni cachés persistentes en el runner. Si en el futuro se necesita un histórico más largo o granular, primero proponer una evolución explícita del contrato JSON; no introducir almacenamiento nuevo unilateralmente.

## 14. Configuración

Los parámetros deben definirse en `config/config.yaml`.

La configuración es una plantilla, no una obligación de activar todas las fuentes. El código debe validar tipos, rangos, pesos y disponibilidad de conectores al arrancar.

Los alias y equivalencias de tags pueden mantenerse en `config/tag_aliases.yaml`, versionado junto al código.

## 16. Dependencias recomendadas

Se definen en el requirements.txt

## 18. Calidad, pruebas y robustez

Todo conector debe:

- Tener timeout de red.
- Manejar errores HTTP, JSON inválido y cambios de esquema.
- Aplicar reintentos limitados con backoff para fallos transitorios.
- Respetar límites de frecuencia.
- Registrar estado, duración y número de registros obtenidos.
- Devolver resultados parciales o un error controlado sin detener otros conectores opcionales.

Pruebas mínimas:

- JSON de entrada válido, vacío, incompleto y con registros mal formados.
- Campos opcionales ausentes o nulos.
- Fechas con formatos y zonas horarias diferentes.
- Deduplicación exacta y aproximada.
- Normalización de tags, sinónimos y variantes lingüísticas.
- Resolución y desambiguación de entidades Wikidata.
- Agrupación de noticias de un mismo acontecimiento frente a acontecimientos diferentes.
- Cálculo de ranking y desempates deterministas.
- Recalcular pesos cuando una fuente opcional no está disponible.
- Comparación con el `tag_trends.json` anterior.
- Detección de crecimiento y falsos positivos de Breaking News.
- Validación del esquema y orden descendente de `tags`.
- Comportamiento ante caída o datos obsoletos de la fuente principal.
- Conservación del último JSON válido cuando falle la generación.

Las pruebas unitarias no deben depender de Internet. Utilizar fixtures locales y respuestas simuladas. Reservar las pruebas online para ejecuciones explícitas.

## 19. Reglas de desarrollo para agentes de código

Al trabajar en este repositorio:

1. Leer primero `docs/constitution.md` este `AGENTS.md`, el `README.md`, la configuración y el código existente.
2. Inspeccionar una muestra real del JSON de ES-News-Topics y validar su esquema antes de fijar contratos internos.
3. No introducir SQLite, bases de datos, Redis, almacenamiento externo ni históricos paralelos.
4. Mantener `tag_trends.json` como salida principal y contrato estable para los consumidores.
5. Implementar primero el flujo mínimo con ES-News-Topics, normalización de tags, ranking y validación del JSON.
6. No declarar un evento como `breaking` sin aplicar criterios de novedad, velocidad, diversidad, actualidad y corroboración.
7. Mantener separadas importancia, urgencia y confianza.
8. Conservar enlaces y procedencia para que los consumidores puedan verificar los resultados.
9. Añadir o actualizar pruebas cuando cambie la normalización, el clustering, el scoring, la detección o el esquema JSON.
10. Mantener pesos, umbrales, ventanas, conectores y límites configurables.
11. No generar resúmenes editoriales ni publicar contenido desde este pipeline: debe ofrecer datos estructurados a la aplicación consumidora.
12. Actualizar el README cuando cambien instalación, configuración, comandos, fuentes, esquema o workflow.
13. Al finalizar cada cambio, indicar archivos modificados, decisiones, pruebas ejecutadas y limitaciones conocidas.
