# Primeres proves M3: tasca 4.1 (27/10/2026)

Les comprovacions meteorològiques es van començar en les integracions del
client NASA i de l'alternativa BDG2. Aquesta tasca les organitza i prepara
la configuració comuna per executar-les des de l'arrel del repositori.

## Canvis

- `pytest.ini`: busca proves a `tests/` i afegeix `src/` a la ruta de Python.
- `tests/conftest.py`: proporciona una resposta NASA, una configuració i
  dades BDG2 sintètiques. Cada prova rep una instància independent.
- `tests/test_variables.py`: comprova el parseig NASA (dates, ordre, columnes,
  identificador, font i -999 com a absent) i la humitat relativa de Magnus
  (saturació, aire sec i propagació de dades absents).
- Els altres dos fitxers de proves conserven les comprovacions de cache,
  errors, conversió BDG2, radiació, interpolació i selecció de font.

No s'importen els futurs mòduls d'ingesta/demo. Les peticions NASA de les
proves estan simulades; aquesta bateria no depèn d'Internet.
No s'ha modificat el codi de producció de meteorologia.

## Execució a PowerShell

Només les dues comprovacions previstes per a aquesta tasca:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_variables.py -v
```

Tota la bateria disponible:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Resultat verificat: **13 passed**, sense definir `PYTHONPATH`.
La configuració de pytest només afecta les proves; les execucions manuals
de Python amb imports d'enersight encara necessiten `PYTHONPATH=src`.
