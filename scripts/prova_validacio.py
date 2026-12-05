"""Prova d'injecció d'errors de validació (TEA4 · PA-03).

Responsable: Arnau Guerra i González. Adaptat del paquet TEA4 del grup.
Només llegeix dades i treballa amb còpies en memòria; no desa informes ni
executa el pipeline. Comprova el validador, no la seva integració al pipeline.

VM, després d'incorporar scripts/ a la imatge de Docker:
    docker compose run --rm pipeline python scripts/prova_validacio.py
Local, amb dades sintètiques explícites:
    .venv/Scripts/python.exe scripts/prova_validacio.py --demo
Local, amb un fitxer concret:
    .venv/Scripts/python.exe scripts/prova_validacio.py --fitxer dades.csv.gz

Codis de sortida: 0 = prova superada; 1 = dades originals incorrectes o
error injectat no detectat; 2 = problema de lectura o d'arguments.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from enersight.comu.config import carregar_config  # noqa: E402
from enersight.comu.emmagatzematge import llegir_taula  # noqa: E402
from enersight.variables.features import construir_features  # noqa: E402
from enersight.variables.validacio import validar_features  # noqa: E402


def features_demo() -> pd.DataFrame:
    """Mostra sintètica determinista, sense fitxers ni connexions externes."""
    dates = pd.date_range("2016-01-01", periods=400, freq="h")
    lectures = pd.DataFrame({
        "building_id": "ED-001", "timestamp": dates, "consum_kwh": 100.0,
    })
    edificis = pd.DataFrame({
        "building_id": ["ED-001"], "site_id": ["demo"], "pais": ["US"],
        "superficie_m2": [1000.0], "us_principal": ["Office"],
    })
    meteo = pd.DataFrame({
        "site_id": "demo", "timestamp": dates, "temperatura": 20.0,
        "humitat": 50.0, "radiacio": 0.0, "precipitacio": 0.0, "font": "demo",
    })
    return construir_features(lectures, edificis, meteo)


def carregar_features(fitxer: Path | None) -> pd.DataFrame:
    """Un fitxer explícit es llegeix segons l'extensió, sense alterar-lo."""
    if fitxer is None:
        cfg = carregar_config(crear_directoris=False)
        return llegir_taula(cfg.ruta("dades_processades") / "features.parquet")
    if fitxer.suffix.lower() == ".parquet":
        return pd.read_parquet(fitxer)
    if fitxer.name.lower().endswith((".csv", ".csv.gz")):
        return pd.read_csv(fitxer)
    raise ValueError("El fitxer ha de ser Parquet, CSV o CSV.gz")


def resum(titol: str, resultats: list[dict]) -> int:
    errors = [r for r in resultats if r["estat"] == "ERROR"]
    avisos = [r for r in resultats if r["estat"] == "AVIS"]
    print(f"\n=== {titol}: {len(errors)} error(s), {len(avisos)} avís(os) ===")
    for resultat in errors + avisos:
        print(f"  {resultat['estat']}: {resultat['comprovacio']}: {resultat['detall']}")
    if not errors:
        print("  Cap ERROR del validador en aquesta entrada.")
    return len(errors)


def provar_validacio(features: pd.DataFrame) -> int:
    """Requereix una entrada sense ERROR i verifica cada injecció per separat."""
    print(f"Variables carregades: {len(features):,} files")
    if resum("1. Dades originals", validar_features(features)):
        print("\nNO SUPERADA: cal resoldre els errors originals abans de la injecció.")
        return 1

    temperatura = features.copy(deep=True)
    n_temperatures = min(5, len(temperatura))
    temperatura.iloc[:n_temperatures, temperatura.columns.get_loc("temperatura")] = 85.0
    resultats = validar_features(temperatura)
    resum(f"2. Temperatura de 85 C injectada en {n_temperatures} files", resultats)
    detecta_temperatura = any(
        r["estat"] == "ERROR" and r["comprovacio"].startswith("Rang de 'temperatura' ")
        for r in resultats
    )

    n_duplicats = min(3, len(features))
    duplicades = pd.concat([features, features.iloc[:n_duplicats]], ignore_index=True)
    resultats = validar_features(duplicades)
    resum(f"3. Injecció de {n_duplicats} duplicats (edifici, hora)", resultats)
    detecta_duplicats = any(
        r["estat"] == "ERROR" and r["comprovacio"] == "Duplicats (edifici, hora)"
        for r in resultats
    )

    superada = detecta_temperatura and detecta_duplicats
    print(f"\nTemperatura fora de rang detectada: {'SI' if detecta_temperatura else 'NO'}")
    print(f"Duplicats detectats: {'SI' if detecta_duplicats else 'NO'}")
    print("Resultat:", "SUPERADA" if superada else "NO SUPERADA")
    print("No s'han modificat les dades ni s'ha executat el pipeline.")
    return 0 if superada else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    origen = parser.add_mutually_exclusive_group()
    origen.add_argument("--fitxer", type=Path, help="Taula de variables Parquet, CSV o CSV.gz")
    origen.add_argument("--demo", action="store_true", help="Usa només dades sintètiques en memòria")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            print("MODE DEMO: dades SINTETIQUES; no valida les dades finals de la VM.")
            features = features_demo()
        else:
            print(f"Origen: {args.fitxer if args.fitxer else 'features de la configuració del projecte'}")
            features = carregar_features(args.fitxer)
    except (OSError, ValueError, ImportError) as exc:
        print(f"ERROR de lectura: {exc}", file=sys.stderr)
        print("Indiqueu --fitxer amb dades disponibles o --demo per a una prova sintètica.", file=sys.stderr)
        return 2
    return provar_validacio(features)


if __name__ == "__main__":
    raise SystemExit(main())
