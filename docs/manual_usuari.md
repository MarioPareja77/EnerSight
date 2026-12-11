# Manual d'usuari del tauler EnerSight (v1.0)

Responsable: Ainoa Piudo Cabello · Grup DataMakers · TEA4

Aquest manual s'adreça al personal de manteniment i de gestió energètica dels edificis. No cal cap coneixement
tècnic: només un navegador web actual.

## 1. Accés

1. Obriu `https://<adreça-del-servidor>/` (us la facilitarà l'administrador).
2. Si el navegador avisa que el certificat no és de confiança, accepteu-lo (és un certificat propi del projecte).
3. Introduïu l'usuari i la contrasenya que us han donat.

![Quadre d'accés amb usuari i contrasenya](img/00_acces_login.png)

## 2. Barra lateral: què voleu veure

| Control | Per a què serveix |
|---|---|
| **Edifici** | Tria l'edifici (codi ED-001…, ús i lloc). Els noms reals no es mostren mai, per privadesa. Afecta les pestanyes *Consum i predicció* i *Models* (gràfics d'aquest edifici). |
| **Model** | Model de predicció. Per defecte, el que el sistema ha triat com a millor. Afecta el consum previst, les alertes i el seguiment de la deriva. |
| **Període** | Dies que voleu analitzar a la pestanya *Consum i predicció*. |
| **Sensibilitat de les alertes** | Llindar (en σ) i durada mínima (en hores) de les alertes d'atenció i crítiques. Com més alt, menys alertes. Els canvis s'apliquen a l'instant i no modifiquen les dades. El llindar crític ha de ser més gran que el d'atenció. |

## 3. Pestanyes

**Consum i predicció.** Quatre indicadors de l'edifici triat (consum real, consum previst, desviació en % i alertes,
amb les crítiques entre parèntesis) i el gràfic del consum real davant del previst. Les franges taronja són alertes
d'atenció i les vermelles, crítiques. A sota, el gràfic del residu mostra quantes σ s'allunya el consum de
l'esperat. Si l'edifici té alertes en el període, es llisten en una taula al final de la pestanya.

![Pestanya Consum i predicció](img/01_consum_prediccio.png)

**Alertes.** Totes les alertes del període de prova (octubre–desembre 2017), de tots els edificis, calculades amb el
model i la sensibilitat triats a la barra lateral. Cada fila indica l'edifici, l'ús, l'inici i la fi, les hores, la
gravetat, el tipus (excés de consum o consum inferior), la desviació màxima en σ i l'energia afectada en kWh.
Podeu filtrar per **gravetat** i per **edifici** (per defecte es mostren tots; traieu els que no us interessin) i
descarregar les alertes filtrades amb **⬇️ Exportar alertes (CSV)** per obrir-les amb un full de càlcul. El selector
d'edifici i el període de la barra lateral no s'hi apliquen: aquesta pestanya té el seu propi filtre d'edifici.

![Pestanya Alertes](img/02_alertes.png)

**Models.** Resum dels resultats de cada model al període de prova, compliment del criteri ASHRAE Guideline 14 i
comparació dels models per a l'edifici triat. Amb **⬇️ Exportar mètriques (CSV)** podeu descarregar les mètriques.

![Pestanya Models: resum i comparació de models](img/03_models_comparacio.png)

L'apartat **Seguiment de la deriva** indica si el model continua funcionant bé:

* Un **gràfic** mostra l'error diari (MAPE diari, barres) i la seva mitjana dels últims 30 dies (MAPE mòbil, línia)
  per a l'edifici triat, amb el llindar de reentrenament en vermell.
* Una **taula** resumeix tots els edificis: MAPE de validació, MAPE mòbil actual, llindar i si cal reentrenar.
* Un **missatge verd** indica que cap edifici supera el llindar. Si algun el supera, apareix un **avís groc** i cal
  demanar a l'administrador que torni a entrenar el model.

El llindar és el més gran entre el 20 % i 1,5 vegades el MAPE que el model tenia en la validació.

![Pestanya Models: seguiment de la deriva](img/04_models_deriva.png)

**Qualitat de dades.** Informe de la neteja de cada edifici (valors corregits, completitud) i de la validació de les
variables meteorològiques i de calendari. A la primera captura es veu l'informe de neteja per edifici i, a la segona,
la validació de variables. Si una comprovació surt com a **AVIS**, no és un error: indica una cosa a tenir en compte.

![Pestanya Qualitat de dades: informe de neteja](img/05_qualitat_dades.png)

![Pestanya Qualitat de dades: validació de variables](img/06_qualitat_validacio.png)

## 4. Com interpretar una alerta

| Gravetat | Condició (valors per defecte) | Què fer |
|---|---|---|
| 🟠 Atenció | Desviació > 3σ durant 3 hores o més | Revisar quan sigui possible (horaris, ocupació, esdeveniments) |
| 🔴 Crítica | Desviació > 4σ durant 6 hores o més | Revisar de seguida: climatització encesa de nit, avaria o canvi d'ús |

Un **excés de consum** vol dir que l'edifici ha gastat més del previst; un **consum inferior**, menys (per exemple,
un tancament no previst o un comptador aturat).

## 5. Preguntes freqüents

* **No veig cap dada.** L'administrador encara no ha executat el pipeline.
* **Les alertes canvien quan moc els controls.** És normal: la sensibilitat recalcula les alertes al moment.
* **A Qualitat de dades surt una comprovació amb «AVIS».** És normal: per exemple, el consum objectiu té valors absents que s'han de filtrar abans d'entrenar els models. No afecta l'ús del tauler.
* **Per què surten alertes durant les vacances de Nadal o d'estiu?** El model coneix els **festius oficials** del país
  (per exemple, el 25 de desembre) i els tracta com a dies no laborables. En canvi, no coneix les **vacances escolars**
  ni els tancaments propis de cada centre, perquè les dades de BDG2 no els informen. Durant aquests períodes el model
  espera un consum de dia laborable, l'edifici consumeix menys i apareixen alertes de consum inferior. No indiquen cap
  avaria: comproveu si el període coincideix amb vacances del centre.
* **Què vol dir «MAPE mòbil»?** És l'error mitjà del model en els últims 30 dies. Si creix molt respecte a quan es va
  validar el model, ja no s'ajusta bé al consum actual i convé tornar-lo a entrenar.
* **Puc fer servir les dades en un altre programa?** Sí: amb l'exportació CSV o, si en teniu una clau, amb l'API
  (`https://<servidor>/api/docs`).
