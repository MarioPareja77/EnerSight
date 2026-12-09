#!/usr/bin/env bash
# =============================================================================
# EnerSight · Monitoratge bàsic del servei (TEA4)
# Responsable: Mario Pareja Nieto
#
# Mostra en una sola pantalla:
#   - l'estat i la salut (healthcheck) dels contenidors
#   - la resposta de /api/salut a través del proxy HTTPS
#   - el resum de la darrera execució del pipeline (temps per etapa, RNF02)
#   - les darreres línies d'avís o error dels logs
#   - l'espai de disc que ocupen les dades
#
# Ús:   ./scripts/estat_servei.sh            (des de la carpeta del projecte a la VM)
# Codi de sortida: 0 si tot és correcte, 1 si algun contenidor no està sa.
# =============================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
ERROR=0

echo "== Contenidors =================================================="
docker compose ps --format 'table {{.Name}}\t{{.State}}\t{{.Health}}\t{{.Ports}}'
for s in dashboard api proxy; do
  estat=$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "enersight-$s" 2>/dev/null || echo "absent")
  if [[ "$estat" != "healthy" && "$estat" != "running" ]]; then echo "✘ enersight-$s: $estat"; ERROR=1; fi
done

echo; echo "== API (a través del proxy HTTPS) ==============================="
curl -ks --max-time 5 https://localhost/api/salut || { echo "✘ L'API no respon"; ERROR=1; }
echo

echo; echo "== Darrera execució del pipeline ================================"
if [[ -f logs/darrera_execucio.json ]]; then
  python3 - <<'PY'
import json
r = json.load(open("logs/darrera_execucio.json", encoding="utf-8"))
print(f"Data: {r['data']}  ·  durada total: {r['segons_totals']/60:.1f} min (objectiu RNF02: < 30 min)")
for e in r["etapes"]:
    print(f"  {e['etapa']:<10} {e['estat']:<6} {e['segons']:>8.1f} s")
PY
else
  echo "Encara no s'ha executat el pipeline"
fi

echo; echo "== Avisos i errors recents (logs/) =============================="
ultim=$(ls -t logs/pipeline_*.log 2>/dev/null | head -1)
[[ -n "$ultim" ]] && grep -E "WARNING|ERROR" "$ultim" | tail -5 || echo "(cap log)"

echo; echo "== Espai de disc ================================================"
du -sh data 2>/dev/null; df -h . | tail -1

exit $ERROR
