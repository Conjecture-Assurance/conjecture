# Conjecture console + CLI with the platform store (PostgreSQL). Build from the package root:
#   docker build -f deploy/Dockerfile -t conjecture .
FROM python:3.12-slim
WORKDIR /opt/conjecture
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir ".[platform]"
ENV PYTHONDONTWRITEBYTECODE=1
EXPOSE 8765
# Migrate, apply the project's Git sources, then serve. A failed sync is reported, not fatal:
# the Registry sources page shows the problems.
CMD ["sh", "-c", "conjecture db upgrade && (conjecture registry sync || echo 'registry sync failed') && exec conjecture ui --host 0.0.0.0 --allow-network --port 8765 --no-browser"]
