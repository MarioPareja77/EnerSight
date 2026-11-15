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
El pipeline haurà d'utilitzar aquest retorn abans d'entrenar; no s'ha modificat
el pipeline d'altres branques ni s'afirma que ja s'hagi integrat aquest control.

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
