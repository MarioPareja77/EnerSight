# Autoria del codi i repartiment per membre

Aquest document deixa clar **qui és responsable de cada fitxer** del repositori.
Cada fitxer porta també el responsable a la capçalera. El repartiment segueix
les àrees fixades al TEA1 i a la Taula 1 de la memòria tècnica, i les tasques
del Gantt del TEA2.

| Membre | Àrea | Tasques del Gantt |
|---|---|---|
| **Mario Pareja Nieto** | Coordinació i enginyeria de dades (M1, M2, desplegament) | 3.1.1, 3.1.2, 3.1.3, 3.5 |
| **Arnau Guerra i González** | Variables, meteorologia, EDA, qualitat i proves (M3) | 3.2.1, 3.2.2, 3.2.3, 3.2.4, 4.1 |
| **Ian Flores Fernández** | Modelatge predictiu (M4, M5-predicció) | 3.3.1, 3.3.2, 3.3.3, 4.2 |
| **Ainoa Piudo Cabello** | Alertes i tauler de control (M5-alertes, M6) | 2.3, 3.4.1, 3.4.2, 4.3 |

## Fitxers per membre

### Mario Pareja Nieto
| Fitxer | Contingut |
|---|---|
| `config.yaml` (estructura i blocs M1) | Configuració única del projecte |
| `src/enersight/comu/config.py` | Càrrega de la configuració i rutes |
| `src/enersight/comu/registre.py` | Logging i resum d'execució (RF13) |
| `src/enersight/comu/emmagatzematge.py` | Model de dades Parquet + SQLite (M2) |
| `src/enersight/ingesta/bdg2.py` | Descàrrega BDG2, selecció de la mostra, format llarg (RF01) |
| `src/enersight/ingesta/metadades.py` | Metadades i pseudonimització (RNF05) |
| `src/enersight/ingesta/neteja.py` | Regles de neteja R1–R5 (RF03) |
| `src/enersight/ingesta/demo.py` | Dades sintètiques amb format BDG2 |
| `src/enersight/pipeline.py` | Orquestrador del pipeline (RNF03) |
| `docker/Dockerfile`, `docker-compose.yml`, `.dockerignore` | Desplegament a la VM (tasca 3.5) |
| `requirements.txt`, `.gitignore` | Entorn |
| `tests/test_ingesta.py` | Proves de M1 |

### Arnau Guerra i González
| Fitxer | Contingut |
|---|---|
| `src/enersight/variables/meteo.py` | NASA POWER, cache i alternativa BDG2 (RF02) |
| `src/enersight/variables/calendari.py` | Variables temporals i festius (RF04) |
| `src/enersight/variables/features.py` | Taula de variables per als models |
| `src/enersight/variables/validacio.py` | Informe de qualitat de variables (OE2) |
| `src/enersight/variables/eda.py`, `notebooks/01_eda_arnau.ipynb` | Anàlisi exploratòria |
| `tests/conftest.py`, `tests/test_variables.py`, `pytest.ini` | Proves del pipeline (tasca 4.1) |
| `.github/workflows/proves.yml` | Integració contínua |

### Ian Flores Fernández
| Fitxer | Contingut |
|---|---|
| `src/enersight/models/preparacio.py` | Partició temporal i origen mòbil |
| `src/enersight/models/candidats.py` | Línia base, Ridge, Random Forest, XGBoost, Prophet (RF05) |
| `src/enersight/models/metriques.py` | RMSE, MAE, MAPE, CV(RMSE), NMBE (RF06) |
| `src/enersight/models/entrenament.py` | Entrenament en paral·lel i selecció del model |
| `src/enersight/models/prediccio.py` | Predicció i contracte amb el tauler (RF07) |
| `tests/test_models.py` | Proves de M4 i prova d'integració 4.2 |

### Ainoa Piudo Cabello
| Fitxer | Contingut |
|---|---|
| `src/enersight/alertes/deteccio.py` | σ per tipus de dia i detecció d'episodis (RF08, RF09) |
| `src/enersight/alertes/registre_alertes.py` | Persistència SQLite i exportació CSV (RF12) |
| `src/enersight/dashboard/app.py` | Aplicació Streamlit (RF10, RF11) |
| `src/enersight/dashboard/dades.py` | Capa de dades del tauler |
| `src/enersight/dashboard/grafics.py` | Gràfics Plotly |
| `tests/test_alertes.py` | Proves d'alertes i del tauler (tasca 4.3) |

### Compartit (pendent del TEA4)
| Fitxer | Responsables |
|---|---|
| `src/enersight/api/app.py` | Ian i Ainoa: API REST (RF14), només l'esquelet |
| `README.md` | Mario (estructura) i tothom (el seu apartat) |

## Flux de treball amb Git

1. Cada membre treballa en la seva branca: `feature/m1-ingesta` (Mario),
   `feature/m3-variables` (Arnau), `feature/m4-models` (Ian) i
   `feature/m6-tauler` (Ainoa).
2. Els canvis s'integren a `main` amb un *pull request* que ha de revisar un
   altre membre (revisió creuada: Mario ↔ Arnau, Ian ↔ Ainoa).
3. Les proves (`pytest`) s'han de superar abans de fusionar; GitHub Actions les
   executa automàticament.
4. Cada membre fa els *commits* dels seus fitxers des del seu compte de GitHub,
   perquè l'historial reflecteixi l'autoria real.
