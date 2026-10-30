# Anàlisi exploratòria: 30/10/2026

Tasca 3.2.2. S'incorporen `src/enersight/variables/eda.py` i el quadern
`notebooks/01_eda_arnau.ipynb`, adaptats del prototip del grup. El quadern
original pressuposava una taula features futura i conclusions encara no
comprovades. Aquesta versió s'executa amb dades públiques reals i calcula
les observacions a partir dels resultats.

## Dades utilitzades

Mostra exploratòria de 3 edificis Education/Office amb comptador elèctric,
un de cadascun dels tres primers llocs elegibles en l'ordre de les metadades.
No és una mostra representativa ni la selecció definitiva de 30 edificis.
S'analitza 2016-2017 de manera descriptiva; abans de decidir variables per al
model caldrà restringir l'EDA al conjunt d'entrenament.

La funció de descàrrega consulta el CSV de metadades, extreu tres columnes
del CSV complet d'electricitat netejada pel proveïdor i filtra la meteorologia
dels llocs seleccionats. La temperatura és observada (`airTemperature`),
en hora local de BDG2. No es fa servir la radiació estimada ni NASA en aquest EDA.

Els fitxers seleccionats i la procedència es desen a `data/raw/eda_mostra/`.
No s'han executat les regles de neteja pròpies de M1 ni el futur pipeline de
variables. No s'han integrat fitxers d'altres branques per executar el quadern.

## Executar des de VS Code

Ja s'han instal·lat les eines EDA a `.venv`. Per reproduir la instal·lació
en un entorn que ja tingui les dependències bàsiques del projecte:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-eda.txt
```

Execució des de l'arrel d'EnerSight:

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -m enersight.variables.eda --descarregar-mostra
```

La primera execució llegeix uns 175 MB del CSV de consum, tot i conservar
només tres edificis. Les següents execucions reutilitzen la mostra local.
Si els fitxers ja existeixen, es pot ometre `--descarregar-mostra`.

Per veure el notebook, obre `notebooks/01_eda_arnau.ipynb`, selecciona el
kernel `.venv/Scripts/python.exe` i prem **Run All / Executar-ho tot**.
Si VS Code ho demana, instal·la l'extensió Jupyter de Microsoft.

## Figures i resultats

Les sortides són a `data/informes/eda/`:

1. `01_perfil_horari.png`: consum relatiu de Dl-Dv i Ds-Dg, sense festius.
2. `02_consum_temperatura.png`: consum i temperatura diaris per edifici.
3. `03_mapa_calor.png`: patró d'hora i dia de la setmana.
4. `04_completitud.png`: disponibilitat de consum i temperatura.
5. `05_serie_exemple.png`: consum diari d'un edifici de la mostra.

També es generen `qualitat_edificis.csv`, `agregats_diaris.csv`,
`resum_eda.json` i `conclusions.md`. Les dades i les figures locals queden
fora de Git perquè `data/` està ignorat. El notebook conserva les sortides
executades perquè es puguin revisar sense repetir la descàrrega.

## Interpretar les figures

- La normalització divideix el consum per la mitjana de cada edifici.
  Als perfils, cada edifici pesa igual en cada hora i tipus de dia.
- Dl-Dv no és exactament laborable: encara no s'ha implementat el calendari
  de festius previst per a la tasca següent.
- Un dia necessita almenys 18 hores vàlides per al gràfic consum-temperatura.
  Una suma diària amb menys de 18 lectures queda absent, mai es força a zero.
- La completitud es calcula sobre totes les hores del període comú, també
  les que falten completament a la taula.
- Els zeros s'informen, sense considerar-los automàticament avaries.
- La correlació lineal i les medianes per rang tèrmic no demostren una forma
  de V. Cal revisar el gràfic per edifici i l'amplitud tèrmica disponible.

## Verificació

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

S'afegeixen proves que comproven la unió sense duplicats, les hores absents,
els dies incomplets, el cas sense caps de setmana i el rebuig d'entrades
inadequades. Aquestes proves usen dades controlades, separades de la mostra real.

Fonts: https://github.com/buds-lab/building-data-genome-project-2
i https://doi.org/10.1038/s41597-020-00712-x
