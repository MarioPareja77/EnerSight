#!/usr/bin/env bash
# Desa les evidències d'una execució de referència (retorn del TEA3):
# commit, configuració, dades d'entrada (URL, mida i SHA-256), log i informes
# que expliquen el % d'edificis ASHRAE i el nombre d'alertes.
#
# Ús:  ./scripts/desar_evidencies.sh [carpeta_execucio] [nom_versio]
#   carpeta_execucio: carpeta on es va fer l'execució (per defecte, l'actual)
#   nom_versio:       subcarpeta de evidencies/ (per defecte, v1.0-tea4)
# Les dades brutes no es copien (són públiques i grans): se'n desa l'empremta.
set -euo pipefail

ORIGEN="$(cd "${1:-.}" && pwd)"
VERSIO="${2:-v1.0-tea4}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
DESTI="$REPO/evidencies/$VERSIO"

for f in logs/darrera_execucio.json data/informes/seleccio_model.json data/informes/alertes.csv; do
  [ -f "$ORIGEN/$f" ] || { echo "Falta $ORIGEN/$f: no hi ha cap execució completa a $ORIGEN" >&2; exit 1; }
done

mkdir -p "$DESTI/informes" "$DESTI/execucio"

# 1. Versió del codi i entorn
{
  echo "data_captura_utc: $(date -u +%FT%TZ)"
  echo "carpeta_execucio: $ORIGEN"
  echo "commit: $(git -C "$ORIGEN" rev-parse HEAD)"
  echo "etiqueta: $(git -C "$ORIGEN" describe --tags --always)"
  echo "canvis_locals_sense_commit: $(git -C "$ORIGEN" status --porcelain --untracked-files=no | wc -l)"
  # El codi que genera els resultats ha de ser el de l'etiqueta de la versió
  if git -C "$ORIGEN" rev-parse -q --verify "refs/tags/$VERSIO" >/dev/null; then
    if git -C "$ORIGEN" diff --quiet "$VERSIO" HEAD -- src config.yaml docker docker-compose.yml requirements.txt; then
      echo "codi_identic_a_$VERSIO: sí (commit de l'etiqueta: $(git -C "$ORIGEN" rev-parse "$VERSIO^{commit}"))"
    else
      echo "codi_identic_a_$VERSIO: NO"
    fi
  fi
  echo "sistema: $(. /etc/os-release && echo "$PRETTY_NAME") · $(uname -r)"
  echo "docker: $(docker --version 2>/dev/null || echo 'no disponible')"
  echo "compose: $(docker compose version --short 2>/dev/null || echo 'no disponible')"
} > "$DESTI/entorn.txt"
docker compose -f "$ORIGEN/docker-compose.yml" run --rm --no-deps pipeline pip freeze \
  > "$DESTI/dependencies_contenidor.txt" 2>/dev/null \
  || echo "No s'ha pogut obtenir pip freeze del contenidor" > "$DESTI/dependencies_contenidor.txt"

# 2. Configuració
cp "$ORIGEN/config.yaml" "$DESTI/config.yaml"

# 3. Dades d'entrada: empremta de les fonts (BDG2 i memòria cau de NASA POWER)
{
  echo "# Fonts: vegeu bdg2.url_* i meteo.url_api a config.yaml"
  echo "# sha256  bytes  fitxer"
  find "$ORIGEN/data/raw" -type f ! -name '.gitkeep' -print0 | sort -z |
    while IFS= read -r -d '' f; do
      printf '%s  %s  %s\n' "$(sha256sum "$f" | cut -d' ' -f1)" "$(stat -c %s "$f")" "${f#"$ORIGEN"/}"
    done
} > "$DESTI/dades_entrada.sha256"

# 4. Log i resum de l'execució
cp "$ORIGEN/logs/darrera_execucio.json" "$DESTI/execucio/"
# Tots els logs del pipeline d'aquesta carpeta (p. ex. les execucions del 09/12 i del 10/12)
cp "$ORIGEN"/logs/pipeline_*.log "$DESTI/execucio/" 2>/dev/null || true
LOG="$(ls -t "$ORIGEN"/logs/pipeline_*.log 2>/dev/null | head -n 1 || true)"

# 5. Informes que expliquen els resultats
for f in seleccio_model.json resum_validacio.csv resum_prova.csv metriques_per_edifici.csv \
         alertes.csv resum_alertes.csv informe_neteja.csv validacio_variables.md; do
  [ -f "$ORIGEN/data/informes/$f" ] && cp "$ORIGEN/data/informes/$f" "$DESTI/informes/"
done

# 6. Comprovació ràpida de les xifres clau
N_ALERTES=$(($(wc -l < "$DESTI/informes/alertes.csv") - 1))
PCT=$(grep -o '"pct_edificis_compleixen_ashrae_prova": *[0-9.]*' "$DESTI/informes/seleccio_model.json" | grep -o '[0-9.]*$' || echo "?")
echo "Evidències desades a evidencies/$VERSIO"
echo "  commit: $(sed -n 's/^commit: //p' "$DESTI/entorn.txt")"
echo "  edificis ASHRAE (prova): $PCT %   alertes: $N_ALERTES"
echo "  $(grep '^codi_identic' "$DESTI/entorn.txt" || echo 'sense etiqueta per comparar')"
echo "  logs copiats: $(ls "$DESTI/execucio" | grep -c '^pipeline_') (darrer: ${LOG:+$(basename "$LOG")})"
