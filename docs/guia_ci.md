# Proves completes de M3 i integració contínua (24/11/2026)

Últim canvi del calendari de codi d'Arnau, tasca 4.1. S'afegeix el workflow
`.github/workflows/proves.yml` i una prova d'integració dels components M3.

## Execució automàtica

El workflow `Proves EnerSight` s'activa amb pushes a qualsevol branca,
canvis d'una pull request dirigida a `main` i el desencadenant manual
`workflow_dispatch`. No publica ni desplega l'aplicació.

Executa dos jobs independents, amb Python 3.11:

- Ubuntu (`ubuntu-latest`).
- Windows (`windows-latest`).

Instal·la `requirements-ci.txt`, que inclou les dependències de
`requirements.txt` i `pytest-cov`. S'instal·len també les dependències dels
altres mòduls per permetre l'execució de les seves proves quan s'integrin.
Es cachegen les descàrregues de pip segons els fitxers de dependències.
Les accions utilitzades estan fixades a commits verificats dels tags v6
de checkout/setup-python i v4 d'upload-artifact.

La comanda executa tota la bateria disponible i mesura cobertura, incloses
branques, de `enersight.variables`. Si una prova falla o la cobertura M3 és
inferior al 60 %, el job falla. El llindar no certifica la cobertura d'M1.

Els informes JUnit i cobertura XML es publiquen com a artifacts diferents
per sistema operatiu durant 14 dies, també si fallen les proves. Si falla
la instal·lació, encara no hi haurà informes per publicar.

## Independència de dades locals i xarxa

Les proves no necessiten els fitxers de `data/` ni credencials NASA. Una
fixture autouse bloqueja peticions HTTP reals via requests: els serveis
externs s'han de simular explícitament. La instal·lació de dependències
del runner sí necessita Internet.

`test_integracio_variables.py` comprova:

- Meteorologia alternativa quan NASA falla de manera simulada.
- Unió de lectures i metadades, calendari US/GB i historial de dos edificis.
- Conservació de files, claus úniques i disponibilitat de variables de model.
- Validació i persistència de l'informe JSON.
- Codis de sortida 0/1 de la CLI segons el resultat i generació de Markdown.

Utilitza dades sintètiques de 50 dies per lloc; no són resultats de models
ni evidències de qualitat sobre la mostra real del projecte.

## Reproduir localment

`pytest-cov` ja s'ha instal·lat a `.venv`. Per reproduir tot l'entorn de CI
en una instal·lació nova:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ci.txt
```

Des de l'arrel del projecte:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/junit.xml --cov=enersight.variables --cov-branch --cov-report=term-missing --cov-report=xml:reports/coverage.xml --cov-fail-under=60
```

Resultat local verificat en Windows/Python 3.11.5: **58 proves superades**,
**86,81 % de cobertura M3**. El YAML també supera `actionlint` 1.7.12.
Els informes locals de `reports/` estan exclosos de Git.

## Comprovar la primera execució a GitHub

Després de fer commit i push del workflow, obre el repositori a GitHub,
entra a **Actions → Proves EnerSight** i obre l'execució del commit pujat.
Comprova que els dos jobs acabin en verd i, si cal, descarrega els artifacts.
Una validació local del YAML no equival a aquesta execució dels runners.

En preparar aquest canvi encara no s'ha fet commit ni push i, per tant,
no s'afirma que la primera execució remota ja hagi passat. Tampoc s'executa
el notebook ni es valida el desplegament de Docker en aquest workflow.

Referència oficial de GitHub:
https://docs.github.com/en/actions/tutorials/build-and-test-code/python
