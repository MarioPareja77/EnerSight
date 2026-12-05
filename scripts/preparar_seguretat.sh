#!/usr/bin/env bash
# =============================================================================
# EnerSight · Preparació de la seguretat del desplegament (TEA4)
# Responsable: Mario Pareja Nieto
#
# Crea, si no existeixen:
#   1. Un certificat TLS autosignat per a HTTPS  -> docker/nginx/certs/
#   2. L'usuari del tauler (autenticació bàsica) -> docker/nginx/.htpasswd
#   3. La clau de l'API REST                     -> .env (ENERSIGHT_API_KEY)
#
# Ús:   ./scripts/preparar_seguretat.sh [IP_o_nom_de_la_VM] [usuari_del_tauler]
#       ./scripts/preparar_seguretat.sh 192.168.56.10 gestor
#
# Cap d'aquests fitxers no es puja a GitHub (.gitignore). En un entorn real, el
# certificat autosignat se substituiria per un de Let's Encrypt.
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")/.."

HOST="${1:-localhost}"
USUARI="${2:-gestor}"
CERTS=docker/nginx/certs
mkdir -p "$CERTS"

# 1. Certificat TLS (vàlid 365 dies, RSA 2048, amb el nom o la IP de la VM)
if [[ ! -f "$CERTS/enersight.crt" ]]; then
  if [[ "$HOST" =~ ^[0-9.]+$ ]]; then SAN="IP:$HOST,DNS:localhost"; else SAN="DNS:$HOST,DNS:localhost"; fi
  openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
    -keyout "$CERTS/enersight.key" -out "$CERTS/enersight.crt" \
    -subj "/C=ES/O=DataMakers/CN=$HOST" -addext "subjectAltName=$SAN" 2>/dev/null
  chmod 600 "$CERTS/enersight.key"
  echo "✔ Certificat creat per a $HOST (docker/nginx/certs/)"
else
  echo "· El certificat ja existeix: no es modifica"
fi

# 2. Usuari del tauler (contrasenya demanada per teclat, xifrada amb apr1)
if [[ ! -f docker/nginx/.htpasswd ]]; then
  read -r -s -p "Contrasenya per a l'usuari '$USUARI' del tauler: " PASS; echo
  [[ ${#PASS} -ge 10 ]] || { echo "✘ La contrasenya ha de tenir 10 caràcters o més"; exit 1; }
  printf '%s:%s\n' "$USUARI" "$(openssl passwd -apr1 "$PASS")" > docker/nginx/.htpasswd
  chmod 644 docker/nginx/.htpasswd
  echo "✔ Usuari '$USUARI' creat (docker/nginx/.htpasswd)"
else
  echo "· El fitxer .htpasswd ja existeix: per afegir usuaris, vegeu docs/manual_administracio.md"
fi

# 3. Clau de l'API (64 caràcters hexadecimals aleatoris)
if ! grep -q '^ENERSIGHT_API_KEY=' .env 2>/dev/null; then
  echo "ENERSIGHT_API_KEY=$(openssl rand -hex 32)" >> .env
  chmod 600 .env
  echo "✔ Clau de l'API desada a .env (no es mostra per pantalla)"
else
  echo "· La clau de l'API ja és a .env"
fi
