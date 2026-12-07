# Guia de l'API REST d'EnerSight (RF14)

Responsables: Ian Flores Fernández (`api/app.py`) i Ainoa Piudo Cabello (`api/servei.py`) · TEA4

L'API dona accés de només lectura a les prediccions, a les alertes i al resum dels models, perquè altres
aplicacions (per exemple, un sistema de gestió d'edificis) puguin fer servir els resultats sense entrar al tauler.

## Punts d'accés

| Mètode i ruta | Clau | Resposta |
|---|---|---|
| `GET /api/salut` | no | `{"estat": "ok", "versio": "1.0.0", "dades_disponibles": true}` |
| `GET /api/edificis` | sí | Llista d'edificis (sense identificadors originals) |
| `GET /api/edificis/{id}/prediccions?inici=AAAA-MM-DD&fi=AAAA-MM-DD&model=ridge` | sí | Sèrie horària real, predicció i residu (màxim 5.000 files; `retallat: true` si n'hi ha més) |
| `GET /api/edificis/{id}/alertes?gravetat=critica` | sí | Alertes de l'edifici |
| `GET /api/models/resum` | sí | Mètriques del conjunt de prova, model seleccionat i edificis amb deriva |

Documentació interactiva (OpenAPI): `https://<IP-VM>/api/docs`.

## Exemples

```bash
CLAU=$(grep ENERSIGHT_API_KEY .env | cut -d= -f2)
curl -k https://localhost/api/salut
curl -k -H "X-API-Key: $CLAU" https://localhost/api/edificis
curl -k -H "X-API-Key: $CLAU" "https://localhost/api/edificis/ED-004/prediccions?inici=2017-10-02&fi=2017-10-02"
curl -k -H "X-API-Key: $CLAU" "https://localhost/api/edificis/ED-004/alertes?gravetat=critica"
```

## Codis d'error

| Codi | Quan |
|---|---|
| 401 | Falta la capçalera `X-API-Key` o la clau és incorrecta |
| 404 | L'edifici no existeix |
| 422 | Paràmetre no vàlid (format d'edifici, data, model o gravetat) |
| 429 | S'ha superat el límit de peticions del proxy (10/s) |
| 503 | L'API no té clau configurada o el pipeline encara no ha generat resultats |

## Disseny

* `servei.py` conté la lògica i reutilitza `dashboard/dades.py`: el tauler i l'API sempre mostren les mateixes xifres.
* `app.py` només tradueix HTTP ↔ servei i aplica la seguretat.
* Proves: `tests/test_api.py` (servei sense servidor i aplicació HTTP amb `TestClient`).
