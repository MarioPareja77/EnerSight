"""
EnerSight · Orquestrador del pipeline (M1 → M5)
===============================================
Responsable: Mario Pareja Nieto (tasca 3.1.3 · automatització del pipeline · RNF03)

Executa tot el flux amb una sola ordre (requisit RNF03):

    python -m enersight.pipeline                  # totes les etapes
    python -m enersight.pipeline --etapa models   # només una etapa
    python -m enersight.pipeline --mode demo      # dades sintètiques, sense Internet

Etapes i responsables:
    ingesta    M1/M2  Mario  — descàrrega BDG2, mostra, metadades, neteja
    variables  M3     Arnau  — meteorologia, calendari, features, validació i EDA
    models     M4     Ian    — entrenament, comparació i selecció
    alertes    M5     Ainoa  — σ de validació, detecció i registre d'alertes

Cada etapa llegeix les sortides de l'anterior des de data/processed (Parquet),
de manera que es poden executar per separat i substituir de manera independent.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

from .comu.config import carregar_config
from .comu.emmagatzematge import desar_sql, escriure_taula, llegir_sql, llegir_taula
from .comu.registre import ResumExecucio, configurar_registre

log = logging.getLogger("enersight.pipeline")
ETAPES = ["ingesta", "variables", "models", "alertes"]


# ----------------------------------------------------------------------------
# Etapa 1 · Ingesta i neteja (Mario)
# ----------------------------------------------------------------------------
def etapa_ingesta(cfg, info: dict) -> None:
    from .ingesta.bdg2 import ample_a_llarg, carregar_mostra_bdg2, descarregar_bdg2
    from .ingesta.demo import generar_demo
    from .ingesta.metadades import aplicar_mapa, normalitzar_metadades, pseudonimitzar
    from .ingesta.neteja import netejar_lectures

    proc = cfg.ruta("dades_processades")
    if cfg.mode == "demo":
        ample, meta, meteo_bdg2 = generar_demo(cfg["demo"]["llocs"], cfg["demo"]["edificis_per_lloc"], cfg.llavor)
        lectures = ample_a_llarg(ample)
        meta["completitud"] = None
    else:
        rutes = descarregar_bdg2(cfg["bdg2"], cfg.ruta("dades_brutes"))
        lectures, meta, meteo_bdg2 = carregar_mostra_bdg2(rutes, cfg["bdg2"]["mostra"])

    mapa = pseudonimitzar(meta["building_id"].tolist())
    buildings = normalitzar_metadades(meta, mapa)
    lectures = aplicar_mapa(lectures, mapa)
    netes, informe = netejar_lectures(lectures, cfg["neteja"])
    buildings["completitud"] = buildings["building_id"].map(informe.set_index("building_id")["completitud_final"])

    desar_sql(mapa, "map_ids", cfg.ruta("sqlite"))
    desar_sql(buildings, "buildings", cfg.ruta("sqlite"))
    escriure_taula(netes, proc / "readings.parquet")
    escriure_taula(meteo_bdg2, proc / "weather_bdg2.parquet")
    informe.to_csv(cfg.ruta("informes") / "informe_neteja.csv", index=False)
    info.update(edificis=len(buildings), files=len(netes),
                pct_valids=round(100 * (netes["qualitat"] != "descartat").mean(), 2))


# ----------------------------------------------------------------------------
# Etapa 2 · Variables, validació i EDA (Arnau)
# ----------------------------------------------------------------------------
def etapa_variables(cfg, info: dict) -> None:
    from .variables.eda import generar_eda
    from .variables.features import construir_features
    from .variables.meteo import obtenir_meteo
    from .variables.validacio import desar_informe, validar_features

    proc = cfg.ruta("dades_processades")
    buildings = llegir_sql("SELECT * FROM buildings", cfg.ruta("sqlite"))
    lectures = llegir_taula(proc / "readings.parquet")
    meteo_bdg2 = llegir_taula(proc / "weather_bdg2.parquet")

    cfg_meteo = dict(cfg["meteo"])
    if cfg.mode == "demo":
        cfg_meteo["font"] = "bdg2"  # en mode demo no es consulta cap API externa
    meteo = obtenir_meteo(buildings, meteo_bdg2, cfg_meteo, cfg.ruta("dades_brutes") / "nasa_power")
    escriure_taula(meteo, proc / "weather.parquet")

    features = construir_features(lectures, buildings, meteo)
    resultats = validar_features(features)
    if not desar_informe(resultats, cfg.ruta("informes")):
        raise RuntimeError("La validació de variables té errors: vegeu data/informes/validacio_variables.md")
    escriure_taula(features, proc / "features.parquet")
    generar_eda(features, cfg.ruta("informes") / "eda")
    info.update(files=len(features), font_meteo=sorted(meteo["font"].unique().tolist()))


# ----------------------------------------------------------------------------
# Etapa 3 · Models (Ian)
# ----------------------------------------------------------------------------
def etapa_models(cfg, info: dict) -> None:
    from .models.entrenament import entrenar_tots
    from .models.prediccio import validar_contracte

    proc = cfg.ruta("dades_processades")
    features = llegir_taula(proc / "features.parquet")
    _, prediccions, seleccionat = entrenar_tots(
        features, cfg["models"], cfg.llavor, cfg.ruta("models"), cfg.ruta("informes"))
    validar_contracte(prediccions)
    escriure_taula(prediccions, proc / "predictions.parquet")
    info.update(model_seleccionat=seleccionat, prediccions=len(prediccions))


# ----------------------------------------------------------------------------
# Etapa 4 · Alertes (Ainoa)
# ----------------------------------------------------------------------------
def etapa_alertes(cfg, info: dict) -> None:
    import json

    from .alertes.deteccio import detectar_alertes, estimar_sigma
    from .alertes.registre_alertes import desar_alertes, exportar_csv, resum_alertes

    proc, inf = cfg.ruta("dades_processades"), cfg.ruta("informes")
    model = json.loads((inf / "seleccio_model.json").read_text(encoding="utf-8"))["model_seleccionat"]
    pred = llegir_taula(proc / "predictions.parquet")
    pred = pred[pred["model"] == model]
    sigma = estimar_sigma(pred[pred["conjunt"] == "validacio"])
    escriure_taula(sigma, proc / "sigma.parquet")

    a = cfg["alertes"]
    alertes = detectar_alertes(pred[pred["conjunt"] == "prova"], sigma,
                               a["k_atencio"], a["durada_atencio"], a["k_critica"], a["durada_critica"])
    desar_alertes(alertes, cfg.ruta("sqlite"), model)
    exportar_csv(alertes, inf / "alertes.csv")
    resum_alertes(alertes).to_csv(inf / "resum_alertes.csv", index=False)
    info.update(alertes=len(alertes), critiques=int((alertes["gravetat"] == "critica").sum()))


FUNCIONS = {"ingesta": etapa_ingesta, "variables": etapa_variables, "models": etapa_models, "alertes": etapa_alertes}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pipeline d'EnerSight (M1–M5)")
    parser.add_argument("--etapa", choices=[*ETAPES, "tot"], default="tot")
    parser.add_argument("--mode", choices=["demo", "bdg2"], help="sobreescriu el mode de config.yaml")
    parser.add_argument("--config", help="ruta alternativa a config.yaml")
    args = parser.parse_args(argv)
    if args.mode:
        os.environ["ENERSIGHT_MODE"] = args.mode

    cfg = carregar_config(args.config)
    fitxer_log = configurar_registre(cfg.ruta("logs"))
    log.info("EnerSight %s · mode=%s · log=%s", cfg.get("versio"), cfg.mode, fitxer_log.name)

    resum = ResumExecucio()
    try:
        for nom in (ETAPES if args.etapa == "tot" else [args.etapa]):
            with resum.etapa(nom) as info:
                FUNCIONS[nom](cfg, info)
    except Exception:
        log.exception("El pipeline s'ha aturat amb errors")
        return 1
    finally:
        resum.desar(cfg.ruta("logs") / "darrera_execucio.json")
    log.info("Pipeline completat correctament")
    return 0


if __name__ == "__main__":
    sys.exit(main())
