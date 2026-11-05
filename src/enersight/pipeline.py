"""
EnerSight · Orquestrador del pipeline
=====================================
Responsable: Mario Pareja Nieto (tasca 3.1.2 · primera versió de l'orquestrador)

Versió actual: només l'etapa d'ingesta i neteja (descàrrega de BDG2 o generació
de dades sintètiques, selecció de la mostra, metadades, pseudonimització i regles
de neteja R1-R5). La resta d'etapes s'hi afegiran quan els mòduls corresponents
estiguin disponibles.

    python -m enersight.pipeline --etapa ingesta --mode bdg2
    python -m enersight.pipeline --mode demo      # dades sintètiques, sense Internet
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

from .comu.config import carregar_config
from .comu.emmagatzematge import desar_sql, escriure_taula
from .comu.registre import ResumExecucio, configurar_registre

log = logging.getLogger("enersight.pipeline")
ETAPES = ["ingesta"]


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


FUNCIONS = {"ingesta": etapa_ingesta}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pipeline d'EnerSight")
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
