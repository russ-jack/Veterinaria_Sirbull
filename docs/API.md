# Sirbull Pet API - Referencia Técnica

La API de Sirbull Pet está construida sobre **FastAPI**, lo cual significa que toda la documentación técnica (endpoints, esquemas de Pydantic, métodos HTTP y parámetros requeridos) se autogenera en tiempo real según el estándar OpenAPI.

## Acceso a la Documentación Swagger UI

1. Levanta el servidor backend (vía Docker o localmente `uvicorn main:app`).
2. Ingresa en tu navegador a:
   ```text
   http://localhost:8000/docs
   ```

## Cómo Autenticarse en Swagger
Para probar los endpoints protegidos, necesitarás un JWT (JSON Web Token):

1. En la parte superior derecha de la interfaz Swagger, pulsa el botón verde **Authorize**.
2. Ingresa un nombre de usuario (ej. `admin`) y su contraseña (ej. `admin123`). Deja los campos *client_id* y *client_secret* vacíos.
3. Haz clic en **Authorize**. FastAPI guardará el token en sesión y lo inyectará automáticamente en el header `Authorization: Bearer <token>` de todas tus peticiones subsiguientes.

## Endpoints Clave
- `POST /token`: Genera el JWT.
- `GET /api/stats`: Obtiene KPIs para el Dashboard.
- `GET /api/auditoria`: Muestra el Audit Log (Solo Administrador).
- `POST /api/ventas`: Genera una venta validando el stock de forma atómica.
