# Primera integració de meteorologia

Objectiu: revisar i validar el client horari NASA POWER abans d'integrar-lo.
El mòdul parteix del prototip del grup generat amb assistència d'IA.
Aquesta guia correspon a la primera integració, centrada en NASA POWER.
La font alternativa BDG2 es descriu a `guia_meteo_bdg2.md`.
La unió amb els consums continua pendent de validació.

## 1. Comprovar la branca

Executa les ordres des de l'arrel d'EnerSight, en una terminal PowerShell:

```powershell
git status --short --branch
```

La branca d'aquesta tasca és `feature/m3-variables`.

## 2. Preparar l'entorn

Si `.venv` ja existeix i les dependències estan instal·lades, pots ometre
aquest pas. No cal activar l'entorn ni canviar la política de PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install pandas numpy requests PyYAML pytest
```

Aquesta selecció cobreix el client meteorològic. `requirements.txt` conté
també les dependències de la resta del projecte.

## 3. Entendre el mòdul

- `MAPA_NASA`: tradueix els noms dels paràmetres a les columnes d'EnerSight.
- `VALOR_BUIT_NASA`: `-999` indica un valor absent; no és una temperatura real.
- `parsejar_resposta_nasa`: transforma el JSON en un DataFrame, ordena les
  dates i substitueix el sentinella per `NaN`.
- `descarregar_nasa_power`: consulta l'API o reutilitza el JSON de la memòria
  cau. La clau inclou URL, coordenades, paràmetres i període.
- `raise_for_status`: propaga els errors HTTP. Una resposta invàlida no es desa.

La consulta fa servir LST (hora solar local). NASA adverteix que pot diferir
de l'hora oficial. Cal validar l'alineació amb BDG2 abans d'unir les taules.
Font: https://power.larc.nasa.gov/docs/services/api/temporal/hourly/

## 4. Executar les proves sense Internet

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

La bateria meteorològica conté 13 casos. Cobreix el parseig, els valors
absents, la cache, els errors HTTP o de format i la font alternativa BDG2.
Les comprovacions de parseig i humitat són a `tests/test_variables.py`.
`pytest.ini` configura la ruta `src` automàticament per a les proves.
Les peticions d'aquestes proves són simulades; no validen la disponibilitat
del servei extern.

## 5. Fer una consulta real curta

```powershell
$env:PYTHONPATH = 'src'
@'
from pathlib import Path
from enersight.comu.config import carregar_config
from enersight.variables.meteo import descarregar_nasa_power

cfg = carregar_config()
df = descarregar_nasa_power(
    'barcelona_prova', 41.3874, 2.1686, cfg['meteo'],
    Path('data/raw/nasa_cache'), inici='20160101', fi='20160101',
)
print(df.head().to_string(index=False))
print('Files:', len(df))
print('Valors absents per columna:')
print(df.isna().sum().to_string())
'@ | .\.venv\Scripts\python.exe -
```

Per a aquest dia s'esperen 24 registres horaris. Executa-ho una altra vegada:
ha de reutilitzar el JSON guardat a `data/raw/nasa_cache`.
La carpeta `data/` està exclosa de Git. Aquesta prova d'un dia no valida
encara la descàrrega de tot el període 2016-2017 ni l'alineació amb comptadors.

## 6. Revisar abans de compartir

```powershell
git diff -- config.yaml
git status --short
```

Els fitxers nous no apareixen a `git diff` fins que s'afegeixen a l'índex;
obre'ls a l'editor per revisar-los. Després de comprovar i entendre el canvi:

```powershell
git add config.yaml src/enersight/variables/__init__.py src/enersight/variables/meteo.py tests/test_meteo_nasa.py docs/guia_meteo_nasa.md
git diff --cached
git commit -m "Integra i prova el client NASA POWER amb cache local"
git push -u origin feature/m3-variables
```

Obre una pull request cap a `main` i demana revisió a Mario. Descriu
l'adaptació del prototip, les correccions i les proves que hagis fet realment.
Els commits porten la data real de la feina.
