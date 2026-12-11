# Evidències de l'execució de referència (v1.0-tea4)

Aquesta carpeta conserva el que explica els resultats que citen els documents
del TEA4 (A, B, C i presentació): el **80,0 % d'edificis dins d'ASHRAE G14** i
les **256 alertes (112 crítiques)** del període de prova.

| Element | On és | Què demostra |
|---|---|---|
| Commit i entorn | `entorn.txt`, `dependencies_contenidor.txt` | Versió exacta del codi (`2424c274dc1882fa27c976720324c82f37c6fce2`, etiqueta `v1.0-tea4`), sistema i dependències del contenidor |
| Configuració | `config.yaml` | Mostra, llavor, període de prova i llindars d'alerta utilitzats |
| Dades d'entrada | `dades_entrada.sha256` | Empremta SHA-256 i mida dels fitxers de BDG2 i de la memòria cau de NASA POWER (les dades no es copien: són públiques i grans) |
| Execució | `execucio/darrera_execucio.json`, `execucio/pipeline_*.log` | Durada, recomptes i estat de cada etapa |
| Informes | `informes/` | Selecció del model, mètriques per edifici, resum de prova i alertes |

## Com s'obtenen les xifres

- **80,0 %**: `informes/seleccio_model.json`, camp
  `pct_edificis_compleixen_ashrae_prova`. Correspon a 24 dels 30 edificis amb
  el model seleccionat (Ridge) que compleixen alhora CV(RMSE) ≤ 30 % i
  |NMBE| ≤ 10 % al conjunt de prova (octubre–desembre de 2017). El detall per
  edifici és a `informes/metriques_per_edifici.csv`.
- **256 alertes (112 crítiques)**: `informes/alertes.csv` (una fila per
  alerta, columna de gravetat) amb els llindars per defecte de `config.yaml`
  (atenció > 3σ durant ≥ 3 h; crítica > 4σ durant ≥ 6 h).

## Com es reprodueix

```bash
git checkout v1.0-tea4
docker compose build
docker compose run --rm pipeline          # mode bdg2, ≈ 27 min
sha256sum -c <(awk '!/^#/ {print $1"  "$3}' evidencies/v1.0-tea4/dades_entrada.sha256)
```

Les execucions del 09/12/2026 i del 10/12/2026 a la mateixa VM donen resultats
idèntics (mateix model, mateixes mètriques, 450.421 prediccions i 256 alertes).

Els fitxers es generen amb `scripts/desar_evidencies.sh` a partir de la
carpeta de l'execució de referència.
