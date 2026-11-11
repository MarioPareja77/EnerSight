# Alternativa meteorològica BDG2

Integració del 23/10/2026, tasca 3.2.1 i requisit RF02. Parteix del prototip
del grup amb adaptacions i proves. El client NASA i la seva cache es conserven.

## Què s'afegeix

Les funcions són a `src/enersight/variables/meteo.py`:

- `humitat_relativa`: estima humitat a partir de temperatura i punt de rosada.
- `elevacio_solar`: aproxima la posició solar a partir de data, hora i latitud.
- `radiacio_estimada`: estima radiació amb la posició solar i la nuvolositat.
- `meteo_des_de_bdg2`: transforma weather.csv a les mateixes columnes que NASA.
- `completar_buits`: regularitza cada lloc a hores i interpola buits interiors
  sencers de fins a sis hores. Els buits llargs i els dels extrems queden absents.
- `obtenir_meteo`: consulta NASA o utilitza BDG2 segons la configuració; si
  NASA falla, intenta fer servir les dades BDG2 rebudes.

La taula de sortida conté `site_id`, `timestamp`, `temperatura`, `humitat`,
`radiacio`, `precipitacio` i `font`. `font` identifica NASA POWER o BDG2;
en BDG2, humitat i radiació són estimacions, no mesures directes.

## Executar les proves

Des de l'arrel del repositori, a PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Resultat verificat: **13 passed**. Des de la reorganització del 27/10,
hi ha 4 casos a `test_meteo_nasa.py`, 7 a `test_meteo_bdg2.py` i 2 a
`test_variables.py`; els mateixos casos s'han conservat sense duplicar-los.
No requereix instal·lar més dependències ni arrencar Docker.
Les proves de fallada de NASA són simulades i no depenen d'Internet.

Comprovació ràpida de la humitat:

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -c "from enersight.variables.meteo import humitat_relativa; print(humitat_relativa(20.0, 20.0))"
```

El resultat esperat és `100.0`.

## Exemple de l'alternativa quan NASA falla

```powershell
$env:PYTHONPATH = 'src'
@'
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import requests
from enersight.variables.meteo import obtenir_meteo

buildings = pd.DataFrame({'site_id': ['prova'], 'lat': [41.4], 'lng': [2.2]})
weather = pd.DataFrame({
    'site_id': ['prova', 'prova'],
    'timestamp': pd.to_datetime(['2016-06-21 12:00', '2016-06-21 14:00']),
    'airTemperature': [20.0, 22.0], 'dewTemperature': [20.0, 20.0],
    'cloudCoverage': [0.0, 4.0], 'precipDepth1HR': [0.0, 0.0],
})
with patch('enersight.variables.meteo.descarregar_nasa_power',
           side_effect=requests.ConnectionError('Fallada simulada de NASA')):
    df = obtenir_meteo(buildings, weather, {'font': 'nasa_power'}, Path('data/raw/nasa_cache'))
print(df.to_string(index=False))
'@ | .\.venv\Scripts\python.exe -
```

Ha d'aparèixer l'avís de fallada simulada, seguit de tres files (12, 13 i 14 h)
amb `font=bdg2`; l'hora 13 es reconstrueix per interpolació. Les dades
d'aquest exemple són sintètiques i no s'han de presentar com a mesures reals.

## Límits d'aquesta integració

- La radiació conserva l'aproximació simplificada del prototip, pendent de
  calibratge. Suposa hora solar; no corregeix longitud ni horari d'estiu.
- Si falta la nuvolositat, s'assumeix 4/8 i s'emet un avís.
- Des de la tasca 3.2.4, si manca la latitud s'estima la radiació amb 40 graus,
  s'emet un avís i es marca `font=bdg2_latitud_estimada`. Sense coordenades
  vàlides no es consulta NASA.
- Si no existeixen dades BDG2 per al lloc, s'emet un error explícit.
- La tasca 3.2.4 afegeix `eliminar_valors_impossibles` abans d'interpolar.
  Només si tota la precipitació d'un lloc és absent s'assumeix 0 mm, amb
  avís i marca `precipitacio_assumida` a `font`. Els buits parcials llargs
  es mantenen com a NaN.
- `obtenir_meteo` rep weather.csv ja carregat: no substitueix el mòdul
  d'ingesta de Mario. La integració completa amb consum encara no s'ha validat.

S'ha comprovat l'esquema amb les primeres 24 files del CSV oficial; les proves
funcionals d'aquesta integració utilitzen dades petites i controlades.
Font de l'esquema: https://github.com/buds-lab/building-data-genome-project-2/tree/master/data/weather

## Fitxers del canvi

```powershell
git diff -- src/enersight/variables/meteo.py
git status --short
```

Revisa també el nou `tests/test_meteo_bdg2.py` i aquesta guia. El canvi no
inclou commit ni push automàtics.
