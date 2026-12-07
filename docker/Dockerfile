# =============================================================================
# EnerSight · Imatge única per als contenidors pipeline, tauler i API (v1.0)
# Responsable: Mario Pareja Nieto (tasca 3.5 · desplegament a la VM)
# =============================================================================
FROM python:3.11-slim

# Dependències del sistema mínimes (compilador per a Prophet/cmdstan i tzdata)
RUN apt-get update \
 && apt-get install -y --no-install-recommends build-essential tzdata curl \
 && rm -rf /var/lib/apt/lists/*

# Usuari sense privilegis: els contenidors no s'executen com a root (seguretat)
RUN useradd --create-home --uid 1000 enersight
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=enersight:enersight config.yaml ./
COPY --chown=enersight:enersight src ./src
COPY --chown=enersight:enersight tests ./tests
COPY --chown=enersight:enersight scripts ./scripts

ENV PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1 \
    ENERSIGHT_CONFIG=/app/config.yaml

USER enersight
# L'ordre concreta la defineix docker-compose.yml per a cada servei
CMD ["python", "-m", "enersight.pipeline"]
