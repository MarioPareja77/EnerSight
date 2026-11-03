# Variables de calendari i festius

Tasca 3.2.3 / RF04, prevista per al 04/11/2026 i preparada el 03/11/2026.
S'afegeix `src/enersight/variables/calendari.py`, adaptat del prototip del grup,
i el bloc `calendari` a `config.yaml`.

## Variables generades

- `hora`: 0-23.
- `dia_setmana`: 0 (dilluns) a 6 (diumenge).
- `cap_setmana`, `festiu` i `laborable`: indicadors 0/1.
- `mes` i `dia_any`.
- `hora_sin`, `hora_cos`, `dow_sin`, `dow_cos`, `doy_sin` i `doy_cos`:
  codificació cíclica per representar continuïtat entre hores, setmanes i anys.

`laborable=1` indica dilluns-divendres no festiu. No garanteix que un edifici
estigui obert: encara no incorpora calendaris escolars, ocupació o tancaments.
La codificació anual té en compte els anys de 366 dies.

## País i referència temporal

`variables_calendari(timestamp, pais)` accepta un codi de país per a totes
les files o una sèrie de codis aparellada per posició. Conserva l'índex i
l'ordre de les dates. La sèrie ha d'estar en hora local de cada lloc.
El mòdul no converteix UTC/LST a hora local ni dedueix el país.

El país per defecte de la configuració és US. Només s'ha d'aplicar quan no
es disposi del país del lloc: no s'ha d'imposar US a tots els edificis.
Els països desconeguts i les dades absents produeixen un error explícit.

Es fan servir els calendaris públics per país de `holidays`, inclosos els
dies de substitució (`observed=True`). No es configura cap subdivisió
regional. No s'utilitza una llista incompleta de festius de reserva.

## Execució i comprovació

`holidays>=0.45` ja figura a `requirements.txt` i s'ha instal·lat a `.venv`.

```powershell
$env:PYTHONPATH = 'src'
@'
import pandas as pd
from enersight.comu.config import carregar_config
from enersight.variables.calendari import variables_calendari

cfg = carregar_config()
dates = pd.Series(pd.to_datetime([
    '2016-12-25 10:00', '2016-12-26 10:00', '2016-12-27 10:00',
]))
resultat = variables_calendari(dates, cfg['calendari']['pais_per_defecte'])
resultat.insert(0, 'timestamp', dates)
print(resultat[['timestamp', 'cap_setmana', 'festiu', 'laborable']].to_string(index=False))
'@ | .\.venv\Scripts\python.exe -
```

En US, el dia 25 és Nadal, el 26 és el festiu de substitució i el 27 és
dimarts no festiu. Els indicadors `festiu` són `[1, 1, 0]` i els de
`laborable` són `[0, 0, 1]`.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_calendari.py -v
.\.venv\Scripts\python.exe -m pytest -q
```

Resultat verificat: 12 casos de calendari i **28 proves totals superades**.
La integració amb la taula de variables es farà a la tasca següent; el
notebook d'EDA continua distingint Dl-Dv i Ds-Dg, tal com documenta.

Documentació de la llibreria:
https://holidays.readthedocs.io/en/latest/api/
