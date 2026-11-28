# ⚡ EnerSight

**Sistema predictiu i de monitoratge del consum energètic d'edificis**

Projecte del grup **DataMakers** · Mòdul 06 — Projecte d'Intel·ligència Artificial i Big Data ·
Curs d'Especialització en IA i Big Data · Institut Obert de Catalunya (IOC) · Curs 2026–27

> **Estat:** versió `0.9.0` (TEA3, ≈ 90 %). La versió `1.0` es lliurarà al TEA4 (16/12/2026).

EnerSight prediu el consum elèctric horari d'edificis no residencials (escoles i oficines) a partir de l'històric
dels comptadors, del calendari i de la meteorologia. Després compara la predicció amb el consum real i genera
**alertes automàtiques** quan la desviació és significativa: una climatització encesa de nit, una avaria o un
canvi d'ús.

```
 BDG2 (comptadors)  ─┐
                     ├─► M1 Ingesta i neteja ─► M3 Variables ─► M4 Models ─► M5 Alertes ─► M6 Tauler
 NASA POWER (meteo) ─┘        (Parquet + SQLite, M2)                                     (Streamlit)
```

---

## Equip i repartiment del codi

| Membre | Rol | Codi del qual és responsable |
|---|---|---|
| **Mario Pareja Nieto** | Coordinació i enginyeria de dades | `comu/`, `ingesta/`, `pipeline.py`, Docker |
| **Arnau Guerra i González** | Variables, qualitat i proves | `variables/`, `tests/conftest.py`, CI |
| **Ian Flores Fernández** | Modelatge predictiu | `models/` |
| **Ainoa Piudo Cabello** | Alertes i tauler de control | `alertes/`, `dashboard/` |

El detall fitxer a fitxer és a [`docs/AUTORIA.md`](docs/AUTORIA.md). Cada fitxer porta el responsable a la capçalera.

---

## Inici ràpid

### Amb Docker (recomanat, és l'entorn de la VM)

```bash
git clone https://github.com/MarioPareja77/EnerSight.git
cd EnerSight
docker compose build
docker compose run --rm pipeline          # descarrega BDG2, entrena i genera les alertes (~14 min)
docker compose up -d dashboard            # tauler a http://localhost:8501
```

### En local (desenvolupament)

```bash
python3.11 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export PYTHONPATH=src                                      # PowerShell: $env:PYTHONPATH="src"

python -m enersight.pipeline --mode demo     # dades sintètiques, sense Internet (2–3 min)
python -m enersight.pipeline --mode bdg2     # dades reals de BDG2
streamlit run src/enersight/dashboard/app.py
pytest -q
```

### Execució per etapes

```bash
python -m enersight.pipeline --etapa ingesta     # M1/M2 · Mario
python -m enersight.pipeline --etapa variables   # M3    · Arnau (inclou validació i EDA)
python -m enersight.pipeline --etapa models      # M4    · Ian
python -m enersight.pipeline --etapa alertes     # M5    · Ainoa
```

---

## Estructura del repositori

```
EnerSight/
├── config.yaml                 Configuració única (sense secrets)
├── requirements.txt
├── docker/Dockerfile           Imatge única (usuari sense privilegis)
├── docker-compose.yml          Contenidors: pipeline (batch) i dashboard (port 8501)
├── src/enersight/
│   ├── pipeline.py             Orquestrador M1→M5                         (Mario)
│   ├── comu/                   Configuració, logs, Parquet + SQLite (M2)   (Mario)
│   ├── ingesta/                BDG2, metadades, neteja, dades demo (M1)    (Mario)
│   ├── variables/              Meteo, calendari, features, validació, EDA  (Arnau)
│   ├── models/                 Partició, candidats, mètriques, selecció    (Ian)
│   ├── alertes/                Detecció i registre d'alertes (M5)          (Ainoa)
│   ├── dashboard/              Tauler Streamlit (M6)                       (Ainoa)
│   └── api/                    API REST — esquelet, pendent del TEA4       (Ian, Ainoa)
├── tests/                      26 proves (pytest), una bateria per mòdul
├── notebooks/01_eda_arnau.ipynb
├── docs/AUTORIA.md
├── .github/workflows/proves.yml   Integració contínua
└── data/                       (no versionat) dades brutes, processades, models i informes
```

---

## Com funciona

| Mòdul | Què fa | Detalls |
|---|---|---|
| **M1 · Ingesta i neteja** | Descarrega BDG2, tria la mostra i neteja les sèries | 30 edificis educatius o d'oficines de 15 llocs, ≥ 90 % de dades vàlides. Regles: negatius, zeros sostinguts (≥ 24 h), pics aïllats, interpolació de buits ≤ 3 h. Identificadors pseudonimitzats (ED-001…) |
| **M2 · Emmagatzematge** | Model de dades | Sèries en Parquet; edificis, correspondència d'IDs i alertes en SQLite |
| **M3 · Variables** | Meteo i calendari | NASA POWER (amb cache) o BDG2 com a alternativa; festius per país; variables cícliques; graus-hora; nivell recent de consum. Validació automàtica que atura el pipeline si hi ha errors |
| **M4 · Models** | Entrenament i selecció | Línia base, Ridge, Random Forest, XGBoost (Prophet, al TEA4). Partició temporal, origen mòbil i selecció per validació. Mètriques ASHRAE G14: CV(RMSE), NMBE, RMSE, MAE, MAPE |
| **M5 · Alertes** | Desviacions | Residu en unitats de σ (per tipus de dia). Atenció: > 3σ durant ≥ 3 h; crítica: > 4σ durant ≥ 6 h |
| **M6 · Tauler** | Visualització | Real vs. predicció, alertes, sensibilitat ajustable en viu, comparació de models, exportació CSV |

---

## Resultats (versió 0.9, mostra real de BDG2)

Prova: octubre–desembre de 2017 · 30 edificis · 526.320 registres horaris (98,1 % vàlids) · pipeline complet en 26,6 min (execució de referència del 26/11/2026 a la VM).

| Model | CV(RMSE) validació | CV(RMSE) prova | NMBE prova | MAPE prova | Edificis ASHRAE |
|---|---:|---:|---:|---:|---:|
| XGBoost | 15,6 % | 13,5 % | -2,4 % | 10,3 % | 80,0 % |
| Random Forest | 16,6 % | 15,6 % | -2,7 % | 10,9 % | 76,7 % |
| Regressió Ridge ★ | 14,5 % | 17,2 % | -2,6 % | 11,9 % | 80,0 % |
| Línia base estacional | 17,5 % | 20,6 % | -1,6 % | 12,2 % | 70,0 % |
| Prophet (10 edificis, preliminar) | 17,4 % | 21,3 % | -7,3 % | 20,2 % | 40,0 % |

★ = model seleccionat · valors = mediana entre edificis

* Model seleccionat (per validació): **Regressió Ridge**. Edificis que compleixen ASHRAE G14 (CV(RMSE) ≤ 30 % i |NMBE| ≤ 10 %): **80,0 %** (objectiu: ≥ 70 %).
* Alertes al període de prova amb els llindars per defecte: **256** (112 crítiques).
* En mode demo es detecten **totes** les anomalies injectades, sense cap falsa alarma.

---

## Configuració

Tots els paràmetres són a `config.yaml`: mode (`demo`/`bdg2`), mostra, regles de neteja, font meteorològica,
període de prova, models candidats i llindars d'alerta. Variables d'entorn: `ENERSIGHT_MODE`, `ENERSIGHT_CONFIG`.

---

## Pendent per al TEA4 (≈ 10 %)

- [ ] Avaluació de Prophet en un subconjunt de 10 edificis (Ian)
- [ ] API REST de prediccions, RF14 (Ian, Ainoa) — esquelet a `src/enersight/api/app.py`
- [ ] Seguiment de la deriva del model amb el MAPE mòbil al tauler (Ainoa, Ian)
- [ ] Autenticació i HTTPS per al tauler amb un proxy invers (Mario)
- [ ] Prova d'acceptació amb el tutor i qüestionari d'usabilitat (tots)
- [ ] Manual d'administració (Mario), manual d'usuari (Ainoa), diccionari de dades (Arnau), documentació del modelatge (Ian)

---

## Flux de treball amb Git

1. Branca per membre: `feature/m1-ingesta`, `feature/m3-variables`, `feature/m4-models`, `feature/m6-tauler`.
2. *Pull request* cap a `main` amb revisió creuada (Mario ↔ Arnau, Ian ↔ Ainoa).
3. GitHub Actions executa les proves i el pipeline en mode demo; si fallen, no es fusiona.

---

## Fonts de dades i llicències

- **Building Data Genome Project 2** — Miller, C. et al. (2020). *Scientific Data*, 7, 368. https://doi.org/10.1038/s41597-020-00712-x (dades obertes; vegeu la llicència al [repositori de BDG2](https://github.com/buds-lab/building-data-genome-project-2)).
- **NASA POWER** — NASA Langley Research Center, POWER Project. https://power.larc.nasa.gov
- Programari lliure: Python, pandas, scikit-learn, XGBoost, Prophet, Streamlit, Plotly i Docker.

Projecte acadèmic sense ús comercial. No es tracten dades personals: els identificadors dels edificis estan
pseudonimitzats (RGPD, privadesa des del disseny).
