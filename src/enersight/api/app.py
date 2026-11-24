"""
EnerSight · API REST de prediccions (RF14) — ESQUELET, PENDENT DEL TEA4
=======================================================================
Responsables: Ian Flores Fernández i Ainoa Piudo Cabello

Estat: aquest requisit és de prioritat C (desitjable). A la reunió del 15/11/2026
es va acordar ajornar-lo al TEA4 per prioritzar els requisits M (canvi CC-06).
Aquí queda definit el contracte que s'implementarà, perquè el tauler i l'API
comparteixin les mateixes funcions (dashboard/dades.py i models/prediccio.py).

Punts d'accés previstos (FastAPI, tercer contenidor 'enersight-api', port 8000):

    GET /salut                                  -> estat del servei
    GET /edificis                               -> llista d'edificis (sense id originals)
    GET /edificis/{id}/prediccions?inici&fi     -> sèrie real / predicció / residu
    GET /edificis/{id}/alertes?gravetat         -> alertes de l'edifici
    GET /models/resum                           -> mètriques del conjunt de prova

TODO (TEA4):
    [ ] Afegir fastapi i uvicorn a requirements.txt
    [ ] Implementar els punts d'accés reutilitzant dashboard.dades
    [ ] Autenticació bàsica per clau d'API (variable d'entorn, mai al codi)
    [ ] Proves amb TestClient i servei a docker-compose.yml
"""

from __future__ import annotations

PUNTS_ACCES_PREVISTOS = [
    ("GET", "/salut"),
    ("GET", "/edificis"),
    ("GET", "/edificis/{building_id}/prediccions"),
    ("GET", "/edificis/{building_id}/alertes"),
    ("GET", "/models/resum"),
]


def crear_app():  # pragma: no cover - pendent del TEA4
    raise NotImplementedError("L'API REST (RF14) s'implementarà al TEA4")
