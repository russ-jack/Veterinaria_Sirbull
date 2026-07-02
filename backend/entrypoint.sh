#!/bin/bash
set -e

echo "Ejecutando inicialización de base de datos..."
python seed.py

echo "Iniciando servidor FastAPI..."
exec uvicorn main:app --host 0.0.0.0 --port 8000
