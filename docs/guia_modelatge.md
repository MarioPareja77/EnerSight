# Documentació del modelatge (M4)

Responsable: Ian Flores Fernández · TEA4

## 1. Partició temporal

| Conjunt | Període | Ús |
|---|---|---|
| Entrenament | gener–setembre de 2017 (menys les 8 darreres setmanes) | Ajustar els models |
| Validació | 8 darreres setmanes abans del 01/10/2017 | Triar el model i estimar la σ de les alertes |
| Prova | octubre–desembre de 2017 | Només per informar dels resultats finals |

Els hiperparàmetres de Random Forest es trien amb validació d'origen mòbil (3 plecs). La llavor és fixa (42).

## 2. Candidats

| Model | Paper | Observacions |
|---|---|---|
| Línia base estacional | Referència a superar | Repeteix el consum de la mateixa hora de la setmana anterior; no és candidata (falses alertes "eco", CC-05) |
| Regressió Ridge | Candidat | Ràpid i interpretable |
| Random Forest | Candidat | Profunditat triada per validació |
| XGBoost | Candidat | Millor resultat al conjunt de prova |
| Prophet | Avaluació complementària | Només 10 edificis per cost de càlcul (CC-04); no competeix a la selecció |

## 3. Criteri de selecció

Es tria el model amb la menor mediana de CV(RMSE) de **validació** entre els avaluats a tots els edificis
(desempat: rang interquartílic). El conjunt de prova no s'utilitza per triar, per evitar la fuga de dades.
Per això el model seleccionat és Ridge (14,5 % a validació), tot i que XGBoost és millor a la prova (13,5 %).
És una decisió conservadora i documentada; la comparació es revisa a l'apartat 3.7 de la memòria.

## 4. Resultats (execució de referència a la VM, 26/11/2026)

Vegeu la taula de resultats del `README.md` i `data/informes/resum_prova.csv`. Criteri ASHRAE Guideline 14 per a
dades horàries: CV(RMSE) ≤ 30 % i |NMBE| ≤ 10 %. Objectiu RNF01: ≥ 70 % d'edificis (assolit: 80 %).

## 5. Prophet (tancament del TEA4)

Prophet s'avalua en els 10 primers edificis (`models.prophet_max_edificis`). Els resultats confirmen la decisió
del TEA3: és entre 20 i 40 vegades més lent i té un error més alt (CV(RMSE) de prova del 21,3 % i només el 40 %
d'edificis dins d'ASHRAE). Es manté al codi com a alternativa documentada però no es recomana per a producció.

## 6. Seguiment de la deriva

`models/deriva.py` calcula el MAPE diari de cada edifici i la seva mitjana mòbil de 30 dies. S'avisa de reentrenar
quan el MAPE mòbil supera max(20 %, 1,5 × MAPE de validació). Paràmetres al bloc `deriva` de `config.yaml`.
L'avís es mostra a la pestanya *Models* del tauler i al camp `edificis_a_reentrenar` de `/api/models/resum`.

## 7. Com reentrenar

`docker compose run --rm pipeline python -m enersight.pipeline --etapa models` (després, `--etapa alertes`), o
el pipeline sencer si hi ha dades noves.
