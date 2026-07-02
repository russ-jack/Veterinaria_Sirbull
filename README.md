# 🐾 Sirbull Pet Clinic - Sistema Integral de Gestión

![CI/CD](https://img.shields.io/badge/build-passing-brightgreen)
![Python 3.11](https://img.shields.io/badge/Python-3.11-blue)
![React 19](https://img.shields.io/badge/React-19-61dafb)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-00a393)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ed)
![License MIT](https://img.shields.io/badge/License-MIT-green)

Sirbull Pet es una plataforma **Enterprise-Grade** diseñada para modernizar y asegurar la gestión diaria de clínicas veterinarias. Cuenta con un robusto control de acceso basado en roles (RBAC), registro de auditoría, punto de venta (POS) y un dashboard analítico completo.

---

## 📸 Interfaz de Usuario
*(Sustituye estos placeholders por capturas de pantalla reales usando la app en local)*

| Dashboard y KPIs | Punto de Venta (POS) |
| :---: | :---: |
| `![Dashboard](docs/img/dashboard.png)` | `![Punto de Venta](docs/img/pos.png)` |
| **Historial Clínico** | **Registro de Auditoría** |
| `![Historial](docs/img/historial.png)` | `![Auditoría](docs/img/auditoria.png)` |

---

## 🛠 Tech Stack

| Capa | Tecnología |
| :--- | :--- |
| **Backend** | FastAPI, Python 3.11, Pydantic |
| **Base de Datos**| SQLite, SQLAlchemy (ORM) |
| **Seguridad** | JWT, Passlib, bcrypt |
| **Frontend** | React, Vite, TailwindCSS, Zustand (State), Recharts |
| **DevOps** | Docker, Docker Compose, Nginx, GitHub Actions |

---

## ✨ Features y Módulos
- [x] **Gestión de Clientes & Mascotas**: Historial médico, demografía y vinculación.
- [x] **Agenda de Citas**: Calendario, control de asistencias y cancelaciones.
- [x] **Historial Clínico**: Registro de vacunas y alertas automáticas de próximos vencimientos (15 días).
- [x] **Inventario Activo**: Control de stock, alertas de agotamiento y gestión de proveedores.
- [x] **Punto de Venta (Ventas)**: Descuento atómico de stock, carrito y cálculo de totales.
- [x] **Reportes Analíticos**: Gráficos generados mediante `recharts` conectados a agregaciones SQL.
- [x] **Seguridad RBAC**: Prevención perimetral y de endpoints por Perfil.
- [x] **Registro de Auditoría (Audit Log)**: Middleware interceptor para registrar trazabilidad (`POST/PUT/DELETE/LOGIN`).
- [x] **Exportación**: Formato PDF y automatización de tickets.

---

## 🔐 Matriz de Seguridad (RBAC)

| Módulo / Acción | Administrador | Veterinario | Recepcionista |
| :--- | :---: | :---: | :---: |
| **Login / Dashboard** | ✅ | ✅ | ✅ |
| **Ver Inventario** | ✅ | ✅ | ✅ |
| **Cobrar (Punto de Venta)**| ✅ | ❌ | ✅ |
| **Agregar Vacunas / Historial** | ✅ | ✅ | ❌ |
| **Borrar Citas o Clientes** | ✅ | ❌ | ❌ |
| **Ver Reportes Financieros** | ✅ | ✅ | ❌ |
| **Ver Registro de Auditoría** | ✅ | ❌ | ❌ |

---

## 🚀 Quick Start (Docker)

El proyecto está diseñado para funcionar _out-of-the-box_ sin necesidad de configurar lenguajes localmente, usando Docker.

1. **Clona el repositorio:**
   ```bash
   git clone https://github.com/tu-usuario/sirbull-pet.git
   cd sirbull-pet
   ```
2. **Levanta el ecosistema:**
   ```bash
   docker-compose up --build -d
   ```
3. **Abre la aplicación:**
   Navega en tu navegador a [http://localhost](http://localhost). ¡Listo!

### Credenciales DEMO (Auto-generadas en el primer inicio)
- **Admin**: `admin` / `admin123`
- **Veterinario**: `vet` / `vet123`
- **Recepcionista**: `recep` / `recep123`

---

## 📂 Estructura del Proyecto

```text
veterinaria/
├── backend/          # FastAPI + SQLAlchemy + SQLite
│   ├── main.py       # Endpoints REST y Middleware
│   ├── models.py     # Modelos ORM
│   ├── auth.py       # JWT + password hashing
│   ├── schemas.py    # Pydantic validators
│   ├── seed.py       # Datos demo
│   ├── tests/        # Suite pytest
│   └── requirements.txt
├── frontend/         # React + Vite + TailwindCSS
│   ├── src/
│   │   ├── pages/    # Páginas principales (Dashboard, Ventas, etc.)
│   │   ├── components/# Componentes aislados (RoleGate)
│   │   ├── store/    # Estado global Zustand
│   │   └── api/      # Configuración Axios interceptor
│   └── Dockerfile    # Multi-stage build (Node + Nginx)
├── docs/             # Manuales de Usuario, API y Deploy
├── docker-compose.yml# Orquestador del Ecosistema
└── README.md         # Documentación principal
```

---

## 📄 License
Este proyecto se encuentra bajo la licencia MIT. Eres libre de usarlo, modificarlo y desplegarlo.
