# Odoo Service Requests

A custom **Odoo 19** module for a field-service team: requests move from intake to
delivery, customers follow them from a self-service portal, and every change is
recorded in a read-only audit log.

Built as a portfolio project. The company, customers and data are invented
(Brightline Field Services).

## What it shows

**Customer portal** — `/my/requests`
- Customers see only their own company's requests (record rule), with sorting and filters
- Detail page with progress, work items, files, a downloadable PDF and a message thread
- New-request form with validation and up to 5 attachments of 10 MB each
- Portal users are read-only: requests are created on the server, and the customer
  always comes from the logged-in user, never from the form

**Branded PDF report** — QWeb + wkhtmltopdf
- Company header, customer block, work items with hours, progress bar, signature lines
- Table-based layout (wkhtmltopdf has no flexbox) and CSS scoped to this report

**Role-based access and audit trail**
- *Technician*: works on own and unassigned requests ("Assign to Me")
- *Manager*: sees everything, reassigns, cancels, reopens, deletes, reads the audit log
- Every restriction is enforced twice: hidden in the UI **and** checked again on the
  server, so RPC calls cannot bypass it
- `service.request.audit` records creation, field changes, assignments, status
  changes, work items and deletions with readable old/new values; nobody can edit
  it, and entries survive the deletion of the request
- `scripts/check_permissions.py` runs 13 server-side permission checks

## Screenshots

| | |
|---|---|
| ![Kanban](docs/screenshots/01-backend-kanban.png) | ![Form](docs/screenshots/02-backend-form.png) |
| ![Audit tab](docs/screenshots/03-backend-audit-tab.png) | ![Audit log](docs/screenshots/04-audit-log.png) |
| ![PDF](docs/screenshots/05-pdf-report.png) | ![Technician](docs/screenshots/06-technician-view.png) |
| ![Portal list](docs/screenshots/07-portal-list.png) | ![Portal detail](docs/screenshots/08-portal-detail.png) |
| ![Portal new request](docs/screenshots/09-portal-new-request.png) | |

Sample PDFs: [SR-0001](docs/SR-0001.pdf), [SR-0003](docs/SR-0003.pdf)

## Run it locally

Requires Docker. The helper scripts are PowerShell (Windows).

```
docker compose up -d
.\scripts\reset_db.ps1
```

Open http://localhost:8069. The demo users only exist in your local database:

| Login / password | Role | Sees |
|---|---|---|
| `admin` / `admin` | Manager | Everything, Cancel/Reopen, delete, Audit Log |
| `demo` / `demo` | Technician | Own and unassigned requests |
| `portal` / `portal` | Portal customer | http://localhost:8069/my/requests |

| Task | Command |
|---|---|
| Recreate the database with demo data | `.\scripts\reset_db.ps1` |
| Run the permission checks | `Get-Content scripts\check_permissions.py -Raw \| docker compose exec -T odoo odoo shell -d portfolio --no-http --db_host=db --db_user=odoo --db_password=odoo` |
| Render a PDF to `docs/` | `.\scripts\render_pdf.ps1 SR/0001` |
| Retake all screenshots | `.\scripts\screenshots.ps1` (Node 22+ and Chrome; headless, temporary profile) |
| Follow the logs | `docker compose logs -f odoo` |
| Stop / wipe everything | `docker compose down` / `docker compose down -v` |

Python and views reload on save (`--dev=reload,xml`).

## Odoo 19 notes learned along the way

- After upgrading the module from the command line, restart the server: the running
  process does not see new fields until it does.
- `"model"."field" field is undefined` in the browser after a restart is Odoo 19's
  client-side cache (IndexedDB): clear the site data or use a private window.
- A database created from the CLI stores `web.base.url` with that command's port, and
  PDFs render without styles. `reset_db.ps1` sets `report.url` to fix it.
- `t-out` with a falsy value drops the whole element: a `<textarea t-out="...">`
  disappears on an empty form unless you write `t-out="value or ''"`.
- Group-based record rules are OR-ed: a Manager group that implies Technician needs
  its own `[(1, '=', 1)]` rule to see everything.
- The portal chatter renders inside a shadow DOM and loads lazily.

## Layout

```
addons/service_request/
  controllers/portal.py      portal routes: list, detail (+PDF), new request
  models/                    service.request, work items, audit log
  report/                    QWeb PDF
  security/                  groups, record rules, ACLs
  views/                     backend views, portal templates
  demo/                      invented company, customers and requests
scripts/                     reset, PDF rendering, permission checks, screenshots
```

License: LGPL-3 (as declared in the module manifest).
