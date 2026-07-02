# Manual de Despliegue (Docker)

El ecosistema de Sirbull Pet está contenerizado y orquestado mediante **Docker Compose**. La arquitectura consta de:
1. **Frontend (Nginx):** Sirve la aplicación de React compilada y actúa como Reverse Proxy (`/api` redirige al backend).
2. **Backend (FastAPI):** Lógica de negocio y conexión a base de datos.
3. **Persistencia (SQLite Volume):** Un volumen montado para garantizar que la base de datos no se pierda entre reinicios.

## Requisitos Previos
- Docker Desktop (en Windows/Mac) o Docker Engine (en Linux).
- Docker Compose.

## Instrucciones de Despliegue Local / Producción

1. Abre una terminal en la raíz del proyecto (donde está el archivo `docker-compose.yml`).
2. Ejecuta el comando de construcción y arranque:
   ```bash
   docker-compose up --build -d
   ```
   *(El flag `-d` o detached permite que se ejecute en segundo plano)*.

3. **Verificación:**
   - Frontend accesible en: `http://localhost/` (o el dominio configurado).
   - Backend interno operando en el puerto `8000` del network de Docker.

## Persistencia de Datos
Los datos residen en un volumen nombrado `sirbull_db_data`. Si deseas destruir la base de datos completamente y reiniciar de cero, debes apagar los contenedores y eliminar el volumen:
```bash
docker-compose down -v
```

## Seed Automático (Entrypoint)
El contenedor del backend ejecuta `entrypoint.sh` antes de levantar `uvicorn`. Este script verifica si el archivo `veterinaria.db` existe; si no existe, ejecuta automáticamente `seed.py` para inyectar usuarios (Admin, Recepcionista, Veterinario) y productos por defecto.
