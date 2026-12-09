# Proves i integració contínua (TEA4 · 09/12/2026)

Responsable: Arnau Guerra i González. El workflow iniciat al TEA3
(`.github/workflows/proves.yml`, tasca 4.1) s'amplia al TEA4 per incloure
la cobertura de l'API REST i de la deriva, després d'integrar els mòduls de
`main`. Es mantenen la matriu Ubuntu/Windows, Python 3.11 i els artifacts.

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

Abans de les proves s'importen explícitament FastAPI, HTTPX i TestClient.
Si manca una dependència HTTP, el job falla en aquest pas en lloc d'ometre
silenciosament les proves de l'aplicació que utilitzen `importorskip`.

La comanda executa tota la bateria disponible i mesura cobertura, incloses
branques, de `enersight.variables`, `enersight.api` i
`enersight.models.deriva`. Si una prova falla o la cobertura conjunta dels
tres àmbits és inferior al 60 %, el job falla. És un llindar conjunt, no un
mínim del 60 % per mòdul; tampoc certifica la cobertura dels altres mòduls.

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
- Aturada de l'orquestrador davant variables amb errors, sense executar
  models ni alertes ni publicar una nova taula de variables.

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
.\.venv\Scripts\python.exe -c "import fastapi, httpx; from fastapi.testclient import TestClient"
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/junit.xml --cov=enersight.variables --cov=enersight.api --cov=enersight.models.deriva --cov-branch --cov-report=term-missing --cov-report=xml:reports/coverage.xml --cov-fail-under=60
```

Resultat històric del TEA3 en Windows/Python 3.11.5: **58 proves superades**,
**86,81 % de cobertura M3** i validació amb `actionlint` 1.7.12. Aquestes
xifres no són el resultat de la bateria ampliada del TEA4.
Els informes locals de `reports/` estan exclosos de Git.

Verificació del TEA4 el 09/12/2026 en Windows/Python 3.11.5 amb la comanda
anterior: **112 proves superades, cap omesa i cobertura conjunta del
89,44 %**. Es generen `reports/junit.xml` i `reports/coverage.xml`.
Les proves HTTP s'han executat amb TestClient; hi ha un avís de
deprecació de Starlette sobre l'ús d'HTTPX, sense fallades.
S'han instal·lat al `.venv` les dependències HTTP declarades al projecte,
respectant `opentelemetry-api<1.46`. El YAML s'ha comprovat estructuralment;
no s'ha tornat a executar `actionlint` en aquesta revisió.

## Comprovar la primera execució a GitHub

Després de fer commit i push del workflow, obre el repositori a GitHub,
entra a **Actions → Proves EnerSight** i obre l'execució del commit pujat.
Comprova que els dos jobs acabin en verd i, si cal, descarrega els artifacts.
Una validació local del YAML no equival a aquesta execució dels runners.

La comprovació dels runners remots queda pendent del push d'aquest canvi;
no s'afirma que la seva execució ja hagi passat. Tampoc s'executa
el notebook ni es valida el desplegament de Docker en aquest workflow.

Referència oficial de GitHub:
https://docs.github.com/en/actions/tutorials/build-and-test-code/python
