# Entorno de las pruebas de Python: la misma versión que trae Decky Loader 4.0.
FROM docker.io/library/python:3.14.8-slim-bookworm
COPY requirements-dev.txt /tmp/requirements-dev.txt
RUN pip install --no-cache-dir -r /tmp/requirements-dev.txt
WORKDIR /src
