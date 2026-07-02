# Manual de Usuario - Sirbull Pet Clinic

Bienvenido a Sirbull Pet, el sistema integral de gestión para tu clínica veterinaria. Este manual está dividido según el Perfil de Usuario (Rol) que tengas asignado.

---

## 1. Perfil: Administrador 🛡️
El Administrador es el "dueño" del sistema. Tiene control total sobre la operativa, la seguridad y las métricas financieras.

### Características Exclusivas:
- **Gestión Total del Inventario:** Es el único perfil que puede eliminar productos o modificar su stock manualmente fuera de una venta.
- **Gestión de Clientes:** Puede eliminar registros de clientes que ya no aplican.
- **Auditoría:** (Nueva pestaña) Puede visualizar el registro completo de quién entró, quién modificó qué cosa y a qué hora. Ideal para control de calidad.
- **Reportes Financieros:** Acceso a gráficos interactivos y KPIs sobre las ventas y desempeño del negocio.

*(Espacio para Screenshot: Dashboard y Auditoría)*
`[🖼️ Placeholder: Screenshot de la pestaña Auditoría mostrando los logs]`

---

## 2. Perfil: Veterinario 🩺
El Veterinario tiene su enfoque en la salud animal. Su panel de control es clínico.

### Características y Permisos:
- **Historial Clínico y Vacunas:** Control total para agregar registros médicos y programar próximas dosis de vacunación.
- **Alertas de Vacunación:** En su Dashboard, los Vets verán los recordatorios urgentes para llamar a los dueños.
- **Restricciones de Ventas:** El Veterinario **puede ver** las ventas generadas (para saber qué insumos se usaron o cobraron) pero **no puede** cobrar nuevas ventas. Esto separa lo clínico de lo financiero.
- **Gestión de Citas:** Puede ver, crear y cancelar citas (borrarlas físicamente).

*(Espacio para Screenshot: Alertas de Vacunación)*
`[🖼️ Placeholder: Screenshot del Historial Clínico de una Mascota]`

---

## 3. Perfil: Recepcionista 📞
El Recepcionista es la primera cara que el cliente ve y quien gestiona el flujo diario.

### Características y Permisos:
- **Gestión de Citas (Agenda):** Puede crear nuevas citas y marcar el estado como "Cancelada", pero no borrarlas físicamente de la base de datos (seguridad antierror).
- **Registro de Clientes:** Puede ingresar nuevos clientes y mascotas al padrón.
- **Punto de Venta (Cobros):** Tiene acceso completo para cobrar productos, medicinas y consultas, descontando el stock automáticamente en tiempo real.
- **Restricciones:** No puede ver reportes financieros y no tiene acceso al panel de Auditoría. No puede borrar productos del inventario ni modificar historiales médicos.

*(Espacio para Screenshot: Punto de Venta)*
`[🖼️ Placeholder: Screenshot del carrito de compras y Punto de Venta]`
