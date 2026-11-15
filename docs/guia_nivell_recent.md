# Variables de nivell recent

Canvi previst per al 17/11/2026, preparat el 15/11/2026. Tasca 3.2.3,
coordinació prevista amb Ian per a la integració amb els models. No s'han
modificat els seus mòduls ni s'afirma haver executat la seva integració.

## Variables

`features.py` defineix `VARIABLES_HISTORIC` i afegeix dues columnes:

- `consum_hora_setmana_4s`: mediana dels consums exactament a t-7, t-14,
  t-21 i t-28 dies. Calcula la mediana dels valors disponibles i retorna NaN
  si no n'hi ha cap. La robustesa davant una setmana anòmala requereix prou
  referències: amb una sola setmana disponible encara no hi ha redundància.
- `consum_mitja_28d`: mitjana dels consums de la finestra **(t-35 dies,
  t-7 dies]**. Necessita almenys 168 observacions vàlides. No s'exigeix que
  els 28 dies estiguin complets, de manera que cal revisar la disponibilitat
  abans d'interpretar-la com a representativa de tot el període.

Els valors negatius, absents, no numèrics o infinits no s'utilitzen com a
historial. No es modifiquen les lectures originals; la validació del consum
objectiu continua detectant-ne els problemes.

`VARIABLES_MODEL = VARIABLES_BASE + VARIABLES_HISTORIC`: ara són **21
variables de model**. `consum_setmana_anterior` es conserva separadament
per a la línia base. No es canvien les columnes ni els criteris de les 19
variables base.

## Correspondència temporal

Els retards són de temps, no de nombre de files. La mitjana també es pot
calcular quan falta la lectura exactament set dies abans. Cada edifici es
tracta per separat, i es conserven les files i l'ordre final de la taula.
Cap de les dues variables utilitza consums posteriors a t-7 dies, tampoc
el consum actual. Això no canvia la limitació de meteorologia observada
de les altres variables, encara pendent per a un escenari de previsió real.

## Període inicial i validació

Amb una sèrie horària completa, la mediana comença al cap de 168 hores.
La mitjana apareix a les 335 hores: 168 observacions anteriors amb retard
de 168 hores. No s'omplen aquests buits amb dades futures ni amb zeros.

`validacio.py` exigeix les dues columnes i comprova:

- Cap valor històric negatiu, infinit o no numèric.
- Percentatge màxim de buits per edifici després del període inicial, separat per columna:
  menys del 5 % és OK, del 5 % a menys del 10 % és AVIS i el 10 % o més és ERROR.
- Si la taula és tan curta que no té files posteriors al període inicial,
  s'indica AVIS d'historial insuficient. Això no declara la taula preparada
  per entrenar. Ian haurà de gestionar les files inicials amb predictors
  absents en el seu procés de preparació.

La validació no pot demostrar l'origen temporal d'uns valors precomputats:
aquesta propietat es comprova amb les proves de construcció. L'edat de la
sèrie s'estima des del primer registre de cada edifici a la taula rebuda;
en validar fragments, cal interpretar aquest període inicial amb prudència.

## Comprovacions

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_variables.py tests/test_features.py tests/test_validacio.py -q
.\.venv\Scripts\python.exe -m pytest -q
```

Es comproven els límits exactes de les finestres, els buits inicials, la
separació entre edificis, les hores absents, la resistència de la mediana a
una setmana anòmala i la independència respecte de consums posteriors al
límit de set dies. Les proves utilitzen casos controlats, no resultats
inventats del model. No calen dependències noves.

Resultat verificat: **55 proves superades**.

La mostra EDA parcial de 52.632 lectures també s'ha reconstruït a
`data/processed/features_eda_nivell_recent.csv.gz`. El seu informe és a
`data/informes/nivell_recent/validacio_variables.md`. Continua tenint
variables meteorològiques absents i un edifici amb massa buits d'historial
després del període inicial: no és una taula completa per entrenar. La
validació per edifici evita que els altres dos n'amaguin la manca de dades.
