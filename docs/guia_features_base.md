# Taula de variables base (06/11/2026)

Actualització preparada el 15/11 per a la tasca del 17/11: la taula incorpora
també les dues variables històriques descrites a `guia_nivell_recent.md`.
El text següent descriu la versió base del 06/11.

Tasca 3.2.3. `src/enersight/variables/features.py` uneix lectures, metadades
normalitzades, meteorologia i calendari. És una adaptació del prototip del
grup amb comprovacions de cardinalitat i de correspondència temporal.

## Entrades

`construir_features(lectures, buildings, meteo, pais_per_defecte='US')`:

- `lectures`: `building_id`, `timestamp`, `consum_kwh`. Es conserven altres
  camps de lectura, com `qualitat`, si existeixen.
- `buildings`: `building_id`, `site_id`, `pais`, `superficie_m2`, `us_principal`.
- `meteo`: `site_id`, `timestamp`, `temperatura`, `humitat`, `radiacio`,
  `precipitacio` i, opcionalment, `font`.

Les entrades han de compartir la mateixa referència horària local. No es
converteixen zones horàries ni es normalitzen les metadades originals BDG2;
això correspon als mòduls anteriors. No es modifiquen els DataFrames rebuts.

## Sortida

Una fila per lectura, ordenada per edifici i hora, amb 19 variables base:

- Hora, dia de la setmana, cap de setmana, festiu, laborable i mes.
- Sinus i cosinus d'hora, dia de la setmana i dia de l'any.
- Temperatura, humitat, radiació i precipitació.
- `cdh=max(temperatura-18, 0)` i `hdh=max(15.5-temperatura, 0)`.
- `temp_mitjana_24h`: mitjana temporal de les últimes 24 hores, inclosa l'actual.

`VARIABLES_MODEL` és una còpia de `VARIABLES_BASE`. Els llindars CDH/HDH
provenen del prototip i no s'han calibrat amb el conjunt de prova.

També s'afegeix `consum_setmana_anterior`, només per a la línia base:
busca la mateixa hora de fa set dies, no simplement 168 files enrere.
No pertany a `VARIABLES_MODEL`. No s'afegeixen `VARIABLES_HISTORIC`,
`consum_hora_setmana_4s` ni `consum_mitja_28d`; corresponen al 17/11.

Es rebutgen claus absents, duplicats i edificis sense metadades. La
meteorologia absent es conserva com a NaN, sense inventar observacions.
Un país absent rep el valor per defecte i genera un avís; un país desconegut
es rebutja al calendari. El consumidor pot passar el valor de configuració:

```python
features = construir_features(
    lectures, buildings, meteo,
    pais_per_defecte=cfg['calendari']['pais_per_defecte'],
)
```

## Verificació

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_features.py -v
.\.venv\Scripts\python.exe -m pytest -q
```

Vuit casos de features i **36 proves totals superades**. Es comproven files,
columnes, duplicats, país per defecte, absència de meteorologia, finestres
temporals, separació entre edificis i conservació de les entrades.

També s'ha executat una unió amb les 52.632 lectures reals de la mostra EDA.
La mostra local només inclou temperatura: s'han mantingut absents humitat,
radiació, precipitació i superfície. Els països s'han assignat explícitament
a partir de les zones horàries conegudes dels tres llocs. La sortida parcial
és `data/processed/features_base_eda.csv.gz`, exclosa de Git.
No és una taula completa preparada per entrenar: acredita la unió i el
calendari amb dades reals, sense substituir la futura integració del pipeline.

Les variables usen meteorologia observada; per a una predicció futura real
caldrà aportar informació meteorològica disponible en l'instant de predicció.
