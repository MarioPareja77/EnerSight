# ⚡ EnerSight

**Sistema predictiu i de monitoratge del consum energètic d'edificis**

Projecte del grup **DataMakers** · Mòdul 06 — Projecte d'Intel·ligència Artificial i Big Data ·
Curs d'Especialització en IA i Big Data · Institut Obert de Catalunya (IOC) · Curs 2026–27

> **Estat:** versió `1.0.0` (TEA4, lliurament final del 16/12/2026). Etiqueta: `v1.0-tea4`.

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

### Ús d'eines d'intel·ligència artificial

Durant el desenvolupament hem fet servir l'assistent Claude (Anthropic) només com a eina de suport: per resoldre dubtes, proposar fragments de codi i revisar la redacció d'alguna documentació. Per això apareix com a col·laborador del repositori (és l'autor de 2 commits i coautor d'alguns altres).

El disseny del sistema (arquitectura, mòduls, contractes entre etapes, criteris de neteja, selecció de models i alertes), les decisions tècniques i la comprovació dels resultats són del grup DataMakers. Cada membre ha revisat, provat i integrat el codi del seu mòdul i n'assumeix l'autoria i la responsabilitat. Tot el codi, també el que es va fer amb l'ajuda de l'assistent, ha passat per les proves automàtiques, la integració contínua i la revisió creuada dels pull requests.

---

## Inici ràpid

### Amb Docker (recomanat, és l'entorn de la VM)

```bash
git clone https://github.com/MarioPareja77/EnerSight.git
cd EnerSight
./scripts/preparar_seguretat.sh <IP-VM>  # certificat HTTPS, usuari del tauler i clau de l'API (localhost amb NAT)
docker compose build
docker compose run --rm pipeline          # descarrega BDG2, entrena i genera les alertes (~27 min)
docker compose up -d                      # tauler https://<IP-VM>/ · API https://<IP-VM>/api/docs
./scripts/estat_servei.sh                 # monitoratge
```

Amb la VM a VirtualBox en xarxa NAT, es redirigeix el port 8443 de l'amfitrió al 443 de la VM i s'hi accedeix
des de l'amfitrió a `https://localhost:8443/` (tauler) i `https://localhost:8443/api/docs` (API). Després de
reconstruir les imatges, convé reiniciar el proxy (`docker compose restart proxy`). Detalls a
[`docs/manual_administracio.md`](docs/manual_administracio.md).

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
├── docker-compose.yml          Contenidors: pipeline, dashboard, api i proxy HTTPS (Nginx)
├── docker/nginx/               Configuració del proxy invers                (Mario)
├── scripts/                    Seguretat, monitoratge i prova de validació  (Mario, Arnau)
├── src/enersight/
│   ├── pipeline.py             Orquestrador M1→M5                         (Mario)
│   ├── comu/                   Configuració, logs, Parquet + SQLite (M2)   (Mario)
│   ├── ingesta/                BDG2, metadades, neteja, dades demo (M1)    (Mario)
│   ├── variables/              Meteo, calendari, features, validació, EDA  (Arnau)
│   ├── models/                 Partició, candidats, mètriques, selecció    (Ian)
│   ├── alertes/                Detecció i registre d'alertes (M5)          (Ainoa)
│   ├── dashboard/              Tauler Streamlit (M6)                       (Ainoa)
│   └── api/                    API REST FastAPI amb clau (RF14)             (Ian, Ainoa)
├── tests/                      Proves (pytest), una bateria per mòdul
├── notebooks/01_eda_arnau.ipynb
├── docs/                       Manuals, diccionari de dades, guies i AUTORIA.md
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
| **M4 · Models** | Entrenament i selecció | Línia base, Ridge, Random Forest, XGBoost i Prophet (10 edificis). Partició temporal, origen mòbil i selecció per validació. Mètriques ASHRAE G14: CV(RMSE), NMBE, RMSE, MAE, MAPE |
| **M5 · Alertes** | Desviacions | Residu en unitats de σ (per tipus de dia). Atenció: > 3σ durant ≥ 3 h; crítica: > 4σ durant ≥ 6 h |
| **M6 · Tauler** | Visualització | Real vs. predicció, alertes, sensibilitat ajustable en viu, comparació de models, deriva (MAPE mòbil), exportació CSV |
| **API REST** | Integració (RF14) | `/edificis`, `/prediccions`, `/alertes`, `/models/resum` amb clau d'API, darrere del proxy HTTPS |

---

## Resultats (mostra real de BDG2)

Prova: octubre–desembre de 2017 · 30 edificis · 526.320 registres horaris (98,1 % vàlids) · pipeline complet en 26,8 min (execució de referència del 09/12/2026 a la VM). Dues execucions completes del mateix dia donen resultats idèntics.

| Model | CV(RMSE) validació | CV(RMSE) prova | NMBE prova | MAPE prova | Edificis ASHRAE |
|---|---:|---:|---:|---:|---:|
| XGBoost | 15,6 % | 13,5 % | -2,4 % | 10,3 % | 80,0 % |
| Random Forest | 16,6 % | 15,6 % | -2,7 % | 10,9 % | 76,7 % |
| Regressió Ridge ★ | 14,5 % | 17,2 % | -2,6 % | 11,9 % | 80,0 % |
| Línia base estacional | 17,5 % | 20,6 % | -1,6 % | 12,2 % | 70,0 % |
| Prophet (10 edificis) | 17,4 % | 21,3 % | -7,3 % | 20,2 % | 40,0 % |

★ = model seleccionat · valors = mediana entre edificis

* Model seleccionat (per validació): **Regressió Ridge**. Edificis que compleixen ASHRAE G14 (CV(RMSE) ≤ 30 % i |NMBE| ≤ 10 %): **80,0 %** (objectiu: ≥ 70 %).
* Alertes al període de prova amb els llindars per defecte: **256** (112 crítiques).
* En mode demo es detecten **totes** les anomalies injectades, sense cap falsa alarma.

---

## Configuració

Tots els paràmetres són a `config.yaml`: mode (`demo`/`bdg2`), mostra, regles de neteja, font meteorològica,
període de prova, models candidats i llindars d'alerta. Variables d'entorn: `ENERSIGHT_MODE`, `ENERSIGHT_CONFIG`.

---

## Documentació

| Document | Contingut |
|---|---|
| [`docs/manual_administracio.md`](docs/manual_administracio.md) | Instal·lació, desplegament, seguretat, monitoratge, errors i manteniment |
| [`docs/manual_usuari.md`](docs/manual_usuari.md) | Ús del tauler |
| [`docs/guia_api.md`](docs/guia_api.md) | API REST |
| [`docs/guia_modelatge.md`](docs/guia_modelatge.md) | Modelatge, Prophet i deriva |
| [`docs/diccionari_dades.md`](docs/diccionari_dades.md) | Diccionari de dades |
| [`docs/proves_acceptacio.md`](docs/proves_acceptacio.md) | Proves d'acceptació i qüestionari d'usabilitat |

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
