# Pla de proves d'acceptació i qüestionari d'usabilitat (TEA4)

Projecte EnerSight · Grup DataMakers

Responsable de coordinació: Arnau Guerra i González

Preparació: 09/12/2026 · Execució prevista: 10–11/12/2026

## 1. Abast, versió i registre

Aquest pla concreta les proves PA-01 a PA-09 de la planificació del TEA4.
Serveix per executar-les, recollir resultats reals i preparar el document C
(`TEA4_C_EnerSight.pdf`). Els identificadors de requisits segueixen la
planificació facilitada; abans del tancament s'han de contrastar amb la
memòria definitiva i registrar qualsevol canvi de criteri acordat pel grup.

**Estat inicial: totes les proves d'acceptació estan PENDENTS.** Les proves
automàtiques locals i les dades sintètiques ajuden a preparar-les; no
substitueixen la validació del desplegament final ni les respostes d'usuaris.
Les xifres del README o de guies anteriors tampoc són resultats d'aquesta acta.

Abans de començar, completeu aquesta fitxa i conserveu-la amb les evidències:

| Dada | Valor real a registrar |
|---|---|
| Commit complet de la versió provada (`git rev-parse HEAD`) | PENDENT |
| Etiqueta final (`v1.0-tea4`, quan existeixi) | PENDENT |
| VM, sistema, CPU, RAM i versions de Docker/Compose/Python | PENDENT |
| URL del tauler i de l'API; accés directe o NAT amb reenviament | PENDENT |
| Mode de dades (`bdg2` o `demo`), mostra i interval temporal | PENDENT |
| Data i hora de l'execució de referència | PENDENT |
| Còpia dels informes i del resum d'execució utilitzats | PENDENT |
| Model seleccionat i llindars d'alerta/deriva | PENDENT |
| Participants, responsable i data de cada prova | PENDENT |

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
| PA-01 | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT |
| PA-02 | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT |
| PA-03 | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT |
| PA-04 | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT |
| PA-05 | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT |
| PA-06 | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT |
| PA-07 | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT |
| PA-08 | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT |
| PA-09 | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT |

## 4. Qüestionari d'usabilitat SUS (PA-09)

Realització prevista el 10/12 amb 2–3 persones externes al desenvolupament.
Identificar-les amb codis U01–U03; no cal recollir-ne el nom complet.
Obtenir la seva conformitat abans de gravar veu o pantalla. El moderador
observa i registra l'ajuda; les respostes les dona cada participant.

### Preparació i tasques

Preparar una sessió autenticada, model seleccionat i llindars per defecte
(atenció 3σ/3 hores; crítica 4σ/6 hores), amb els filtres inicials anotats.
Comprovar abans que ED-004 té una alerta crítica; si no, acordar i anotar
un edifici amb alerta i utilitzar-lo per a tots els participants.

1. **T1:** trobar la darrera alerta crítica de l'edifici acordat i indicar
   inici, durada i si és excés o defecte de consum.
2. **T2:** canviar el llindar d'atenció a 3,5σ, mantenir el crític a 4σ i
   les durades, i indicar el recompte d'alertes amb els filtres establerts.
3. **T3:** exportar a CSV les alertes filtrades i localitzar el fitxer descarregat.

Mesurar cada tasca des que s'acaba de llegir fins que la persona dona el
resultat o desisteix. Comptar clics de ratolí o activacions equivalents
de controls, incloent obertura de pestanyes i filtres; anotar per separat
l'escriptura i els passos que requereixin ajuda. Fixar el mateix punt de
partida per a tothom, registrar-lo i conservar els recomptes reals.

| Participant | Data | Punt inicial, edifici i filtres | T1: èxit / segons / clics | T2: èxit / segons / clics | T3: èxit / segons / clics | Ajuda i observacions |
|---|---|---|---|---|---|---|
| U01 | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT |
| U02 | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT |
| U03 (si participa) | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT | PENDENT |

### Afirmacions i respostes

Després de les tasques, valorar cada afirmació d'**1 (gens d'acord)** a
**5 (totalment d'acord)**. No deixar respostes buides ni suggerir puntuacions.

| Ítem | Afirmació adaptada al tauler | U01 | U02 | U03 |
|---|---|---|---|---|
| 1 | Crec que m'agradaria fer servir aquest tauler sovint. | — | — | — |
| 2 | He trobat el tauler innecessàriament complex. | — | — | — |
| 3 | He trobat el tauler fàcil d'utilitzar. | — | — | — |
| 4 | Crec que necessitaria l'ajuda d'una persona tècnica per fer-lo servir. | — | — | — |
| 5 | Les diferents funcions del tauler estan ben integrades. | — | — | — |
| 6 | He trobat massa incoherències al tauler. | — | — | — |
| 7 | Crec que la majoria de la gent aprendria a fer-lo servir de pressa. | — | — | — |
| 8 | He trobat el tauler molt feixuc d'utilitzar. | — | — | — |
| 9 | M'he sentit segur/a fent-lo servir. | — | — | — |
| 10 | He hagut d'aprendre moltes coses abans de poder-lo fer servir. | — | — | — |

### Càlcul i decisió

Per participant amb les deu respostes vàlides:

- Ítems senars 1, 3, 5, 7 i 9: contribució = resposta − 1.
- Ítems parells 2, 4, 6, 8 i 10: contribució = 5 − resposta.
- **SUS = 2,5 × suma de les deu contribucions**, entre 0 i 100.

La puntuació SUS no és un percentatge de tasques completades. Comprovació
aritmètica d'exemple, sense correspondre a cap participant: deu respostes
iguals a 3 donen SUS = 50. Una resposta absent o fora d'1–5 fa que el
qüestionari quedi incomplet; no s'imputa ni es compta a la mitjana.

| Participant | Qüestionari complet | Suma de contribucions (0–40) | SUS (0–100) | Comentari principal |
|---|---|---|---|---|
| U01 | PENDENT | PENDENT | PENDENT | PENDENT |
| U02 | PENDENT | PENDENT | PENDENT | PENDENT |
| U03 (si participa) | PENDENT | PENDENT | PENDENT | PENDENT |
| Resum | n vàlid: PENDENT | — | Mitjana: PENDENT | Rang i incidències: PENDENT |

El criteri del pla és mitjana SUS ≥ 68 amb almenys dos qüestionaris
complets de persones externes. Conservar les puntuacions individuals,
temps, clics i problemes encara que la mitjana superi el llindar.
Amb 2–3 persones és una comprovació exploratòria; documentar les limitacions
i les millores proposades. El límit de clics de PA-05 es registra per separat.

## 5. Relació de vídeos i preparació del document C

Gravació prevista de l'11 al 13/12. Els noms segueixen el format de
l'enunciat, amb guions baixos. Cada vídeo té narració d'àudio i dura
com a màxim 5 minuts; la suma màxima és 25 minuts.

| Nom del vídeo | Autor | Cobertura | Durada prevista | URL i durada reals |
|---|---|---|---|---|
| `TEA4_Prova1_EnerSight` | Mario | PA-01 i PA-02 | 3:30 | PENDENT |
| `TEA4_Prova2_EnerSight` | Arnau | PA-03 | 3:30 | PENDENT |
| `TEA4_Prova3_EnerSight` | Ian | PA-04 | 3:30 | PENDENT |
| `TEA4_Prova4_EnerSight` | Ainoa | PA-05 | 3:30 | PENDENT |
| `TEA4_Prova5_EnerSight` | Ian | PA-06 | 3:30 | PENDENT |
| `TEA4_Prova6_EnerSight` | Arnau | PA-07 | 3:30 | PENDENT |
| `TEA4_Prova7_EnerSight` | Mario | PA-08 | 3:30 | PENDENT |
| Total | — | PA-09 es documenta amb el registre SUS | 24:30 | PENDENT |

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

La presentació narrada d'uns 15 minuts de l'apartat D és un lliurable
diferent; la planificació n'assigna la narració a Mario i el muntatge a
Ainoa. No s'inclou en els 25 minuts dels screencasts d'aquest apartat.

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
