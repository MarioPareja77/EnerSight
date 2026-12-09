# Qualitat de variables i correccions meteorològiques

Tasca 3.2.4 prevista per al 10/11/2026, preparada l'11/11/2026. Adaptació
del prototip del grup, compatible amb les variables base disponibles avui.
L'actualització preparada el 15/11 per al 17/11 afegeix la validació del nivell
recent; els detalls i el període inicial són a `guia_nivell_recent.md`.

## Correccions meteorològiques

- `eliminar_valors_impossibles` converteix en NaN dades no numèriques,
  infinites o fora dels rangs operatius abans de completar buits.
- Rangs del prototip: temperatura -50 a 60 °C, humitat 0-100 %, radiació
  0-1400 W/m² i precipitació 0-300 mm/h. Són criteris operatius del projecte,
  no límits físics universals, i caldrà revisar-los segons el lloc.
- Si falten coordenades vàlides no es consulta NASA: s'intenta BDG2.
  Si manca la latitud, s'estima la radiació amb 40 graus; s'emet un avís i
  es marca `font=bdg2_latitud_estimada`. No s'inventen coordenades per a NASA.
- Si tota la precipitació d'un lloc és absent després de la neteja, s'assumeix
  0 mm, s'emet un avís i s'afegeix `|precipitacio_assumida` a `font`.
  Això és una hipòtesi del prototip, no una observació d'absència de pluja.
- Els buits parcials llargs es mantenen absents. Es conserva l'esquema de
  set columnes meteorològiques i la marca de font passa a la taula features.

## Validació

`validar_features(df)` retorna comprovacions amb estat `OK`, `AVIS` o `ERROR`:

- Estructura, claus absents, duplicats i dates vàlides.
- Continuïtat de les sèries per edifici, ordenant les dates abans de comparar.
- Marques a hores exactes, rangs i valors enters als indicadors de calendari.
- Dades absents, no numèriques o infinites a les variables base: cap buit és
  OK, menys de l'1 % a la pitjor columna és AVIS, i l'1 % o més és ERROR.
- Consum negatiu o infinit és ERROR; consum absent és AVIS i s'ha de filtrar
  abans d'entrenar. Els zeros no es consideren automàticament avaries.
- Coherència laborable/festiu, correspondència de calendari amb timestamp
  i parelles de codificació sin/cos.
- AVIS si la font identifica latitud estimada o precipitació assumida.

Una correlació baixa consum-temperatura no es tracta com a error. Tampoc
es presenta una hora de temperatura màxima com a prova d'alineació temporal:
la validació de zones horàries entre fonts continua sent necessària.

`desar_informe(resultats, directori)` genera `validacio_variables.json` i
`validacio_variables.md` i retorna False si hi ha errors o cap comprovació.
El pipeline integrat de `main` ja utilitza aquest retorn abans d'entrenar:
si és fals, l'etapa de variables llança un error i no publica `features`.
La revisió del 09/12 afegeix una prova d'integració que comprova aquesta
aturada i que models i alertes no s'executen.

## Execució

```powershell
.\.venv\Scripts\python.exe -m pytest -q
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -m enersight.variables.validacio data/processed/features_base_eda.csv.gz
```

Resultat de la bateria: **48 proves superades**. Inclou casos d'entrada
incompleta, dates desordenades, salts, duplicats, meteorologia absent,
correccions i suposicions explícites. No calen dependències noves.

El segon comandament valida la mostra parcial de l'EDA i deixa l'informe a
`data/informes/validacio_variables.md`. Detecta ERROR perquè la mostra encara
té humitat, radiació i precipitació absents: això és el resultat correcte
del diagnòstic, no una prova que el codi hagi fallat. No es modifica la mostra
ni s'aplica retrospectivament la hipòtesi de precipitació zero a aquest CSV.

La CLI acaba amb codi 1 si hi ha ERROR i 0 si només hi ha OK/AVIS.
També accepta CSV.gz o Parquet; aquest últim requereix el motor Parquet
corresponent. Les sortides locals de `data/` no es versionen a Git.

## Demostració d'injecció d'errors (TEA4 · PA-03)

Preparada el 05/12/2026, avançant la tasca prevista per al 07/12.
`scripts/prova_validacio.py` adapta el script del paquet TEA4: primer exigeix
que les dades originals no tinguin ERROR i després comprova, per separat,
cinc temperatures de 85 °C i tres duplicats d'edifici i hora (o menys si
la taula és més curta). La prova només se supera si es detecten tots dos
tipus d'error. Així un error preexistent no es confon amb una injecció detectada.

Execució local sense dades finals, amb una mostra sintètica explícita de
400 hores construïda amb les funcions del projecte:

```powershell
.\.venv\Scripts\python.exe scripts/prova_validacio.py --demo
```

Per a una taula existent, es pot indicar `--fitxer ruta/features.parquet`
o una ruta CSV/CSV.gz. Sense arguments llegeix `features.parquet` segons
la configuració i el motor d'emmagatzematge del projecte. Si falta el fitxer
no passa automàticament a demo. La mostra EDA local, amb meteorologia
incompleta, dona NO SUPERADA a la fase de dades originals, tal com correspon.

Comandament per a la VM, amb la imatge reconstruïda i una taula de
variables completa:

```bash
docker compose run --rm pipeline python scripts/prova_validacio.py
```

El Dockerfile de Mario integrat el 09/12 ja copia `scripts/` a la imatge.
La comprovació al contenidor amb dades finals continua pendent; Docker
Desktop no tenia el motor en marxa durant aquesta revisió local.
La demostració no modifica dades, no desa informes i no executa el pipeline.
El script verifica el validador; la prova d'integració següent comprova
l'aturada de l'orquestrador amb entrades temporals:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_integracio_variables.py::test_pipeline_atura_models_si_variables_invalides -q
```

`--demo` tampoc substitueix la prova d'acceptació amb dades de la VM.

Codis de sortida: **0** si les dues injeccions es detecten amb originals
sense ERROR, **1** si falla aquesta condició i **2** davant problemes de
lectura o d'arguments. Els AVIS es mostren i no bloquegen la demostració.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_prova_validacio.py tests/test_validacio.py -q
```

Verificació del 05/12/2026: **83 proves superades** a la bateria completa,
incloent 10 proves noves de la demostració. El mode demo detecta les cinc
temperatures i els tres duplicats. La mostra EDA real de 52.632 files es
rebutja correctament pels errors originals i es conserva sense canvis;
també es comprova el codi 2 quan falten les dades configurades.
S'han instal·lat al `.venv` local `joblib` i `pyarrow`, dependències ja
declarades a `requirements.txt`; no s'ha canviat el fitxer de dependències.

Verificació del 09/12/2026, després d'integrar `main`: **112 proves
superades** amb la cobertura ampliada de CI. La prova nova de l'orquestrador
confirma que un consum negatiu provoca ERROR, codi 1 i absència de crides
a models/alertes. Les entrades i els informes d'aquesta prova són temporals.
