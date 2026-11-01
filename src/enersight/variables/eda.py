"""EDA de consum i temperatura (tasca 3.2.2), independent de futures features.

Adaptat del prototip del grup. No pressuposa conclusions ni genera dades demo.
Execució: python -m enersight.variables.eda --descarregar-mostra
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

BASE_BDG2 = "https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/master/data"
URLS = {
    "metadades": f"{BASE_BDG2}/metadata/metadata.csv",
    "electricitat": f"{BASE_BDG2}/meters/cleaned/electricity_cleaned.csv",
    "meteo": f"{BASE_BDG2}/weather/weather.csv",
}


def _llegir_csv_remot(url: str, **opcions) -> pd.DataFrame:
    with requests.get(url, stream=True, timeout=(15, 120)) as resposta:
        resposta.raise_for_status()
        resposta.raw.decode_content = True
        return pd.read_csv(resposta.raw, **opcions)


def carregar_mostra(dir_dades: Path, descarregar: bool = False) -> pd.DataFrame:
    """Carrega una mostra de 3 edificis, un de cadascun dels 3 primers llocs.

    Selecció determinista: Education/Office amb comptador elèctric declarat.
    És una mostra exploratòria, no la mostra definitiva de 30 edificis.
    La primera execució llegeix el CSV de consum complet per extreure 3 columnes.
    """
    dir_dades = Path(dir_dades)
    noms = ["lectures.csv.gz", "metadades.csv", "meteo.csv.gz", "fonts.json"]
    if not all((dir_dades / nom).exists() for nom in noms):
        if not descarregar:
            raise FileNotFoundError(
                f"Falta la mostra a {dir_dades}. Executa amb --descarregar-mostra."
            )
        meta = _llegir_csv_remot(URLS["metadades"])
        candidats = meta[
            meta["primaryspaceusage"].isin(["Education", "Office"])
            & meta["electricity"].eq("Yes")
        ]
        mostra = candidats.groupby("site_id", sort=False).head(1).head(3)
        if len(mostra) != 3:
            raise ValueError("No s'han trobat tres edificis de llocs diferents")
        edificis = mostra["building_id"].tolist()
        ample = _llegir_csv_remot(
            URLS["electricitat"], usecols=["timestamp", *edificis],
        )
        lectures = ample.melt(
            id_vars="timestamp", var_name="building_id", value_name="consum_kwh",
        )
        meteo = _llegir_csv_remot(
            URLS["meteo"], usecols=["site_id", "timestamp", "airTemperature"],
        )
        meteo = meteo[meteo["site_id"].isin(mostra["site_id"])]
        dir_dades.mkdir(parents=True, exist_ok=True)
        lectures.to_csv(dir_dades / noms[0], index=False)
        mostra[["building_id", "site_id", "primaryspaceusage", "lat", "lng", "timezone"]].to_csv(
            dir_dades / noms[1], index=False,
        )
        meteo.to_csv(dir_dades / noms[2], index=False)
        fonts = {
            "fonts": URLS, "descarrega_utc": datetime.now(timezone.utc).isoformat(),
            "edificis": edificis, "mostra": "exploratòria; primer edifici elegible per lloc",
            "consum": "electricity_cleaned.csv, neteja del proveïdor; sense neteja pròpia M1",
            "meteo": "airTemperature observada de weather.csv, en hora local de BDG2",
        }
        (dir_dades / noms[3]).write_text(
            json.dumps(fonts, ensure_ascii=False, indent=2), encoding="utf-8",
        )
    return preparar_dades(
        pd.read_csv(dir_dades / noms[0]), pd.read_csv(dir_dades / noms[1]),
        pd.read_csv(dir_dades / noms[2]),
    )


def preparar_dades(
    lectures: pd.DataFrame, metadades: pd.DataFrame, meteo: pd.DataFrame,
) -> pd.DataFrame:
    """Uneix lectures, lloc i temperatura observada, sense multiplicar registres."""
    lectures = lectures.copy()
    meteo = meteo.copy()
    lectures["timestamp"] = pd.to_datetime(lectures["timestamp"], errors="raise")
    meteo["timestamp"] = pd.to_datetime(meteo["timestamp"], errors="raise")
    if lectures.duplicated(["building_id", "timestamp"]).any():
        raise ValueError("Hi ha lectures duplicades per edifici i hora")
    if meteo.duplicated(["site_id", "timestamp"]).any():
        raise ValueError("Hi ha meteorologia duplicada per lloc i hora")
    df = lectures.merge(
        metadades[["building_id", "site_id"]], on="building_id", how="left", validate="many_to_one",
    )
    if df["site_id"].isna().any():
        raise ValueError("Hi ha edificis sense lloc a les metadades")
    return df.merge(
        meteo[["site_id", "timestamp", "airTemperature"]].rename(columns={"airTemperature": "temperatura"}),
        on=["site_id", "timestamp"], how="left", validate="many_to_one",
    )


def _desar(fig, ruta: Path) -> None:
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


def _numero(valor, decimals: int = 3):
    return round(float(valor), decimals) if pd.notna(valor) and np.isfinite(valor) else None


def generar_eda(features: pd.DataFrame, dir_sortida: Path) -> dict:
    """Genera 5 figures, qualitat, agregats diaris i resum sense conclusions fixes.

    Requereix building_id, site_id, timestamp, consum_kwh i temperatura.
    L'anàlisi de tipus de dia usa Dl-Dv vs Ds-Dg; encara no contempla festius.
    """
    df = features.copy()
    if df.empty:
        raise ValueError("No hi ha dades per analitzar")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="raise")
    if df["timestamp"].isna().any() or df.duplicated(["building_id", "timestamp"]).any():
        raise ValueError("Dates absents o lectures duplicades per edifici i hora")
    for col in ["consum_kwh", "temperatura"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan)
    negatius = int(df["consum_kwh"].lt(0).sum())
    df.loc[df["consum_kwh"] < 0, "consum_kwh"] = np.nan
    if "qualitat" in df:
        df.loc[df["qualitat"].eq("descartat"), "consum_kwh"] = np.nan
    df["hora"] = df["timestamp"].dt.hour
    df["dia_setmana"] = df["timestamp"].dt.dayofweek
    df["tipus_dia"] = np.where(df["dia_setmana"] < 5, "Dl-Dv", "Ds-Dg")
    mitjana = df.groupby("building_id")["consum_kwh"].transform("mean")
    df["consum_rel"] = df["consum_kwh"] / mitjana.where(mitjana > 0)
    if not df["consum_rel"].notna().any():
        raise ValueError("Cap edifici té consum mitjà positiu per normalitzar")
    dir_sortida = Path(dir_sortida)
    dir_sortida.mkdir(parents=True, exist_ok=True)

    # Mateix pes per edifici a cada tipus de dia/hora.
    perfil = (
        df.groupby(["building_id", "tipus_dia", "hora"])["consum_rel"].mean()
        .groupby(["tipus_dia", "hora"]).mean().unstack(0)
        .reindex(index=range(24), columns=["Dl-Dv", "Ds-Dg"])
    )
    fig, ax = plt.subplots(figsize=(8, 4))
    for columna in perfil:
        if perfil[columna].notna().any():
            ax.plot(perfil.index, perfil[columna], label=columna, linewidth=2)
    ax.set(xlabel="Hora local", ylabel="Consum relatiu (1 = mitjana de l'edifici)",
           title="Perfil horari: dies entre setmana i cap de setmana")
    ax.set_xticks(range(0, 24, 3))
    ax.legend()
    ax.grid(alpha=0.2)
    _desar(fig, dir_sortida / "01_perfil_horari.png")

    diari = df.groupby(["building_id", pd.Grouper(key="timestamp", freq="D")]).agg(
        consum_rel=("consum_rel", "mean"), temperatura=("temperatura", "mean"),
        hores_consum=("consum_kwh", "count"), hores_meteo=("temperatura", "count"),
        consum_diari=("consum_kwh", lambda s: s.sum(min_count=18)),
    ).reset_index()
    diari_valid = diari[(diari["hores_consum"] >= 18) & (diari["hores_meteo"] >= 18)].copy()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for edifici, grup in diari_valid.groupby("building_id"):
        ax.scatter(grup["temperatura"], grup["consum_rel"], s=9, alpha=0.3, label=edifici)
    ax.set(xlabel="Temperatura mitjana diària (°C)", ylabel="Consum horari mitjà relatiu",
           title="Consum i temperatura: dies amb ≥18 h de consum i meteorologia")
    if not diari_valid.empty:
        ax.legend(fontsize=7)
    ax.grid(alpha=0.2)
    _desar(fig, dir_sortida / "02_consum_temperatura.png")

    mapa = (
        df.groupby(["building_id", "dia_setmana", "hora"])["consum_rel"].mean()
        .groupby(["dia_setmana", "hora"]).mean().unstack()
        .reindex(index=range(7), columns=range(24))
    )
    fig, ax = plt.subplots(figsize=(8, 4))
    im = ax.imshow(mapa, aspect="auto", cmap="viridis")
    ax.set_yticks(range(7), ["Dl", "Dt", "Dc", "Dj", "Dv", "Ds", "Dg"])
    ax.set_xticks(range(0, 24, 3))
    ax.set(xlabel="Hora local", title="Consum relatiu per hora i dia de la setmana")
    fig.colorbar(im, ax=ax, label="Consum relatiu")
    _desar(fig, dir_sortida / "03_mapa_calor.png")

    hores_esperades = len(pd.date_range(df["timestamp"].min(), df["timestamp"].max(), freq="h"))
    qualitat = df.groupby("building_id").agg(
        files=("consum_kwh", "size"), consum_valid=("consum_kwh", "count"),
        zeros=("consum_kwh", lambda s: int(s.eq(0).sum())),
        temperatura_valida=("temperatura", "count"),
    )
    qualitat["hores_esperades"] = hores_esperades
    qualitat["completitud_consum"] = qualitat["consum_valid"] / hores_esperades
    qualitat["completitud_temperatura"] = qualitat["temperatura_valida"] / hores_esperades
    fig, ax = plt.subplots(figsize=(8, max(3.6, 0.35 * len(qualitat))))
    qualitat[["completitud_consum", "completitud_temperatura"]].rename(columns={
        "completitud_consum": "Consum", "completitud_temperatura": "Temperatura",
    }).plot.barh(ax=ax)
    ax.axvline(0.9, color="#b23a48", linestyle="--", label="Referència 90 %")
    ax.set(xlabel="Fracció d'hores disponibles en el període comú", xlim=(0, 1.05),
           ylabel="", title="Completitud de la mostra exploratòria")
    ax.set_title("Completitud de la mostra exploratòria", pad=38)
    ax.legend(fontsize=8, loc="lower left", bbox_to_anchor=(0, 1.02), ncol=3)
    _desar(fig, dir_sortida / "04_completitud.png")

    exemple = df.loc[df["consum_rel"].notna(), "building_id"].iloc[0]
    serie = diari[diari["building_id"] == exemple].set_index("timestamp")["consum_diari"]
    serie = serie.reindex(pd.date_range(serie.index.min(), serie.index.max(), freq="D"))
    fig, ax = plt.subplots(figsize=(10, 3.5))
    ax.plot(serie.index, serie, linewidth=0.8)
    ax.set(ylabel="kWh/dia (mínim 18 hores disponibles)", title=f"Consum diari: {exemple}")
    if serie.index.min() < serie.index.max():
        ax.set_xlim(serie.index.min(), serie.index.max())
    ax.grid(alpha=0.2)
    _desar(fig, dir_sortida / "05_serie_exemple.png")

    ratio = perfil["Dl-Dv"].mean() / perfil["Ds-Dg"].mean()
    resum = {
        "edificis": int(df["building_id"].nunique()), "llocs": int(df["site_id"].nunique()),
        "files": len(df), "inici": str(df["timestamp"].min()), "fi": str(df["timestamp"].max()),
        "ratio_dl_dv_ds_dg": _numero(ratio), "dies_valids_consum_i_meteo": len(diari_valid),
        "correlacio_consum_temperatura": _numero(diari_valid[["consum_rel", "temperatura"]].corr().iloc[0, 1]),
        "consums_negatius_exclosos": negatius,
        "zeros_observats": int(df["consum_kwh"].eq(0).sum()),
        "consums_absents": int(df["consum_kwh"].isna().sum()),
        "temperatures_absents": int(df["temperatura"].isna().sum()),
        "completitud_minima_consum": _numero(qualitat["completitud_consum"].min()),
        "edificis_sota_90_consum": int(qualitat["completitud_consum"].lt(0.9).sum()),
        "criteri_calendari": "Dl-Dv vs Ds-Dg; sense calendari de festius",
    }
    for nom, mascara in {
        "fred": diari_valid["temperatura"] < 15,
        "temperat": diari_valid["temperatura"].between(15, 22, inclusive="left"),
        "calor": diari_valid["temperatura"] >= 22,
    }.items():
        resum[f"dies_{nom}"] = int(mascara.sum())
        resum[f"mediana_consum_rel_{nom}"] = _numero(diari_valid.loc[mascara, "consum_rel"].median())
    qualitat.to_csv(dir_sortida / "qualitat_edificis.csv")
    diari.to_csv(dir_sortida / "agregats_diaris.csv", index=False)
    (dir_sortida / "resum_eda.json").write_text(
        json.dumps(resum, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8",
    )
    (dir_sortida / "conclusions.md").write_text(conclusions_eda(resum), encoding="utf-8")
    return resum


def conclusions_eda(resum: dict) -> str:
    """Redacta observacions limitades a les mètriques disponibles."""
    ratio = resum["ratio_dl_dv_ds_dg"]
    comparacio = (
        f"La ràtio Dl-Dv / Ds-Dg és {ratio:.3f}; valors >1 indiquen més consum relatiu entre setmana."
        if ratio is not None else "No es pot calcular la ràtio entre tipus de dia."
    )
    return (
        f"## Conclusions de la mostra exploratòria\n\n"
        f"- {resum['edificis']} edificis, {resum['llocs']} llocs i {resum['files']} registres.\n"
        f"- {comparacio} No s'han tractat encara els festius.\n"
        f"- Correlació diària consum-temperatura: {resum['correlacio_consum_temperatura']}. "
        "La correlació lineal no confirma ni descarta una forma de V ni demostra causalitat.\n"
        f"- Medianes de consum relatiu: fred (<15 °C) {resum['mediana_consum_rel_fred']} "
        f"({resum['dies_fred']} dies-edifici), temperat (15-22 °C) {resum['mediana_consum_rel_temperat']} "
        f"({resum['dies_temperat']}), calor (≥22 °C) {resum['mediana_consum_rel_calor']} "
        f"({resum['dies_calor']}). Cal revisar el gràfic per edifici abans de concloure una forma de V.\n"
        f"- Hi ha {resum['zeros_observats']} zeros i {resum['consums_absents']} consums absents. "
        "Un zero no acredita per si sol una avaria.\n"
        f"- {resum['edificis_sota_90_consum']} edificis estan per sota del 90 % de completitud "
        "de consum i no complirien aquest criteri de la mostra definitiva del TEA2.\n"
        "- La mostra és petita i no és la selecció definitiva de 30 edificis. "
        "Les dades de consum ja provenen del fitxer netejat del proveïdor. "
        "No s'ha executat la futura neteja pròpia de M1.\n"
    )


def main() -> None:
    from enersight.comu.config import carregar_config

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--descarregar-mostra", action="store_true")
    args = parser.parse_args()
    cfg = carregar_config()
    dades = carregar_mostra(cfg.ruta("dades_brutes") / "eda_mostra", args.descarregar_mostra)
    sortida = cfg.ruta("informes") / "eda"
    resum = generar_eda(dades, sortida)
    print(conclusions_eda(resum))
    print(f"Figures i informes: {sortida}")


if __name__ == "__main__":
    main()
