"""Validació de variables i informes JSON/Markdown (tasca 3.2.4, OE2).

Adaptat del prototip del grup, incloent el període inicial del nivell recent.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .features import VARIABLES_BASE, VARIABLES_HISTORIC
from .meteo import RANGS_FISICS

RANGS = {
    **RANGS_FISICS, "hora": (0, 23), "dia_setmana": (0, 6), "mes": (1, 12),
    "cap_setmana": (0, 1), "festiu": (0, 1), "laborable": (0, 1),
}


def validar_features(df: pd.DataFrame) -> list[dict]:
    """Retorna OK, AVIS o ERROR; no modifica ni imputa la taula rebuda.

    Els salts s'avaluen amb les dates ordenades. L'absència del retard de la
    primera setmana és esperada i no es tracta com un buit de VARIABLES_BASE.
    """
    resultats = []

    def afegir(nom, estat, detall):
        resultats.append({"comprovacio": nom, "estat": estat, "detall": detall})

    requerides = {"building_id", "site_id", "timestamp", "consum_kwh", *VARIABLES_BASE, *VARIABLES_HISTORIC}
    falten = sorted(requerides - set(df.columns))
    if falten or df.empty:
        afegir("Estructura de la taula", "ERROR", f"Columnes absents: {falten}; files: {len(df)}")
        return resultats
    afegir("Estructura de la taula", "OK", f"{len(df)} files; variables base disponibles")
    claus_absents = int(df[["building_id", "site_id", "timestamp"]].isna().any(axis=1).sum())
    afegir("Claus absents", "ERROR" if claus_absents else "OK", f"{claus_absents} files afectades")
    dup = int(df.duplicated(["building_id", "timestamp"]).sum())
    afegir("Duplicats (edifici, hora)", "ERROR" if dup else "OK", f"{dup} duplicats")
    try:
        ts = pd.to_datetime(df["timestamp"], errors="coerce")
    except (ValueError, TypeError):
        afegir("Marques temporals", "ERROR", "Format o zones horàries incompatibles")
        return resultats
    invalides = int(ts.isna().sum())
    afegir("Marques temporals", "ERROR" if invalides else "OK", f"{invalides} dates absents o no vàlides")
    index_temporal = pd.DataFrame({"building_id": df["building_id"], "timestamp": ts}).dropna()
    index_temporal = index_temporal.drop_duplicates().sort_values(["building_id", "timestamp"])
    salts = index_temporal.groupby("building_id")["timestamp"].diff().dropna().ne(pd.Timedelta(hours=1))
    afegir("Continuïtat horària", "ERROR" if salts.any() else "OK", f"{int(salts.sum())} intervals diferents d'una hora")
    fora_hora = ts.notna() & ts.ne(ts.dt.floor("h"))
    afegir("Registres a hora exacta", "ERROR" if fora_hora.any() else "OK", f"{int(fora_hora.sum())} registres fora d'hora")

    numeriques = df[VARIABLES_BASE].apply(pd.to_numeric, errors="coerce")
    numeriques = numeriques.replace([np.inf, -np.inf], np.nan)
    buits = numeriques.isna().mean()
    pitjor = str(buits.idxmax())
    maxim = float(buits.max())
    estat = "OK" if maxim == 0 else ("AVIS" if maxim < 0.01 else "ERROR")
    afegir("Buits a les variables del model", estat, f"Màxim {100 * maxim:.2f} % a {pitjor}; inclou no numèrics i infinits")
    # No es penalitzen els buits esperats abans de disposar d'historial.
    inici = ts.groupby(df["building_id"]).transform("min")
    estat_historic = "OK"
    detalls = []
    for columna, hores_inicials in zip(VARIABLES_HISTORIC, [168, 335]):
        valors = pd.to_numeric(df[columna], errors="coerce")
        invalids = df[columna].notna() & (valors.isna() | ~np.isfinite(valors) | valors.lt(0))
        elegibles = ts.notna() & (ts - inici >= pd.Timedelta(hours=hores_inicials))
        taxes = valors[elegibles].isna().groupby(df.loc[elegibles, "building_id"]).mean()
        fraccio = float(taxes.max()) if not taxes.empty else None
        if invalids.any() or (fraccio is not None and fraccio >= 0.10):
            estat_columna = "ERROR"
        elif fraccio is None or fraccio >= 0.05:
            estat_columna = "AVIS"
        else:
            estat_columna = "OK"
        if {"OK": 0, "AVIS": 1, "ERROR": 2}[estat_columna] > {"OK": 0, "AVIS": 1, "ERROR": 2}[estat_historic]:
            estat_historic = estat_columna
        percentatge = "sense files posteriors al període inicial" if fraccio is None else f"màxim {100 * fraccio:.2f} % absents per edifici després del període inicial"
        detalls.append(f"{columna}: {percentatge}, {int(invalids.sum())} invàlids")
    afegir("Buits a les variables de nivell recent", estat_historic, "; ".join(detalls))
    for columna, (minim, maxim) in RANGS.items():
        s = pd.to_numeric(df[columna], errors="coerce")
        fora = s.notna() & ~s.between(minim, maxim)
        if columna in {"hora", "dia_setmana", "mes", "cap_setmana", "festiu", "laborable"}:
            fora |= s.notna() & s.mod(1).ne(0)
        afegir(f"Rang de '{columna}' [{minim}, {maxim}]", "ERROR" if fora.any() else "OK", f"{int(fora.sum())} valors fora de rang o no enters")
    consum = pd.to_numeric(df["consum_kwh"], errors="coerce")
    invalid_consum = consum.notna() & ((consum < 0) | ~np.isfinite(consum))
    estat_consum = "ERROR" if invalid_consum.any() else ("AVIS" if consum.isna().any() else "OK")
    afegir("Consum objectiu", estat_consum, f"{int(invalid_consum.sum())} invàlids i {int(consum.isna().sum())} absents; cal filtrar objectius absents abans d'entrenar")
    esperat = ((numeriques["cap_setmana"] == 0) & (numeriques["festiu"] == 0)).astype(int)
    coherencia = numeriques["laborable"].eq(esperat)
    afegir("Coherència laborable/festiu", "OK" if coherencia.all() else "ERROR", f"{int((~coherencia).sum())} incoherències")
    coherencia_dates = (
        numeriques["hora"].eq(ts.dt.hour)
        & numeriques["dia_setmana"].eq(ts.dt.dayofweek)
        & numeriques["mes"].eq(ts.dt.month)
        & numeriques["cap_setmana"].eq((ts.dt.dayofweek >= 5).astype(int))
    )
    afegir("Calendari respecte de timestamp", "OK" if coherencia_dates.all() else "ERROR", f"{int((~coherencia_dates).sum())} incoherències; això no certifica l'alineació entre fonts")
    for nom in ["hora", "dow", "doy"]:
        norma = numeriques[f"{nom}_sin"] ** 2 + numeriques[f"{nom}_cos"] ** 2
        errors = ~np.isclose(norma, 1, atol=1e-6)
        afegir(f"Codificació cíclica {nom}", "ERROR" if errors.any() else "OK", f"{int(errors.sum())} parelles sin/cos invàlides")
    font = df["font"].fillna("").astype(str) if "font" in df else pd.Series("", index=df.index)
    suposicions = int(font.str.contains("latitud_estimada|precipitacio_assumida", regex=True).sum())
    afegir("Suposicions meteorològiques", "AVIS" if suposicions else "OK", f"{suposicions} files amb latitud estimada o precipitació assumida; revisar-ne l'impacte")
    return resultats


def desar_informe(resultats: list[dict], dir_informes: Path) -> bool:
    """Desa l'informe i retorna False si és buit o conté algun ERROR."""
    if not resultats:
        resultats = [{"comprovacio": "Informe", "estat": "ERROR", "detall": "No s'ha executat cap comprovació"}]
    dir_informes = Path(dir_informes)
    dir_informes.mkdir(parents=True, exist_ok=True)
    (dir_informes / "validacio_variables.json").write_text(json.dumps(resultats, indent=2, ensure_ascii=False), encoding="utf-8")
    def cella(valor):
        return str(valor).replace("|", "\\|").replace("\n", " ")
    linies = ["# Informe de validació de variables (M3)", "", "| Comprovació | Estat | Detall |", "|---|---|---|"]
    linies += ["| " + " | ".join(cella(r[k]) for k in ["comprovacio", "estat", "detall"]) + " |" for r in resultats]
    (dir_informes / "validacio_variables.md").write_text("\n".join(linies) + "\n", encoding="utf-8")
    return not any(r["estat"] == "ERROR" for r in resultats)


def main() -> None:
    parser = argparse.ArgumentParser(description="Valida una taula features CSV/CSV.gz o Parquet")
    parser.add_argument("fitxer", type=Path)
    parser.add_argument("--sortida", type=Path, default=Path("data/informes"))
    args = parser.parse_args()
    df = pd.read_parquet(args.fitxer) if args.fitxer.suffix == ".parquet" else pd.read_csv(args.fitxer)
    resultats = validar_features(df)
    correcte = desar_informe(resultats, args.sortida)
    for resultat in resultats:
        print(f"{resultat['estat']}: {resultat['comprovacio']} — {resultat['detall']}")
    print(f"Informe: {args.sortida / 'validacio_variables.md'}")
    raise SystemExit(0 if correcte else 1)


if __name__ == "__main__":
    main()
