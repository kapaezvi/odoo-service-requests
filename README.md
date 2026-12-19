# Odoo Portfolio

Odoo 19 Community local para construir los ejemplos del portafolio de Upwork.
Separado por completo del código del trabajo: aquí no se copia nada de él.

## Capturas

Empresa y clientes inventados (Brightline Field Services). Se regeneran con
`.\scripts\screenshots.ps1`: base limpia + un día de actividad simulada + 9 capturas.

| | |
|---|---|
| ![Kanban](docs/screenshots/01-backend-kanban.png) | ![Form](docs/screenshots/02-backend-form.png) |
| ![Audit tab](docs/screenshots/03-backend-audit-tab.png) | ![Audit log](docs/screenshots/04-audit-log.png) |
| ![PDF](docs/screenshots/05-pdf-report.png) | ![Technician](docs/screenshots/06-technician-view.png) |
| ![Portal list](docs/screenshots/07-portal-list.png) | ![Portal detail](docs/screenshots/08-portal-detail.png) |
| ![Portal new request](docs/screenshots/09-portal-new-request.png) | |

## Arrancar

1. Abrir Docker Desktop y esperar a que diga "Engine running".
2. En esta carpeta:
   ```
   docker compose up -d
   ```
3. Abrir http://localhost:8069

La base `portfolio` ya existe, con datos demo y el módulo instalado.
Usuario local: `admin` / contraseña `admin` (solo vive en esta computadora;
si algún día la expones a internet, cámbiala primero).

Usuarios de prueba:

| Login / contraseña | Perfil | Qué ve |
|---|---|---|
| `admin` / `admin` | Manager | Todo, Cancel/Reopen, borrar, Audit Log |
| `demo` / `demo` (Marc Demo) | Technician | Sus solicitudes y las libres; "Assign to Me" |
| `portal` / `portal` (Joel Willis) | Cliente del portal | http://localhost:8069/my/requests |

Probar los permisos contra el servidor (13 casos, deshace todo al terminar):
```
Get-Content scripts\check_permissions.py -Raw | docker compose exec -T odoo odoo shell -d portfolio --no-http --db_host=db --db_user=odoo --db_password=odoo
```

Recrear la base desde cero (borra todo lo que tenga): `.\scripts\reset_db.ps1`

Para un módulo nuevo: activar el modo desarrollador
(http://localhost:8069/odoo?debug=1) → Apps → **Update Apps List**.

## Día a día

| Acción | Comando |
|---|---|
| Parar | `docker compose down` |
| Ver logs | `docker compose logs -f odoo` |
| Actualizar el módulo tras cambiar campos | `docker compose exec odoo odoo -u service_request -d portfolio --stop-after-init --db_host=db --db_user=odoo --db_password=odoo` y luego `docker compose restart odoo` |
| Borrar todo y empezar de cero | `docker compose down -v` |

Python y vistas se recargan solos al guardar (`--dev=reload,xml`).

**Ver el PDF sin abrir el navegador:** `.\scripts\render_pdf.ps1 SR/0001`
actualiza el módulo, reinicia Odoo y deja el PDF en `docs\SR-0001.pdf`.

**Trampas conocidas:**
- Tras actualizar el módulo desde la terminal hay que reiniciar Odoo
  (`docker compose restart odoo`): el servidor en marcha no ve los campos nuevos.
- Si el navegador dice `"service.request"."x" field is undefined` con el servidor
  ya reiniciado, es la caché de Odoo 19 en el navegador: borrar los datos del sitio
  localhost:8069 (o abrir en incógnito).
- Una base creada por terminal guarda `web.base.url` con el puerto de ese comando y
  el PDF sale sin estilos. `reset_db.ps1` ya fija `report.url = http://localhost:8069`.
- El chatter del portal vive en un shadow DOM y carga tarde: en pruebas automáticas
  no se encuentra con selectores normales.
- Tras recrear la base, el primer login da 400 (cookie de la base vieja): repetirlo.

## Módulos

- `addons/service_request`: solicitudes de servicio (kanban, lista, formulario,
  chatter, secuencia SR/0001). Es la base para los 3 ejemplos del portafolio:
  1. Portal del cliente con subida de archivos (hecho): `/my/requests` lista con
     filtros y orden, detalle con progreso, archivos, PDF y chatter; formulario
     de nueva solicitud con validación y hasta 5 archivos de 10 MB. Cada cliente
     solo ve las solicitudes de su empresa (regla de registro).
  2. Reportes PDF (QWeb) (hecho)
  3. Permisos por perfil + bitácora de auditoría (hecho): Technician y Manager con
     ACL, reglas de registro y candados en el servidor (la vista oculta, el método
     comprueba). La bitácora `service.request.audit` es de solo lectura para todos,
     guarda valores legibles y sobrevive al borrado de la solicitud.
