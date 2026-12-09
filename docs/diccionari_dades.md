# Diccionari de dades d'EnerSight (TEA4 · v1.0)

Responsable: Arnau Guerra i González · Grup DataMakers

Data de revisió: 09/12/2026

## 1. Abast i convencions

Aquest document descriu els camps, les unitats, les claus i els valors absents
de les dades d'EnerSight. Parteix del diccionari del paquet
`TEA4_codi_EnerSight.zip`, contrastat amb el codi disponible al repositori i
amb les dues mostres locals de variables. Revisat el 09/12 després de
sincronitzar la branca amb `main`. «v1.0» identifica la versió objectiu
del TEA4; no certifica que aquesta versió ja estigui desplegada.

Les fonts són BDG2 i NASA POWER en mode real. El mode `demo` genera dades
sintètiques amb estructura BDG2. Les rutes es resolen amb les claus de `rutes`
de [config.yaml](../config.yaml); les indicades aquí són les predeterminades.
Les dades de `data/` i els registres de `logs/` no es versionen a Git.

| Concepte | Convenció |
|---|---|
| Tipus | Tipus lògics: text, enter, real, indicador 0/1 i data/hora. El tipus físic de pandas pot variar segons el lector i els valors absents. SQLite té els tipus indicats a l'apartat 4. |
| Energia | kWh per interval horari; no és potència instantània en kW. |
| Valors absents | `NaN`/`NaT` a pandas, nuls a Parquet o SQLite i camps buits a CSV. Un zero és un valor i no equival automàticament a absència. |
| Dates | `timestamp` és una data/hora sense desplaçament UTC explícit en els fluxos revisats. Les dates de CSV s'han de convertir en llegir-les. |
| Referència horària | BDG2 es tracta com a hora local del lloc. La petició NASA usa `time-standard=LST` (hora solar local), que pot diferir de l'hora civil de `timezone`. El codi meteorològic no acredita una conversió entre aquestes referències; cal comprovar-ne l'alineació abans d'unir fonts. |
| Identificadors | Les dades del flux normalitzat utilitzen `building_id` pseudonimitzat (`ED-001`, etc.). `site_id` identifica un lloc compartit per diversos edificis. |
| Integritat | Les claus compostes de Parquet són contractes lògics, no restriccions del format. SQLite aplica les PK, `UNIQUE`, `NOT NULL` i `CHECK` que consten a l'esquema, però no hi declara claus foranes. |

L'[orquestrador actual](../src/enersight/pipeline.py) registra les etapes
`ingesta`, `variables`, `models` i `alertes`; l'etapa de variables rebutja
els ERROR abans de publicar les variables i continuar cap als models.
L'API i la deriva ja estan incorporades al repositori (apartat 6).
Això no certifica una execució de referència ni la disponibilitat de totes
les sortides finals a la VM.

## 2. Fitxers i relacions

| Ruta | Granularitat o clau lògica | Productor / consumidor |
|---|---|---|
| `data/processed/readings.parquet` | Una lectura per (`building_id`, `timestamp`). | Ingesta i neteja / variables. |
| `data/processed/weather_bdg2.parquet` | Meteorologia d'origen per lloc i hora; cal revisar duplicats de la font. | Ingesta / normalització meteorològica. |
| `data/processed/weather.parquet` | Meteorologia normalitzada per (`site_id`, `timestamp`). | Variables / construcció de variables. |
| `data/processed/features.parquet` | Variables per (`building_id`, `timestamp`). | Variables / models. |
| `data/processed/predictions.parquet` | Predicció per (`building_id`, `timestamp`, `model`, `conjunt`). | Models / tauler, alertes i API. |
| `data/processed/sigma.parquet` | Dispersió per (`building_id`, `laborable`), per al model seleccionat. | Alertes / tauler i detecció. |
| `data/enersight.db` | Taules `buildings`, `map_ids` i `alerts`. | Ingesta i alertes / tauler i API. |

La [capa d'emmagatzematge](../src/enersight/comu/emmagatzematge.py) escriu
Parquet si pot importar `pyarrow`; en cas contrari substitueix l'extensió per
`.csv.gz`. El lector tria també segons aquesta disponibilitat: no cerca
automàticament l'altre format. Cal mantenir coherent l'entorn de lectura.

`readings.building_id`, `features.building_id`, `predictions.building_id`,
`sigma.building_id` i `alerts.building_id` es relacionen amb
`buildings.building_id`. `map_ids` conserva la correspondència entre aquest
codi i l'identificador original. Les variables s'uneixen a la meteorologia
per (`site_id`, `timestamp`); diverses lectures d'edificis poden compartir
una mateixa observació meteorològica.

## 3. Taules de gran volum

### 3.1. `readings`

Font: [neteja.py](../src/enersight/ingesta/neteja.py) i
[pipeline.py](../src/enersight/pipeline.py).

| Camp | Tipus / unitat | Significat i absència |
|---|---|---|
| `building_id` | text | Codi pseudonimitzat de l'edifici, requerit. |
| `timestamp` | data/hora | Hora de la lectura; es regularitza la sèrie de cada edifici a freqüència horària. |
| `consum_kwh` | real, kWh | Consum net de l'hora. Els valors descartats i els buits no interpolables queden absents. |
| `qualitat` | text | `ok`, `interpolat` o `descartat`. `ok` significa conservat després de les regles de neteja, no una certificació externa. |

Les regles R1–R5 tracten negatius, zeros sostinguts, pics aïllats, interpolació
de buits curts interiors i conservació dels buits llargs. Els llindars són a
`neteja` de la configuració. Només s'interpola un buit que és curt sencer;
no s'omple parcialment un buit llarg.

### 3.2. `weather_bdg2` i `weather`

`weather_bdg2` conserva les columnes de la font, sense imposar un esquema
tancat en la ingesta. El generador demo inclou `timestamp`, `site_id`,
`airTemperature`, `cloudCoverage`, `dewTemperature`, `precipDepth1HR`,
`precipDepth6HR`, `seaLvlPressure`, `windDirection` i `windSpeed`.
La normalització usa temperatura, punt de rosada, nuvolositat i precipitació
horària, i produeix els set camps següents.

Font: [meteo.py](../src/enersight/variables/meteo.py), `COLUMNES`,
`MAPA_NASA` i `RANGS_FISICS`.

| Camp | Tipus / unitat | Significat i rang operatiu del codi |
|---|---|---|
| `site_id` | text | Lloc meteorològic; requerit per a la unió. |
| `timestamp` | data/hora | Hora de l'observació, amb la limitació de referència horària de l'apartat 1. |
| `temperatura` | real, °C | `T2M` de NASA o `airTemperature` de BDG2; rang admès [−50, 60]. |
| `humitat` | real, % | `RH2M` de NASA o estimació a partir de temperatura i punt de rosada de BDG2; [0, 100]. |
| `radiacio` | real, W/m² | `ALLSKY_SFC_SW_DWN` de NASA; en l'alternativa BDG2 s'estima amb data, latitud i nuvolositat; [0, 1400]. |
| `precipitacio` | real, mm per hora | `PRECTOTCORR` de NASA o `precipDepth1HR` de BDG2; [0, 300]. A BDG2, −1 es tracta com a traça i es transforma en 0. |
| `font` | text | Procedència i supòsits: `nasa_power`, `bdg2`, `bdg2_latitud_estimada` i possible sufix `\|precipitacio_assumida`. Pot quedar absent si no es pot atribuir l'origen. |

Els rangs són llindars operatius del prototip. Els valors no numèrics,
infinits o fora de rang passen a absents. El sentinella NASA −999 també
passa a absent. S'interpolen només buits interiors sencers de fins a sis
hores per defecte. Si falta tota la precipitació d'un lloc, s'assumeix 0 i
es marca `precipitacio_assumida`; això no és una observació de pluja nul·la.
La font pot ser `desconeguda` abans d'afegir aquest sufix.

### 3.3. `features`

Font: [features.py](../src/enersight/variables/features.py) i
[calendari.py](../src/enersight/variables/calendari.py).
Es conserva una fila per lectura, ordenada per edifici i hora. Els camps
de `readings` es conserven si eren presents a l'entrada; `qualitat` no és
una columna exigida pel constructor de variables.

| Camp | Tipus / unitat | Significat i regla |
|---|---|---|
| `building_id` | text | Edifici, clau amb `timestamp`. |
| `timestamp` | data/hora | Hora comuna a consum, meteorologia i calendari. |
| `consum_kwh` | real, kWh | Objectiu del model; pot ser absent si s'ha descartat la lectura. |
| `qualitat` | text, opcional | Marca de neteja, si es rep a les lectures. |
| `site_id` | text | Lloc obtingut de `buildings`; no s'admeten lectures sense lloc. |
| `pais` | text | Codi de país per al calendari de festius; si falta s'aplica el país per defecte (`US`) amb avís. |
| `superficie_m2` | real, m² | Superfície procedent de les metadades; pot ser absent. |
| `us_principal` | text | Ús de l'edifici, per exemple `Education` o `Office`; pot ser absent. |
| `temperatura` | real, °C | Temperatura normalitzada; no s'imputa si falta en la unió. |
| `humitat` | real, % | Humitat normalitzada; pot ser absent. |
| `radiacio` | real, W/m² | Radiació normalitzada; pot ser absent. |
| `precipitacio` | real, mm per hora | Precipitació normalitzada o assumida amb traçabilitat; pot ser absent. |
| `font` | text, opcional | Procedència meteorològica, si es rep en la meteorologia. |
| `hora` | enter, 0–23 | Hora del dia. |
| `dia_setmana` | enter, 0–6 | Dilluns = 0, diumenge = 6. |
| `cap_setmana` | indicador 0/1 | 1 si és dissabte o diumenge. |
| `festiu` | indicador 0/1 | Festiu públic nacional, incloent dies de substitució; no inclou calendaris escolars ni locals de l'edifici. |
| `mes` | enter, 1–12 | Mes de l'any. |
| `dia_any` | enter, 1–365/366 | Dia de l'any; es conserva a la taula però no forma part de `VARIABLES_MODEL`. |
| `laborable` | indicador 0/1 | 1 si és dilluns-divendres i no festiu; no representa ocupació real. |
| `hora_sin` | real, [−1, 1] | `sin(2π · hora / 24)`. |
| `hora_cos` | real, [−1, 1] | `cos(2π · hora / 24)`. |
| `dow_sin` | real, [−1, 1] | `sin(2π · dia_setmana / 7)`. |
| `dow_cos` | real, [−1, 1] | `cos(2π · dia_setmana / 7)`. |
| `doy_sin` | real, [−1, 1] | `sin(2π · (dia_any − 1) / dies_any)`, amb 365 o 366 dies. |
| `doy_cos` | real, [−1, 1] | `cos(2π · (dia_any − 1) / dies_any)`. |
| `cdh` | real, graus-hora | `max(temperatura − 18, 0)` per a l'interval horari; absent si manca temperatura. |
| `hdh` | real, graus-hora | `max(15.5 − temperatura, 0)` per a l'interval horari; absent si manca temperatura. |
| `temp_mitjana_24h` | real, °C | Mitjana temporal de temperatura a `(t−24 h, t]`, amb almenys una observació; inclou l'hora actual. |
| `consum_setmana_anterior` | real, kWh | Consum exactament a t−7 dies del mateix edifici; absent si no hi ha lectura. Referència de la línia base. |
| `consum_hora_setmana_4s` | real, kWh | Mediana dels consums disponibles exactament a t−7, t−14, t−21 i t−28 dies; almenys un valor vàlid. |
| `consum_mitja_28d` | real, kWh | Mitjana dels consums de `(t−35 dies, t−7 dies]`, amb almenys 168 observacions vàlides; no exigeix 28 dies complets. |

`VARIABLES_MODEL` conté **21 predictors**: les 19 variables de
`VARIABLES_BASE` més les dues de `VARIABLES_HISTORIC`. No inclou
identificadors, objectiu, metadades, `font`, `qualitat`, `dia_any` ni
`consum_setmana_anterior` (aquesta última s'utilitza separadament a la línia
base). Les variables històriques ignoren consums negatius, infinits, no
numèrics i absents. Amb hores completes, la mediana pot començar a les 168
hores i la mitjana a les 335; abans poden ser absents legítimament.

Les dues variables històriques només consulten consums anteriors o iguals
a t−7 dies. En canvi, la meteorologia és observada i la temperatura mitjana
inclou l'hora actual; aquest esquema no acredita una previsió futura sense
disposar de meteorologia prevista. La preparació dels models elimina les
files sense objectiu o sense algun dels 21 predictors.

### 3.4. `predictions`

Contracte: [prediccio.py](../src/enersight/models/prediccio.py),
`COLUMNES_PREDICCIONS`. Producció d'avaluació:
[entrenament.py](../src/enersight/models/entrenament.py).

| Camp | Tipus / unitat | Significat |
|---|---|---|
| `building_id` | text | Edifici. |
| `timestamp` | data/hora | Hora predita. |
| `model` | text | `baseline`, `ridge`, `random_forest`, `xgboost` o `prophet`, segons candidats disponibles. |
| `conjunt` | text | `validacio` o `prova` a l'avaluació; `nou` a `predir_periode`. |
| `prediccio` | real, kWh | Consum estimat. |
| `real` | real, kWh | Consum observat, procedent de `consum_kwh`; pot faltar en un període sense observacions. |
| `residu` | real, kWh | `real − prediccio`; positiu indica excés respecte del model. Absent si falta el consum real. |
| `laborable` | indicador 0/1 | Tipus de dia, heretat de les variables. |

La validació del contracte comprova camps requerits i duplicats de la clau
composta; no certifica per si sola tots els tipus, rangs o valors absents.
L'ordre físic de columnes pot variar. El nom `xgboost` també s'utilitza si
el constructor recorre a `HistGradientBoostingRegressor` per manca de XGBoost.

### 3.5. `sigma`

Font: [deteccio.py](../src/enersight/alertes/deteccio.py), `estimar_sigma`.

| Camp | Tipus / unitat | Significat |
|---|---|---|
| `building_id` | text | Edifici. |
| `laborable` | indicador 0/1 | Tipus de dia. |
| `sigma` | real, kWh | Desviació estàndard mostral dels residus de validació (`ddof=1`); mínim 0.000001 quan és finita. Amb menys de dues observacions vàlides pot quedar absent. |

No hi ha camp `model`: cal calcular-la amb les prediccions de validació
del model que s'utilitzarà per a les alertes, sense barrejar candidats.

## 4. Taules SQLite

Font: `ESQUEMA_SQL` de
[emmagatzematge.py](../src/enersight/comu/emmagatzematge.py).

### 4.1. `buildings`

| Camp | Tipus SQLite | Significat / restricció |
|---|---|---|
| `building_id` | TEXT, PRIMARY KEY | Codi pseudonimitzat, clau lògica requerida. |
| `site_id` | TEXT, NOT NULL | Lloc de BDG2. |
| `us_principal` | TEXT | Ús principal; admet NULL. |
| `superficie_m2` | REAL | Superfície en m²; admet NULL. |
| `any_construccio` | REAL | Any de construcció; pot tenir decimals per imputació amb mediana; admet NULL. |
| `lat` | REAL | Latitud en graus; admet NULL. |
| `lng` | REAL | Longitud en graus; admet NULL. |
| `timezone` | TEXT | Zona de la font, per exemple `US/Eastern` o `Europe/London`; admet NULL. No implica conversió de `timestamp`. |
| `pais` | TEXT | País inferit de la zona; el normalitzador aplica `US` per a zones no recollides al mapa; admet NULL a SQL. |
| `completitud` | REAL | Fracció 0–1 de lectures vàlides després de la neteja, no un percentatge 0–100; admet NULL. |

El [normalitzador](../src/enersight/ingesta/metadades.py) imputa superfície
i any amb la mediana del lloc i, si encara falta, la mediana global. Si no
hi ha valors disponibles poden continuar absents. No hi ha `CHECK` SQL
per als rangs de superfície, coordenades o completitud.

### 4.2. `map_ids`

| Camp | Tipus SQLite | Significat / restricció |
|---|---|---|
| `building_id` | TEXT, PRIMARY KEY | Codi pseudonimitzat, clau lògica requerida. |
| `id_original` | TEXT, NOT NULL, UNIQUE | Identificador original de BDG2; ús intern per a la correspondència. |

El codi s'assigna ordenant els identificadors de la mostra i numerant des
de `ED-001`. Si canvia la mostra, no es garanteix el mateix codi per a cada
edifici. No s'ha de publicar `map_ids` ni incorporar `id_original` a les
respostes de l'API o a les exportacions de presentació.

### 4.3. `alerts`

Fonts: [deteccio.py](../src/enersight/alertes/deteccio.py) i
[registre_alertes.py](../src/enersight/alertes/registre_alertes.py).

| Camp | Tipus SQLite | Significat / restricció |
|---|---|---|
| `id` | INTEGER, PRIMARY KEY AUTOINCREMENT | Identificador de la fila; no és una clau estable entre regeneracions. |
| `building_id` | TEXT, NOT NULL | Edifici afectat. |
| `inici` | TEXT, NOT NULL | Primera hora de l'episodi; es converteix a data en llegir. |
| `fi` | TEXT, NOT NULL | Última hora inclosa de l'episodi. |
| `hores` | INTEGER, NOT NULL | Nombre d'hores consecutives de l'episodi; amb hores completes és `(fi − inici)/1 h + 1`. |
| `gravetat` | TEXT, NOT NULL, CHECK | `atencio` o `critica`. |
| `signe` | TEXT, NOT NULL, CHECK | `exces` per residus positius o `defecte` per negatius. |
| `desviacio_max_sigma` | REAL | Màxim de `abs(residu / sigma)` de l'episodi, sense unitat; admet NULL a SQL. |
| `exces_kwh` | REAL | Suma signada dels residus, en kWh: negativa si és defecte de consum; admet NULL a SQL. |
| `model` | TEXT | Model emprat per a les prediccions; admet NULL a SQL. |
| `estat` | TEXT, DEFAULT 'oberta' | La persistència escriu `oberta`; SQL no limita el domini ni imposa NOT NULL. |
| `creada` | TEXT, DEFAULT CURRENT_TIMESTAMP | Moment d'inserció, en UTC segons el valor per defecte de SQLite, sense indicador de zona; admet NULL explícit. |

Hi ha un índex sobre (`building_id`, `inici`). La detecció retorna inicialment
els vuit camps des de `building_id` fins a `exces_kwh`; la persistència hi
afegeix `model` i `estat`, i SQLite genera `id` i `creada` quan s'ometen.
Una regeneració substitueix les alertes anteriors. L'exportador CSV desa
les columnes del DataFrame rebut, sense índex i amb dos decimals per als reals;
no garanteix que totes les exportacions tinguin els camps addicionals de SQL.

## 5. Informes i registres

| Fitxer | Camps / estructura | Significat |
|---|---|---|
| `data/informes/informe_neteja.csv` | `building_id`, `files`, `buits_inicials`, `R1_negatius`, `R2_zeros_sostinguts`, `R3_extrems`, `R3_tirades_conservades`, `R4_interpolats`, `R5_buits_finals`, `completitud_final` | Recompte de regles per edifici; els recomptes són enters i `completitud_final` és una fracció 0–1. |
| `data/informes/validacio_variables.json` | Llista d'objectes amb `comprovacio`, `estat`, `detall`. | `estat` és `OK`, `AVIS` o `ERROR`; un ERROR fa que la validació CLI acabi amb codi 1. |
| `data/informes/validacio_variables.md` | Les mateixes comprovacions en taula. | Versió llegible de l'informe. |
| `data/informes/metriques_per_edifici.csv` | `building_id`, `model`, `conjunt`, `n`, `rmse`, `mae`, `mape`, `cv_rmse`, `nmbe` | Mètriques per edifici, model i conjunt; `n` és el nombre de files avaluades. |
| `data/informes/resum_validacio.csv` | `model`, `mediana`, `iqr`, `edificis` | Mediana i rang interquartílic de CV(RMSE) de validació; `model` s'escriu com a índex amb nom. |
| `data/informes/resum_prova.csv` | `model`, `edificis`, `cv_rmse_mediana`, `nmbe_mediana`, `mape_mediana`, `pct_compleix_ashrae` | Resum de prova; mètriques i compliment expressats en %, amb `model` com a índex amb nom. |
| `data/informes/seleccio_model.json` | `model_seleccionat`, `criteri`, `pct_edificis_compleixen_ashrae_prova`, `objectiu_RNF01_assolit` | Textos, percentatge i booleà; el model es tria amb validació, i l'objectiu del projecte es calcula sobre prova. |
| `alertes.csv` (ruta escollida en exportar) | Camps de les alertes rebudes per l'exportador. | Detall d'episodis; la ruta no està fixada per `exportar_csv`. |
| `data/informes/resum_alertes.csv` | `building_id`, `atencio`, `critica`, `total`, `exces_kwh` | Recompte per edifici i energia signada; l'orquestrador desa el resultat de `resum_alertes`. |
| `logs/darrera_execucio.json` | `data`, `segons_totals`, `etapes` | Data/hora local de l'execució sense zona explícita, durada total en segons i llista d'etapes. |
| `logs/pipeline_AAAAMMDD_HHMMSS.log` | Data/hora, nivell, mòdul, missatge. | Registre textual de l'execució. |

Cada entrada d'`etapes` té `etapa`, `estat` (`ok` o `error: ...`), `segons`
i les mètriques que hi afegeixi l'etapa. La ingesta actual hi incorpora
`edificis`, `files` i `pct_valids` (aquest últim en %, 0–100).

Segons [metriques.py](../src/enersight/models/metriques.py), RMSE i MAE
s'expressen en kWh; MAPE, CV(RMSE) i NMBE en %. El MAPE exclou les hores
amb `abs(real) <= 1e-9`; pot ser absent si no queda cap hora. CV(RMSE) i
NMBE poden ser absents si la mitjana real és zero; NMBE també si no hi ha
prou observacions. El criteri implementat per al compliment horari és
CV(RMSE) ≤ 30 % i |NMBE| ≤ 10 %.

## 6. Contractes de l'API i la deriva (TEA4)

Els camps inicialment revisats al ZIP s'han contrastat el 09/12 amb els
fitxers integrats [api/servei.py](../src/enersight/api/servei.py),
[api/app.py](../src/enersight/api/app.py) i
[models/deriva.py](../src/enersight/models/deriva.py). La validació local
amb TestClient utilitza dades temporals; la prova del servei desplegat i
de les dades finals es registra a [proves_acceptacio.md](proves_acceptacio.md).

### 6.1. Respostes JSON de l'API

| Ruta directa (GET) | Estructura |
|---|---|
| `/salut` | Objecte amb `estat` (`ok` o `sense_dades`), `versio` (text) i `dades_disponibles` (booleà). |
| `/edificis` | Llista d'objectes amb `building_id`, `site_id`, `us_principal`, `superficie_m2`, `any_construccio`, `pais`, `completitud`, si els camps existeixen. |
| `/edificis/{building_id}/prediccions` | Objecte amb `building_id`, `model`, `files` (enter), `retallat` (booleà) i `dades` (llista de `timestamp`, `real`, `prediccio`, `residu`). Només conjunt `prova`; reals arrodonits a tres decimals. |
| `/edificis/{building_id}/alertes` | Objecte amb `building_id`, `total` (enter) i `alertes` (llista de `inici`, `fi`, `hores`, `gravetat`, `signe`, `desviacio_max_sigma`, `exces_kwh`, `model`, `estat`, si existeixen). |
| `/models/resum` | Objecte amb `model_seleccionat`, `conjunt` (`prova`), `models` (registres de `resum_prova`) i `edificis_a_reentrenar` (llista de codis). |

El proxy hi afegeix el prefix `/api/`. La conversió dels registres
de pandas serialitza les columnes de tipus data a `AAAA-MM-DDTHH:MM:SS`
sense zona i els valors absents a `null`. Els camps SQL `inici` i `fi` es
converteixen a data abans de retornar-los. Cap resposta inclou `map_ids`
ni `id_original`. El servei limita els codis a `ED-` més tres dígits.

### 6.2. Taules calculades de deriva

Són DataFrames calculats; el paquet no en defineix un fitxer persistent.

| Taula / funció | Camps | Significat |
|---|---|---|
| `mape_diari` | `building_id`, `dia`, `mape` | `dia` és la data normalitzada a mitjanit; MAPE diari en %, excloent consums reals nuls segons el llindar del codi. |
| `mape_mobil` | Els anteriors i `mape_mobil`. | Mitjana de fins a 30 registres diaris per edifici, amb almenys 7 valors vàlids per defecte; si falten dies no equival necessàriament a 30 dies naturals. |
| `estat_deriva` | `building_id`, `dia`, `mape_referencia`, `mape_mobil_actual`, `llindar`, `cal_reentrenar` | Últim estat calculable per edifici, per al model indicat i conjunt `prova`. Referència = MAPE de validació; errors i llindar en %. |

`llindar = max(20, 1.5 · mape_referencia)` per defecte, i
`cal_reentrenar` és un booleà cert quan `mape_mobil_actual > llindar`.
Si manca la referència, el càlcul del llindar usa zero i conserva el mínim
absolut. Si no hi ha prou dades de MAPE mòbil, l'edifici no apareix a
`estat_deriva`; això no equival a certificar absència de deriva.

## 7. Comprovació i límits de la revisió

La revisió inicial del 05/12/2026 contrasta els camps amb els constructors,
el contracte de prediccions, l'esquema SQL i les extensions del ZIP. La del
09/12 actualitza el document amb l'orquestrador i els mòduls integrats de
`main`. Les mostres locals disponibles són:

| Mostra | Camps | Interpretació |
|---|---|---|
| `data/processed/features_base_eda.csv.gz` | 29 | Inclou calendari, variables base i retard setmanal, sense les dues variables de nivell recent. |
| `data/processed/features_eda_nivell_recent.csv.gz` | 31 | Afegeix `consum_hora_setmana_4s` i `consum_mitja_28d`. |

Aquestes mostres exploratòries conserven identificadors originals de BDG2,
no tenen `qualitat` i contenen meteorologia incompleta. La seva font
`bdg2_temperatura_observada` correspon a l'EDA, no al normalitzador
meteorològic general. No s'han de presentar com les taules normalitzades
pseudonimitzades de producció ni com una execució final del TEA4.
Vegeu [guia_eda.md](guia_eda.md) i
[guia_nivell_recent.md](guia_nivell_recent.md).

En aquesta revisió no hi ha una base SQLite ni els fitxers finals
`readings.parquet`, `weather.parquet`, `features.parquet`,
`predictions.parquet` i `sigma.parquet` disponibles a `data/`.
La conformitat física d'aquestes sortides s'haurà de comprovar a la VM
després de l'execució de referència; no s'hi atribueixen resultats encara
no obtinguts.

| Versió del document | Data | Canvi |
|---|---|---|
| v1.0 · revisió inicial TEA4 | 05/12/2026 | Contrast del borrador amb els camps reals del codi; ampliació de variables, SQL i informes; correcció d'horaris, absències i finestres històriques; identificació dels contractes TEA4 pendents d'integració. |
| v1.0 · integració TEA4 | 09/12/2026 | Actualització de l'orquestrador, les sortides d'alertes i els contractes d'API/deriva amb el codi integrat de `main`. |
