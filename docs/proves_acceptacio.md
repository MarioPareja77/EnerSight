# Pla de proves d'acceptació i qüestionari d'usabilitat (TEA4)

Projecte EnerSight · Grup DataMakers

Responsable de coordinació: Arnau Guerra i González

Preparació: 09/12/2026 · Execució: 10–13/12/2026 · Darrera actualització: 11/12/2026

## 1. Abast, versió i registre

Aquest pla concreta les proves PA-01 a PA-09 de la planificació del TEA4.
Serveix per executar-les, recollir resultats reals i preparar el document C
(`TEA4_C_EnerSight.pdf`). Els identificadors de requisits segueixen la
planificació facilitada; abans del tancament s'han de contrastar amb la
memòria definitiva i registrar qualsevol canvi de criteri acordat pel grup.

**Estat a 11/12/2026:** PA-01 a PA-09 superades. La instal·lació i la recuperació des de zero
en un entorn separat (PA-01 i PA-08) es van fer l'11/12 a la carpeta `~/EnerSight_prova`. Les proves automàtiques locals i
les dades sintètiques ajuden a preparar-les; no substitueixen la validació del
desplegament final ni les respostes d'usuaris.

Fitxa de l'entorn de prova (es conserva amb les evidències):

| Dada | Valor real a registrar |
|---|---|
| Commit complet de la versió provada (`git rev-parse HEAD`) | `2424c274dc1882fa27c976720324c82f37c6fce2` |
| Etiqueta final (`v1.0-tea4`, quan existeixi) | `v1.0-tea4` (creada el 10/12/2026 sobre el commit anterior) |
| VM, sistema, CPU, RAM i versions de Docker/Compose/Python | VM de VirtualBox de Mario (nom de màquina `enersight`): Ubuntu 24.04.5 LTS (nucli Linux 7.0.0-43), x86-64, 2 vCPU, 7,8 GiB de RAM. Docker 29.9.1, Docker Compose v5.6.0. Python 3.12.3 a la VM; els contenidors fan servir Python 3.11 (`python:3.11-slim`) |
| URL del tauler i de l'API; accés directe o NAT amb reenviament | NAT amb reenviament 8443 → 443 (i 2222 → 22 per a SSH). Tauler: `https://localhost:8443/` · API: `https://localhost:8443/api` (documentació a `/api/docs`) |
| Mode de dades (`bdg2` o `demo`), mostra i interval temporal | `bdg2` (dades reals). 30 edificis, 526.320 registres horaris de 2017 (98,1 % vàlids). Prova: octubre–desembre de 2017 |
| Data i hora de l'execució de referència | 09/12/2026, a la VM de Mario: inici a les 10:35:49 UTC (11:35:49 hora peninsular; log `logs/pipeline_20261209_103549.log`) i final a les 11:02:37 UTC (camp `data` de `logs/darrera_execucio.json`; la VM treballa en UTC). Durada: 1.608,6 s (26,8 min) |
| Còpia dels informes i del resum d'execució utilitzats | `logs/darrera_execucio.json` i `data/informes/` (`resum_prova.csv`, `metriques_per_edifici.csv`, `seleccio_model.json`, `informe_neteja.csv`, `alertes.csv`) de l'execució del 09/12, compartits al grup |
| Model seleccionat i llindars d'alerta/deriva | Regressió Ridge (selecció per validació). Alertes: atenció > 3σ durant ≥ 3 h; crítica > 4σ durant ≥ 6 h. Deriva: MAPE mòbil de 30 dies (mínim 7) per sobre de max(20 %, 1,5 × MAPE de validació) |
| Participants, responsable i data de cada prova | Coordinació: Arnau. PA-01, PA-02 i PA-08: Mario · PA-03 i PA-07: Arnau · PA-04 i PA-06: Ian · PA-05: Ainoa · PA-09: tots (3 usuaris cadascú). Dates a l'apartat 3 |

Utilitzeu els [manuals d'administració](manual_administracio.md) i
[d'usuari](manual_usuari.md), la [guia de l'API](guia_api.md), la
[guia del modelatge](guia_modelatge.md), el
[diccionari de dades](diccionari_dades.md) i la
[guia de CI](guia_ci.md). Les credencials es comuniquen fora d'aquest
document i no s'han de mostrar a les gravacions.

Els estats del registre són `PENDENT`, `SUPERADA`, `NO SUPERADA` i
`BLOQUEJADA`. Per marcar SUPERADA cal complir tot el criteri i aportar
evidència. Si hi ha una incidència, anoteu causa, responsable, correcció i
data de repetició; conserveu també el resultat anterior.

La instal·lació i recuperació des de zero es fan en un entorn separat o una
còpia de la VM. Després de l'execució de referència del 09/12 no es torna a
generar la mostra compartida en mode demo: canviaria les dades dels vídeos.
Si cal repetir una execució sobre la VM compartida, el grup ha de coordinar
una nova referència i identificar les evidències que queden afectades.

## 2. Matriu de proves i criteris

| ID | Requisits / criteris de la planificació | Responsable d'evidència | Procediment resumit | Resultat esperat | Vídeo |
|---|---|---|---|---|---|
| PA-01 | RNF02, RNF03, RNF07, RF13 | Mario | Instal·lació amb el manual en entorn separat; pipeline complet; inspecció de logs i monitoratge. | Instal·lació reproduïble; totes les etapes en estat `ok`; execució de referència < 30 min; serveis disponibles. | Prova1 |
| PA-02 | RF01, RF03, RNF05 | Mario | Revisar neteja, completitud, edificis i sortides públiques. | Completitud final ≥ 0,90 per edifici de la mostra acceptada; correccions traçables; identificadors originals fora del tauler, API i exportacions públiques. | Prova1 |
| PA-03 | RF02, RF04, OE2 | Arnau | Validar les variables finals i executar la injecció controlada; comprovar també l'aturada de l'orquestrador amb dades invàlides en prova aïllada. | Originals sense ERROR; detecció de temperatura fora de rang i duplicats; el pipeline rebutja errors abans dels models. | Prova2 |
| PA-04 | RF05, RF06, RNF01 | Ian | Comparar models, selecció temporal, mètriques i avaluació de Prophet. | ≥ 3 famílies avaluades; selecció amb validació; ≥ 70 % d'edificis de prova amb CV(RMSE) ≤ 30 % i abs(NMBE) ≤ 10 %; resultat de Prophet sobre 10 edificis o desviació documentada. | Prova3 |
| PA-05 | RF07–RF12, RNF04 | Ainoa | Navegar pel tauler; filtrar alertes; variar sensibilitat; exportar CSV; revisar deriva. | Dades coherents amb informes; tasca d'accés a alerta crítica en ≤ 3 clics des del punt inicial acordat; CSV coherent amb filtres; estat de deriva coherent amb el llindar. | Prova4 |
| PA-06 | RF14, RNF05 | Ian | Provar les cinc rutes de l'API amb clau, sense clau i amb peticions invàlides. | Salut pública; dades amb clau correcta; 401, 404 i 422 controlats; sense `id_original`; resposta limitada segons configuració. | Prova5 |
| PA-07 | Proves automàtiques i integració contínua | Arnau | Executar pytest al contenidor i comprovar els dos jobs de GitHub Actions del mateix commit. | Cap prova fallida ni omesa; cobertura conjunta de M3/API/deriva ≥ 60 % al workflow; jobs Ubuntu i Windows en verd i informes accessibles. | Prova6 |
| PA-08 | RNF05, RNF10 i seguretat | Mario | Comprovar HTTPS, autenticació, exposició de ports i recuperació en entorn separat. | Accés rebutjat sense credencials; HTTP redirigit on el port 80 sigui accessible; 8000/8501 sense publicació; recuperació amb dades i serveis verificats. | Prova7 |
| PA-09 | RNF04 | Arnau coordina; tots donen suport | Tres tasques amb 2–3 persones externes; temps, clics, ajuda, SUS i comentaris. | Mitjana SUS ≥ 68 segons el criteri del pla; puntuacions i execució de les tasques registrades; incidències descrites. | Registre d'usabilitat del document C |

### PA-01 i PA-02: desplegament, dades i traçabilitat

1. Registrar el commit, la configuració i el mode real de les dades. Seguir
   el manual d'administració en un entorn separat; comprovar que no es
   requereixen passos no documentats.
2. Executar `docker compose run --rm pipeline` i conservar el codi de
   sortida, `logs/darrera_execucio.json` i el log d'aquella execució. El mode
   predeterminat de Compose és `bdg2`; identificar explícitament qualsevol
   ús de `ENERSIGHT_MODE=demo`.
3. Executar `docker compose up -d` i `./scripts/estat_servei.sh`. Comprovar
   directament estats/healthchecks i l'API; contrastar l'estat `ok` i les
   etapes del JSON. El codi del monitor per si sol no acredita tots els criteris.
4. Llegir `data/informes/informe_neteja.csv`, contrastar els recomptes
   R1–R5 i registrar el mínim de `completitud_final` i els edificis afectats.
   No confondre fracció 0–1 amb percentatge 0–100.
5. Revisar els codis `ED-...` i la correspondència interna de SQLite sense
   exposar-la al vídeo. Comprovar les sortides públiques i registrar
   qualsevol identificador original visible.

### PA-03: qualitat i tractament d'errors

Amb la imatge reconstruïda i la taula final de variables disponible:

```bash
docker compose run --rm pipeline python scripts/prova_validacio.py
```

El script llegeix les dades originals i fa les injeccions en còpies en
memòria. El codi 0 significa que els originals no tenen ERROR i que es
detecten totes dues injeccions. Els ERROR de les injeccions són esperats;
un ERROR en els originals fa que la prova no se superi.

Per comprovar el bloqueig del flux d'entrenament amb entrades aïllades:

```bash
docker compose run --rm pipeline python -m pytest tests/test_integracio_variables.py::test_pipeline_atura_models_si_variables_invalides -q
```

Aquesta prova d'integració prepara dades temporals, executa realment
meteorologia, construcció i validació dins de l'orquestrador, i verifica
codi 1, informe d'error i que no es criden models ni alertes. Es distingeix
de la injecció sobre la taula final. Ni una ni l'altra modifica les dades
compartides. El comandament amb `--demo` del script només serveix per
assajar amb dades sintètiques; no completa PA-03 sobre les dades finals.

### PA-04 i PA-05: resultats i tauler

Contrastar `metriques_per_edifici.csv`, `resum_validacio.csv`,
`resum_prova.csv` i `seleccio_model.json`. Registrar denominadors i models
realment avaluats; no completar resultats amb xifres d'execucions anteriors.
La selecció ha de provenir de validació i el compliment final, de prova.

Al tauler, fixar model, període, edifici i llindars. Verificar real/predicció,
residus i alertes. A la pestanya Alertes el filtre d'edifici és propi:
el selector lateral afecta Consum i predicció i Models. Comparar el CSV
exportat amb el nombre i contingut de files visibles. Repetir canviant la
sensibilitat i registrar els dos recomptes, sense exigir valors inventats.

La deriva es comprova comparant el MAPE mòbil amb
`max(llindar_absolut_pct, factor_relatiu × MAPE_validacio)`. Comprovar un
cas estable i un cas degradat mitjançant les proves controlades de
`tests/test_deriva.py`; al tauler registrar l'estat real de la mostra.
Si no hi ha edificis degradats, no alterar les dades compartides per crear-ne.

### PA-06: API i errors

Utilitzar la URL externa real, que pot ser `https://localhost:8443/api`
en NAT o `https://<IP-VM>/api` amb accés directe. La clau es carrega a
l'entorn fora de la gravació; no mostrar `.env` ni la capçalera amb el valor.
Amb el certificat autosignat del projecte, els exemples de la guia usen
`curl -k`; registrar aquesta condició de l'entorn de prova.

| Cas | Petició | Esperat |
|---|---|---|
| Salut pública | `GET /salut`, sense clau | 200; comprovar `estat`, versió i disponibilitat real de dades. |
| Edificis | `GET /edificis`, amb clau correcta | 200; camps documentats, sense identificadors originals. |
| Prediccions | `GET /edificis/ED-004/prediccions?inici=2017-10-02&fi=2017-10-02`, amb clau | 200 si existeix l'edifici i hi ha dades; contrastar dates, recompte, model i límit de resposta. |
| Alertes | `GET /edificis/ED-004/alertes?gravetat=critica`, amb clau | 200; filtre coherent. |
| Models | `GET /models/resum`, amb clau | 200; model seleccionat, resum de prova i codis d'edificis amb deriva. |
| Clau absent o incorrecta | `GET /edificis` | 401 en un servei amb clau configurada. |
| Recurs inexistent | `GET /edificis/ED-999/alertes`, amb clau | 404 si aquest codi vàlid no existeix a la mostra; confirmar-ho abans. |
| Paràmetre invàlid | `GET /edificis/ED-004/alertes?gravetat=urgent`, amb clau | 422. |

Abans de gravar, substituir ED-004/ED-999 si cal per un edifici existent
i un d'inexistent, i deixar constància dels codis utilitzats. Els casos
503 (sense clau configurada o sense dades) i 429 (límit del proxy) es poden
completar en entorn aïllat; no desconfigurar el servei compartit per provar-los.

### PA-07 i PA-08: CI, seguretat i recuperació

```bash
docker compose run --rm pipeline python -m pytest -q
```

Registrar recomptes de proves, fallades i omissions. A GitHub, obrir
Actions → Proves EnerSight del mateix commit i comprovar els jobs Ubuntu
i Windows, l'informe de cobertura M3/API/deriva i els artifacts. Les proves
del contenidor no mesuren cobertura si no s'hi instal·la `pytest-cov`;
la cobertura exigida pel pla es verifica al workflow, que sí l'instal·la.

Verificar accés al tauler amb/sense autenticació, HTTPS i ports publicats
amb `docker compose ps` i amb les regles de xarxa de la VM. Una alerta del
navegador per certificat autosignat s'ha d'identificar com a tal.
Amb NAT, comprovar també el reenviament de ports de VirtualBox: `localhost`
és la màquina des de la qual es connecta el navegador; el port de l'amfitrió
8443 pot estar reenviat al 443 de la VM. No confondre l'amfitrió amb la VM.

Seguir el procediment de recuperació del manual en l'entorn separat i
comparar-ne els resultats amb la referència. Conservar les dades i la
configuració necessàries. Gravar Prova7 l'última, perquè la prova de
recuperació implica aturar i tornar a aixecar serveis.

## 3. Registre de resultats d'acceptació

Per a cada fila, afegiu mesura real, data, autor i enllaç a l'evidència.
Una prova bloquejada ha d'identificar el requisit previ que falta.

| ID | Data i executor | Resultat obtingut / mesures | Estat | Evidència o URL | Incidència i repetició |
|---|---|---|---|---|---|
| PA-01 | 09/12/2026 · Mario (VM) | Execució de referència en mode `bdg2`: 1.608,6 s (26,8 min, < 30 min); ingesta de 30 edificis i 526.320 files. Totes les etapes en estat `ok` (ingesta 5,7 s, variables 17,2 s, models 1.585,2 s, alertes 0,5 s). `estat_servei.sh` (10/12): api, tauler i proxy `running` i `healthy`; `/api/salut` amb `estat: ok`, versió 1.0.0 i dades disponibles; avisos del log només meteorològics i coneguts. Reproductibilitat: nova execució completa en mode `bdg2` a la mateixa VM el 10/12/2026 (fi a les 17:43:34 UTC): 26,5 min (ingesta 5,3 s, variables 17,0 s, models 1.565,3 s, alertes 0,5 s), totes les etapes `ok`, i resultats idèntics als del 09/12 (Ridge, 80,0 % d'edificis ASHRAE, mateixes medianes de les cinc famílies, 450.421 prediccions i 256 alertes). Instal·lació en entorn separat (11/12/2026, carpeta nova `~/EnerSight_prova` a la mateixa VM, amb els serveis de la instal·lació habitual aturats), seguint l'apartat 2 del manual: clon net de GitHub i `git checkout v1.0-tea4` (`2424c27`); `preparar_seguretat.sh localhost gestor` (certificat, usuari i clau nous); `docker compose build` (2,4 s: capes reutilitzades de la memòria cau de Docker de la VM). El primer `docker compose run --rm pipeline` s'atura en 2 s (codi 1) amb `PermissionError` a `/app/logs`; després de `sudo chown -R 1000:1000 data logs`, pipeline complet en 25 min 55 s (codi de sortida 0; ingesta 5,8 s, variables 17,0 s, models 1.527,4 s, alertes 0,6 s): 30 edificis, 526.320 files, 98,08 % vàlides, Ridge, 80,0 % d'edificis ASHRAE, 450.421 prediccions i 256 alertes (112 crítiques). `resum_prova.csv` i `seleccio_model.json` idèntics als de la referència (`diff`). `up -d` i `estat_servei.sh`: api, tauler i proxy `healthy` i `/api/salut` amb `estat: ok` i `dades_disponibles: true` | SUPERADA | Sortides de la VM del 10/12 i de l'11/12; [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA); `logs/darrera_execucio.json` | INC (11/12): els passos d'instal·lació del manual no incloïen els permisos de `data/` i `logs/` (Docker crea `logs/` com a root i el contenidor s'executa amb l'uid 1000). És la mateixa causa que INC-08. Corregit el manual d'administració: pas 1b de l'apartat 2 i fila nova a l'apartat 8 |
| PA-02 | 09/12/2026 · Mario (VM) | 98,1 % de registres vàlids a la ingesta. `informe_neteja.csv` (10/12): 30 edificis, completitud final mínima 0,9193, mediana 1,0000 i mitjana 0,9808; 0 edificis per sota de 0,90. API (`/api/edificis`, 10/12): edificis amb codis pseudonimitzats ED-001…, 0 aparicions de `id_original`; només es mostra el nom del lloc de BDG2 (`site_id`, p. ex. Bear), no l'identificador original de l'edifici. Correccions (`informe_neteja.csv`, suma dels 30 edificis, 526.320 files): 10.235 buits inicials; R1 negatius 0; R2 zeros sostinguts 0; R3 extrems 558 (4.606 hores de tirades conservades); R4 interpolats 669; R5 buits finals 10.124. Quadren: 10.235 + 558 − 669 = 10.124, i coincideixen amb els 10.124 objectius absents que avisa la validació de PA-03 (traçabilitat). Tauler i exportacions (10/12, amb el codi del tauler dins del seu contenidor, cercant els 30 identificadors originals de `map_ids`): 0 coincidències al selector d'edifici, a les taules i gràfics, a la pestanya Qualitat, als CSV exportables `enersight_alertes.csv` (256 alertes, 27 edificis) i `enersight_metriques.csv` (260 files) i als 9 fitxers de `data/informes/`; tots els codis segueixen el format ED-NNN | SUPERADA | Sortides de la VM del 10/12; [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) | — |
| PA-03 | 10/12/2026 · Mario (VM) i GitHub Actions | `prova_validacio.py` sobre les variables finals (526.320 files): 0 ERROR als originals (3 avisos coneguts); temperatura de 85 °C en 5 files detectada; 3 duplicats (edifici, hora) detectats. Resultat de l'script: SUPERADA, sense modificar dades. `test_pipeline_atura_models_si_variables_invalides` superada (dins de les 112 proves del contenidor i de la CI) | SUPERADA | Sortida de la VM del 10/12; [Actions](https://github.com/MarioPareja77/EnerSight/actions/runs/48537471617); vídeo Prova2: [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) | Cap |
| PA-04 | 09–10/12/2026 · execució de referència i comprovació de Mario (VM) | Famílies avaluades a tots els edificis: 4 (línia base, Ridge, Random Forest i XGBoost; ≥ 3) i Prophet en 10 edificis. Selecció per validació (`seleccio_model.json`: criteri mediana de CV(RMSE) de validació, desempat IQR): Ridge 14,51 % (IQR 15,34), XGBoost 15,63 %, Random Forest 16,57 %, Prophet 17,35 % (10 edificis), línia base 17,48 % → seleccionat Ridge. Prova (oct–des 2017): Ridge CV(RMSE) 17,23 %, NMBE −2,56 %, MAPE 11,89 %; 80,0 % d'edificis compleixen ASHRAE G14 (≥ 70 %, `objectiu_RNF01_assolit: true`). XGBoost és millor a la prova (13,46 %) però no es tria perquè el conjunt de prova no s'utilitza per seleccionar. Prophet: 40,0 % d'edificis ASHRAE, fora de la selecció. Resultats idèntics a les execucions del 09/12 i del 10/12 | SUPERADA | `seleccio_model.json`, `resum_validacio.csv`, `resum_prova.csv`; [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) | Cap |
| PA-05 | 09–10/12/2026 · execució de referència i comprovació de Mario (VM i navegador) | 256 alertes (112 crítiques) al període de prova amb els llindars per defecte. Edificis amb més alertes crítiques: ED-019 (20), ED-028 (16) i ED-001 (15). Deriva (`/api/models/resum`, 10/12): 4 edificis superen el llindar i s'han de reentrenar (ED-028, ED-009, ED-023 i ED-001). Sensibilitat (codi del tauler, model Ridge, durades 3 h i 6 h, crític 4σ): atenció 3σ → 256 alertes (112 crítiques); atenció 3,5σ → 207 alertes (113 crítiques). El total baixa en pujar el llindar; la crítica de més és coherent amb `detectar_alertes_edifici`: els episodis es delimiten amb el llindar d'atenció, i en pujar-lo un episodi crític llarg on el residu baixa momentàniament entre 3σ i 3,5σ es divideix en dos episodis, cadascun amb prou hores per sobre de 4σ. CSV exportat: 256 i 207 files, iguals al nombre d'alertes mostrades. Clics fins a una alerta crítica des de la pantalla inicial (després d'iniciar sessió, valors per defecte): 1 (pestanya Alertes; la taula ja mostra les alertes crítiques 🔴) ≤ 3 | SUPERADA | Sortides de la VM del 10/12; [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA); `alertes.csv` | Cap |
| PA-06 | 10/12/2026 · Mario (VM, `https://localhost/api`) | `GET /salut` sense clau → 200 (`estat: ok`, versió 1.0.0, `dades_disponibles: true`); `GET /edificis` amb clau → 200; `GET /edificis/ED-004/prediccions?inici=2017-10-02&fi=2017-10-02` → 200 (model ridge, 24 files horàries, `retallat: false`); `GET /edificis/ED-004/alertes?gravetat=critica` → 200 (`total: 0`: ED-004 no té alertes crítiques al període de prova; filtre coherent. Per a la gravació s'utilitza ED-019, l'edifici amb més alertes crítiques: 20); `GET /models/resum` → 200 (model seleccionat ridge i resum de prova idèntic a `resum_prova.csv`); `/edificis` sense clau → 401 i amb clau incorrecta → 401; `ED-999` (inexistent; la mostra té ED-001–ED-030) → 404; `gravetat=urgent` → 422. Cap resposta conté `id_original` (comprovat a PA-02). 429 i 503 no es proven al servei compartit, tal com preveu el pla | SUPERADA | Sortides de la VM del 10/12; [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) | INC: després de `docker compose restart dashboard api` el proxy queda `unhealthy` i retorna 502 perquè conserva les adreces internes antigues (mateixa causa que INC-12). Solució documentada al manual: `docker compose restart proxy`; després, totes les peticions responen correctament. Per a la gravació: reiniciar també el proxy i comprovar `/api/salut` abans de començar |
| PA-07 | 10/12/2026 · Mario (VM) i GitHub Actions | Contenidor: 112 superades, 0 fallides, 0 omeses. Workflow Proves EnerSight del commit `2424c27` (etiqueta `v1.0-tea4`): jobs Ubuntu i Windows (Python 3.11) en verd, 112 superades, cobertura conjunta M3/API/deriva del 89 % (≥ 60 %), informes de cobertura publicats com a artifacts dels dos jobs. Retorn del TEA3 (11/12/2026): s'afegeix la prova d'alineació horària entre meteorologia i consum (`tests/test_alineacio_horaria.py`, 7 casos); contenidor: 119 superades; workflow del commit `0722f30` (etiqueta `v1.0.1-tea4`, sense canvis a `src/`, `config.yaml` ni `docker/`): jobs Ubuntu i Windows en verd | SUPERADA | [Actions, execució 48537471617](https://github.com/MarioPareja77/EnerSight/actions/runs/48537471617); [Actions, execució 48694261164](https://github.com/MarioPareja77/EnerSight/actions/runs/48694261164); vídeo Prova6: [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) | Cap. Només avisos d'obsolescència de pandas/starlette, sense efecte en els resultats |
| PA-08 | 10/12/2026 · Mario (VM) | Seguretat: tauler sense credencials → 401 i amb credencials → 200; API sense clau → 401; `http://localhost/` → 301 cap a `https://localhost/`; capçaleres HSTS (max-age=31536000), `nosniff` i `X-Frame-Options: SAMEORIGIN`; només el proxy publica ports (80 i 443), api (8000) i tauler (8501) només a la xarxa interna (`docker compose ps`, `ss -tlnp`); tallafoc `ufw` actiu amb només OpenSSH, 80 i 443 (després de la correcció); `.env`, `.htpasswd` i certificats ignorats per Git i fora del repositori; contenidors amb l'usuari `enersight` (uid 1000), no root; `data/` muntat en només lectura a l'API (`touch` → `Read-only file system`). Recuperació automàtica: caiguda simulada del tauler (`kill -INT 1` dins del contenidor) → Docker el reinicia sol (RestartCount 0 → 2, dues caigudes) i torna a `healthy` en ≈ 30 s; els tres serveis sans. Recuperació manual: `docker compose down` i `up -d` sense tornar a executar el pipeline → els tres serveis `healthy`, `/api/salut` amb `dades_disponibles: true` i la mateixa execució del 09/12 (26,8 min, totes les etapes `ok`): es conserven les dades. Recuperació completa en entorn separat (11/12/2026, `~/EnerSight_prova`): còpia de `data/` i `logs/` amb `tar` (466 MB); `down`, esborrat de tot el contingut de `data/` (0 fitxers) i `up -d`: el tauler i el proxy arrenquen però `/api/salut` respon 500 (INC-13); restauració de la còpia, `up -d` i `restart proxy`: `/api/salut` amb `estat: ok` i `dades_disponibles: true`, api, tauler i proxy `healthy` (`docker compose ps`) i `resum_prova.csv` idèntic al de la referència. Seguretat al nou entorn: tauler sense credencials → 401, `http://localhost/` → 301 cap a `https://localhost/` i API sense clau → 401 | SUPERADA | [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) | INC: el tallafoc `ufw` de la VM conservava la regla 8501/tcp del TEA3 i no tenia les regles 80 i 443 del manual. El servei no quedava exposat (Docker no publica el 8501 i publica el 80/443 per la seva cadena) però la configuració no complia el manual. Corregida el 10/12 (Mario) amb les ordres de l'apartat 5 del manual: `ufw status` mostra només OpenSSH, 80/tcp i 443/tcp (IPv4 i IPv6). INC-13 (11/12): amb `data/` buida, `/api/salut` respon 500 en lloc de `dades_disponibles: false` (`OSError: [Errno 30] Read-only file system: '/app/data/processed'`): l'API carrega la configuració amb creació de carpetes i hi té `data/` en només lectura. Impacte: només amb pèrdua total de dades; l'API surt `unhealthy`, de manera que el monitoratge també avisa de l'error, i amb les dades restaurades funciona. Decisió: limitació coneguda, no es corregeix per la congelació del codi; documentada a l'apartat 8 del manual. Correcció proposada: `carregar_config(crear_directoris=False)` a `src/enersight/api/app.py` |
| PA-09 | Fins al 10/12/2026 · tots (3 usuaris externs per membre) | 12 qüestionaris SUS complets. Mitjana 70,0 (mínim 57,5, màxim 77,5); usabilitat bona segons el barem de referència | SUPERADA (mitjana ≥ 68) | Apartat 4 i qüestionari emplenat (`Questionari_SUS_EnerSight_Emplenat.docx`), document C | Temps i clics no mesurats en aquesta sessió (vegeu l'apartat 4) |

## 4. Qüestionari d'usabilitat SUS (PA-09)

### Procediment aplicat

Es va utilitzar la System Usability Scale (SUS) de Brooke (1996) sense
modificar: deu afirmacions fixes en l'ordre original, que alternen
afirmacions positives (senars) i negatives (parells), amb una escala Likert
d'1 (totalment en desacord) a 5 (totalment d'acord). L'única adaptació és
substituir "sistema" per "tauler".

Cada membre del grup va passar el qüestionari a tres persones externes al
projecte (12 usuaris, codis U01–U12; no se'n recull el nom). Abans de
respondre, cada usuari va fer aquestes tasques al tauler durant 2–5 minuts:

1. Consultar el consum d'un edifici.
2. Veure'n la predicció de consum.
3. Revisar les alertes actives.

Respecte a la preparació del 09/12 (2–3 persones amb tres tasques
cronometrades), el grup va ampliar la mostra a 12 usuaris i va simplificar les
tasques. En aquesta sessió no es van mesurar temps ni clics per tasca; el límit
de clics fins a una alerta crítica es comprova a PA-05.

### Afirmacions

| Ítem | Afirmació |
|---|---|
| P1 | Crec que m'agradaria fer servir aquest tauler amb freqüència. |
| P2 | He trobat el tauler innecessàriament complex. |
| P3 | He trobat el tauler fàcil d'utilitzar. |
| P4 | Crec que necessitaria l'ajuda d'una persona tècnica per poder-lo utilitzar. |
| P5 | Les diferents funcions del tauler estan ben integrades. |
| P6 | He trobat massa incoherències en el tauler. |
| P7 | Crec que la majoria de la gent aprendria a fer-lo servir molt ràpidament. |
| P8 | He trobat el tauler molt difícil de fer servir. |
| P9 | M'he sentit segur/a fent servir el tauler. |
| P10 | He hagut d'aprendre moltes coses abans de poder fer-lo servir. |

### Càlcul

Per participant amb les deu respostes vàlides:

- Ítems senars 1, 3, 5, 7 i 9: contribució = resposta − 1.
- Ítems parells 2, 4, 6, 8 i 10: contribució = 5 − resposta.
- **SUS = 2,5 × suma de les deu contribucions**, entre 0 i 100.

La puntuació SUS no és un percentatge de tasques completades. Una resposta
absent o fora d'1–5 fa que el qüestionari quedi incomplet; no s'imputa ni es
compta a la mitjana. Els 12 qüestionaris són complets.

### Respostes i puntuacions

El perfil i la franja d'edat són informatius i no intervenen en el càlcul.

| Usuari | Entrevistador/a | Perfil | Edat | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | Suma (0–40) | SUS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U01 | Mario | Tècnic/a | 31–50 | 3 | 3 | 4 | 3 | 3 | 2 | 3 | 2 | 3 | 3 | 23 | 57,5 |
| U02 | Mario | No tècnic/a | Més de 50 | 4 | 2 | 3 | 2 | 3 | 1 | 3 | 3 | 3 | 3 | 25 | 62,5 |
| U03 | Mario | Gestió energètica | 18–30 | 5 | 3 | 3 | 2 | 4 | 3 | 3 | 2 | 4 | 3 | 26 | 65,0 |
| U04 | Arnau | No tècnic/a | 31–50 | 4 | 1 | 5 | 3 | 4 | 2 | 3 | 3 | 3 | 3 | 27 | 67,5 |
| U05 | Arnau | Tècnic/a | 18–30 | 3 | 2 | 3 | 2 | 5 | 2 | 3 | 1 | 3 | 2 | 28 | 70,0 |
| U06 | Arnau | Gestió energètica | Més de 50 | 5 | 3 | 3 | 2 | 5 | 3 | 3 | 2 | 3 | 1 | 28 | 70,0 |
| U07 | Ian | No tècnic/a | 31–50 | 3 | 1 | 4 | 1 | 4 | 2 | 3 | 3 | 5 | 3 | 29 | 72,5 |
| U08 | Ian | Tècnic/a | 18–30 | 3 | 1 | 5 | 2 | 5 | 3 | 4 | 2 | 3 | 3 | 29 | 72,5 |
| U09 | Ian | No tècnic/a | Més de 50 | 3 | 1 | 3 | 2 | 5 | 2 | 3 | 1 | 4 | 2 | 30 | 75,0 |
| U10 | Ainoa | Gestió energètica | 31–50 | 4 | 3 | 5 | 1 | 4 | 3 | 5 | 1 | 3 | 3 | 30 | 75,0 |
| U11 | Ainoa | Tècnic/a | 18–30 | 5 | 2 | 5 | 3 | 4 | 3 | 5 | 2 | 4 | 2 | 31 | 77,5 |
| U12 | Ainoa | No tècnic/a | 31–50 | 5 | 3 | 3 | 2 | 4 | 3 | 5 | 1 | 3 | 1 | 30 | 75,0 |
| **Mitjana** | | | | 3,9 | 2,1 | 3,8 | 2,1 | 4,2 | 2,4 | 3,6 | 1,9 | 3,4 | 2,4 | 28,0 | **70,0** |

| Entrevistador/a | Usuaris | Mitjana SUS |
|---|---|---|
| Mario Pareja Nieto | U01–U03 | 61,7 |
| Arnau Guerra i González | U04–U06 | 69,2 |
| Ian Flores Fernández | U07–U09 | 73,3 |
| Ainoa Piudo Cabello | U10–U12 | 75,8 |
| **Total** | 12 usuaris | **70,0** |

### Resultat i decisió

| Indicador | Valor |
|---|---|
| Qüestionaris complets (n vàlid) | 12 de 12 |
| Mitjana SUS | **70,0** |
| Rang | 57,5 – 77,5 |
| Interpretació (Bangor, Kortum i Miller, 2009; Sauro, 2011) | Usabilitat bona (68–80), per sobre de la mitjana habitual de 68 |
| Comentaris lliures | No es van registrar al full de respostes |

El criteri del pla és mitjana SUS ≥ 68 amb almenys dos qüestionaris complets
de persones externes: **PA-09 superada**. Limitacions: mostra petita i de
conveniència (coneguts de cada membre) i sense mesura de temps ni clics per
tasca. Cap usuari no queda per sota de 50 (usabilitat no acceptable).

## 5. Relació de vídeos i preparació del document C

Gravació prevista de l'11 al 13/12. Els noms segueixen el format de
l'enunciat, amb guions baixos. Cada vídeo té narració d'àudio i dura
com a màxim 5 minuts; la suma màxima és 25 minuts.

| Nom del vídeo | Autor | Cobertura | Durada prevista | URL i durada reals |
|---|---|---|---|---|
| `TEA4_Prova1_EnerSight` | Mario | PA-01 i PA-02 | 3:30 | [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) (substituir per l'URL del screencast) |
| `TEA4_Prova2_EnerSight` | Arnau | PA-03 | 3:30 | [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) (substituir per l'URL del screencast) |
| `TEA4_Prova3_EnerSight` | Ian | PA-04 | 3:30 | [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) (substituir per l'URL del screencast) |
| `TEA4_Prova4_EnerSight` | Ainoa | PA-05 | 3:30 | [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) (substituir per l'URL del screencast) |
| `TEA4_Prova5_EnerSight` | Ian | PA-06 | 3:30 | [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) (substituir per l'URL del screencast) |
| `TEA4_Prova6_EnerSight` | Arnau | PA-07 | 3:30 | [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) (substituir per l'URL del screencast) |
| `TEA4_Prova7_EnerSight` | Mario | PA-08 | 3:30 | [Temporal: vídeo de la presentació](https://www.youtube.com/watch?v=_LVcendqxeA) (substituir per l'URL del screencast) |
| Total | — | PA-09 es documenta amb el registre SUS | 24:30 | PENDENT (suma de les durades reals) |

Marge previst fins al límit global: 30 segons. Cronometrar els vídeos
finals i ajustar-los si cal. Enllaçar cada prova del registre de resultats
amb el vídeo i el minut rellevant. Comprovar reproducció en navegador i
permisos amb una sessió sense el compte de l'autor.

Si es reutilitza una evidència del TEA3, identificar-la expressament i
justificar que mostra la mateixa versió final sense canvis rellevants.
Per a cada prova, el document C ha d'incloure requisit, procediment,
resultat esperat, resultat real, estat, autor i URL. Afegir PA-09 amb les
respostes i el càlcul SUS. No exportar una versió definitiva amb resultats
PENDENTS presentats com a superats.

La presentació narrada de l'apartat D és un lliurable diferent, narrat per
Mario i ja publicat a YouTube: https://www.youtube.com/watch?v=_LVcendqxeA. No s'inclou en els 25 minuts dels
screencasts d'aquest apartat. Mentre no es pugen els screencasts, els
enllaços d'aquest document marcats com a temporals apunten a aquest vídeo.

## 6. Control de versions

Comprovació tècnica de preparació del 09/12, en Windows/Python 3.11.5:
112 proves automàtiques superades, cap omesa i cobertura conjunta
M3/API/deriva del 89,44 %. Els informes locals són a `reports/`, exclosos
de Git. Inclou el bloqueig del pipeline davant variables invàlides en
directoris temporals. No és una execució de les proves d'acceptació de la
VM: tots els resultats de l'apartat 3 continuen pendents. El motor local de
Docker no estava disponible i no hi havia les taules finals a `data/`.

| Data | Canvi | Responsable |
|---|---|---|
| 09/12/2026 | Preparació de PA-01 a PA-09, procediments, registre de resultats, qüestionari SUS i relació d'evidències del document C. Sense resultats d'acceptació inventats. | Arnau |
| 10/12/2026 | Fitxa de l'entorn (apartat 1), resultats de PA-03, PA-07 i PA-09 i registre SUS amb 12 usuaris (apartat 4). | Mario |
| 10/12/2026 | Mesures de l'execució de referència a PA-01, PA-02, PA-04 i PA-05; enllaços temporals al vídeo de la presentació mentre no es pugen els screencasts. | Mario |
| 10/12/2026 | Comprovacions de seguretat de PA-08 i estat del servei a PA-01; hora d'inici de l'execució de referència. | Mario |
| 10/12/2026 | PA-02 superada: completitud, recomptes R1–R5 i absència d'identificadors originals al tauler, a l'API i a les exportacions. | Mario |
| 10/12/2026 | PA-01: segona execució completa a la VM amb resultats idèntics a la de referència (reproductibilitat). | Mario |
| 10/12/2026 | PA-06 superada: vuit casos de l'API amb els codis esperats; incidència del proxy després de reiniciar l'API. | Mario |
| 10/12/2026 | PA-04 superada (selecció per validació i ASHRAE); PA-05 amb sensibilitat, CSV i deriva comprovats. | Mario |
| 10/12/2026 | PA-05 superada: 1 clic fins a una alerta crítica. | Mario |
| 11/12/2026 | PA-01 i PA-08 superades: instal·lació i recuperació des de zero a `~/EnerSight_prova`, amb resultats idèntics a la referència; incidència de permisos (manual corregit) i INC-13. | Mario |
