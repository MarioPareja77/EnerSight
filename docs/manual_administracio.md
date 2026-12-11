# Manual d'administració d'EnerSight (v1.0)

Responsable: Mario Pareja Nieto · Grup DataMakers · TEA4

Aquest manual explica com instal·lar, desplegar, configurar, operar, verificar i mantenir EnerSight a la
màquina virtual del projecte. Està pensat perquè una persona que no ha participat en el projecte el pugui
posar en marxa seguint els passos en ordre.

## 1. Prerequisits

| Element | Versió mínima | Comprovació |
|---|---|---|
| Sistema operatiu | Ubuntu Server 22.04 LTS (o qualsevol Linux amb Docker) | `lsb_release -a` |
| CPU / memòria / disc | 2 vCPU · 8 GB de RAM · 20 GB lliures | `nproc`, `free -h`, `df -h` |
| Docker Engine | 24 | `docker --version` |
| Docker Compose (connector) | 2.20 | `docker compose version` |
| Git | 2.34 | `git --version` |
| OpenSSL | 3.0 | `openssl version` |
| Accés a Internet | Només per a la primera descàrrega de BDG2 i de NASA POWER | — |

Per desenvolupar sense Docker: Python 3.11 i les dependències de `requirements.txt`.

## 2. Instal·lació des de zero

```bash
# 1. Codi font (versió final etiquetada)
git clone https://github.com/MarioPareja77/EnerSight.git
cd EnerSight
git checkout v1.0-tea4

# 1b. Permisos: els contenidors s'executen amb l'uid 1000 i han de poder escriure a data/ i logs/
mkdir -p data logs && sudo chown -R 1000:1000 data logs

# 2. Seguretat: certificat HTTPS, usuari del tauler i clau de l'API (una sola vegada)
./scripts/preparar_seguretat.sh localhost gestor      # nom d'accés (localhost amb NAT; si no, la IP de la VM) i usuari

# 3. Construcció de la imatge (≈ 5–8 min la primera vegada)
docker compose build

# 4. Execució del pipeline amb dades reals (≈ 27 min; RNF02 < 30 min)
docker compose run --rm pipeline
#    o, sense Internet i en 2–3 min:  ENERSIGHT_MODE=demo docker compose run --rm pipeline

# 5. Serveis permanents: tauler, API i proxy HTTPS
docker compose up -d

# 6. Verificació
./scripts/estat_servei.sh
```

Accés: tauler a `https://<IP-VM>/` (usuari i contrasenya del pas 2) i API a `https://<IP-VM>/api/docs`.
Amb la VM a VirtualBox en xarxa NAT, des de l'amfitrió: `https://localhost:8443/` i `https://localhost:8443/api/docs`
(vegeu l'apartat 5). El navegador avisarà que el certificat és autosignat; cal acceptar-lo una vegada.

## 3. Arquitectura del desplegament

| Contenidor | Funció | Ports | Dades |
|---|---|---|---|
| `enersight-pipeline` | Execució per lots M1→M5 (sota demanda) | cap | `data/` lectura i escriptura, `logs/` |
| `enersight-dashboard` | Tauler Streamlit (M6) | 8501, només xarxa interna | `data/` només lectura |
| `enersight-api` | API REST FastAPI (RF14) | 8000, només xarxa interna | `data/` només lectura |
| `enersight-proxy` | Nginx: HTTPS, autenticació, límit de peticions | 80 (redirecció) i 443 | certificats, `.htpasswd`, `logs/nginx/` |

Totes les imatges d'EnerSight s'executen amb un usuari sense privilegis (uid 1000).

## 4. Configuració

* **`config.yaml`**: únic fitxer de paràmetres (mode, mostra, regles de neteja, font meteorològica, període de
  prova, models, llindars d'alerta, deriva i API). Cada bloc indica el responsable. No ha de contenir secrets.
* **`.env`** (no versionat): `ENERSIGHT_API_KEY` i, opcionalment, `ENERSIGHT_MODE`. Plantilla: `.env.exemple`.
* **Variables d'entorn**: `ENERSIGHT_MODE` (`demo`/`bdg2`) i `ENERSIGHT_CONFIG` (ruta alternativa de configuració).

Després de canviar `config.yaml`: `docker compose build && docker compose run --rm pipeline && docker compose up -d`.

## 5. Seguretat

| Mesura | Com s'aplica |
|---|---|
| HTTPS | Nginx amb TLS 1.2/1.3; HTTP redirigeix a HTTPS; capçaleres HSTS, `nosniff` i `X-Frame-Options` |
| Autenticació del tauler | Autenticació bàsica sobre HTTPS (`docker/nginx/.htpasswd`, contrasenyes xifrades amb apr1) |
| Autenticació de l'API | Capçalera `X-API-Key`; comparació en temps constant; sense clau configurada, l'API no serveix dades |
| Límit de peticions | 10 peticions/s per IP a `/api/` (ràfegues de 20) |
| Mínim privilegi | Contenidors sense root; tauler i API munten `data/` en mode només lectura |
| Exposició mínima | Només el proxy publica ports; el tallafoc només permet SSH, 80 i 443 |
| Privadesa (RNF05) | Identificadors pseudonimitzats (ED-001…); la taula `map_ids` no s'exposa mai |
| Secrets | `.env`, certificats i `.htpasswd` exclosos de Git i de la imatge |

Tallafoc de la VM (una sola vegada):

```bash
sudo ufw default deny incoming
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp && sudo ufw allow 443/tcp
sudo ufw delete allow 8501/tcp     # regla antiga del TEA3, si encara hi és
sudo ufw enable && sudo ufw status
```

Si la VM és a VirtualBox amb xarxa NAT (és el cas del projecte), cal canviar el reenviament de ports
(Configuració › Xarxa › Adaptador NAT › Reenviament de ports): esborrar la regla 8501 → 8501 del TEA3 i afegir
la regla 8443 → 443 (port de l'amfitrió 8443 i port del convidat 443). Es manté la regla 2222 → 22 per a SSH.
Llavors el tauler és a `https://localhost:8443/` des de l'amfitrió. La regla es pot afegir amb la VM en marxa.
No cal reenviar el port 80: des de l'amfitrió s'entra directament per HTTPS.

Afegir un usuari del tauler: `printf 'nou_usuari:%s\n' "$(openssl passwd -apr1)" >> docker/nginx/.htpasswd && docker compose restart proxy`.
Canviar la clau de l'API: editar `.env` i executar `docker compose up -d api`.

## 6. Operació diària

| Tasca | Ordre |
|---|---|
| Actualitzar les dades i els models | `docker compose run --rm pipeline` |
| Executar només una etapa | `docker compose run --rm pipeline python -m enersight.pipeline --etapa models` |
| Reiniciar els serveis | `docker compose restart` |
| Aturar-ho tot | `docker compose down` |
| Veure els logs d'un servei | `docker compose logs -f --tail=100 api` |

Programació setmanal (opcional, `crontab -e`): `0 3 * * 1 cd ~/EnerSight && docker compose run --rm pipeline >> logs/cron.log 2>&1`

## 7. Monitoratge

* **`./scripts/estat_servei.sh`**: estat i salut dels contenidors, resposta de l'API, durada de cada etapa de la
  darrera execució (`logs/darrera_execucio.json`), avisos i errors recents i espai de disc. Retorna 1 si
  algun servei no està sa (es pot fer servir en un `cron` o en una eina de supervisió).
* **Healthchecks de Docker**: el tauler (`/_stcore/health`), l'API (`/salut`) i el proxy (`https://127.0.0.1/api/salut`)
  es comproven cada 30 s i Docker els reinicia si cauen (`restart: unless-stopped`). El proxy es comprova amb
  `127.0.0.1` i no amb `localhost` perquè Nginx només escolta per IPv4 i `localhost` pot resoldre a IPv6.
* **Logs**: `logs/pipeline_AAAAMMDD_HHMMSS.log` (una execució per fitxer, RF13) i `logs/nginx/` (accessos i errors).
* **Deriva del model**: pestanya *Models* del tauler i camp `edificis_a_reentrenar` de `/api/models/resum`.
  Si un edifici supera el llindar, cal tornar a executar el pipeline amb dades recents.

## 8. Resolució d'errors

| Símptoma | Causa probable | Solució |
|---|---|---|
| El tauler diu "Encara no hi ha resultats" | No s'ha executat el pipeline | `docker compose run --rm pipeline` |
| El pipeline s'atura a l'etapa *variables* | La validació automàtica ha trobat errors (és el comportament esperat) | Llegiu `data/informes/validacio_variables.md` |
| Error en descarregar BDG2 o NASA POWER | Sense Internet o servei caigut | Torneu-ho a provar; NASA té cache i BDG2 fa d'alternativa; o feu servir el mode `demo` |
| `env file .env not found` | No s'ha executat `preparar_seguretat.sh` | Executeu-lo (pas 2 de la instal·lació) |
| L'API retorna 401 | Clau absent o incorrecta | Envieu `X-API-Key` amb el valor de `.env` |
| L'API retorna 503 | Falta `ENERSIGHT_API_KEY` o no hi ha resultats | Reviseu `.env` i executeu el pipeline |
| El navegador mostra "502 Bad Gateway" | El tauler o l'API no estan en marxa | `docker compose ps` i `docker compose up -d` |
| El tauler es queda carregant | Falten les capçaleres de WebSocket al proxy | Comproveu `docker/nginx/enersight.conf` sense canvis |
| El proxy surt `unhealthy` però el tauler funciona | El healthcheck apunta a `localhost`, que resol a IPv6 | Al `docker-compose.yml`, healthcheck del proxy amb `https://127.0.0.1/api/salut` |
| No s'obre `https://localhost:8443/` des de l'amfitrió | Falta la regla de reenviament de VirtualBox | Afegiu la regla 8443 → 443 (apartat 5) |
| `PermissionError: [Errno 13] Permission denied: '/app/logs/...'` en executar el pipeline | `logs/` o `data/` les ha creat Docker com a root i el contenidor (uid 1000) no hi pot escriure | `sudo chown -R 1000:1000 data logs` (pas 1b de la instal·lació) |
| Amb `data/` buida, `/api/salut` respon 500 i l'API surt `unhealthy` | Limitació coneguda (INC-13): l'API intenta crear `data/processed`, però hi té `data/` en només lectura | Restaureu la còpia de seguretat o executeu el pipeline; després, `docker compose restart api proxy` |
| `Killed` durant l'entrenament | Memòria insuficient | Reduïu `models.n_jobs` o `bdg2.mostra.max_edificis` |

## 9. Còpies de seguretat i recuperació

* **Codi**: GitHub, amb l'etiqueta `v1.0-tea4`.
* **Dades derivades**: es poden regenerar amb el pipeline; per estalviar temps:
  `tar czf enersight_data_$(date +%F).tar.gz data/processed data/models data/enersight.db`.
* **Configuració de seguretat**: copieu `.env`, `docker/nginx/certs/` i `docker/nginx/.htpasswd` a un lloc segur.
* **Recuperació completa** (RNF10): `git pull && docker compose build && docker compose run --rm pipeline && docker compose up -d`.

## 10. Manteniment

* Actualitzar el codi: `git pull && docker compose build && docker compose up -d`.
* Renovar el certificat (caduca als 365 dies): esborreu `docker/nginx/certs/` i torneu a executar `preparar_seguretat.sh`.
* Proves automàtiques: `docker compose run --rm pipeline pytest -q` (o GitHub Actions a cada *push*).
* Netejar imatges antigues: `docker image prune`.
