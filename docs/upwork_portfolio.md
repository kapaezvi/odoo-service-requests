# Upwork portfolio texts

Copy each block into Upwork → Profile → Portfolio → Add project.
Images are in `docs/screenshots/`; the first one listed becomes the thumbnail.

---

## Project 1

**Title**
Odoo 19 Customer Portal with File Uploads

**Description**
Self-service customer portal for a field-service company, built as a custom Odoo 19 module. Customers log in, see only their own company's requests, follow progress, download a branded PDF and message the team. New requests accept up to 5 files. Security first: portal users get read-only access plus a record rule, and requests are created on the server, so no customer can file on behalf of another company. Demo project with invented data.

**Skills**
Odoo, Python, QWeb, PostgreSQL, Web Portal Development

**Images (in this order)**
08-portal-detail.png, 09-portal-new-request.png, 07-portal-list.png

---

## Project 2

**Title**
Branded PDF Reports in Odoo (QWeb)

**Description**
Service summary PDF generated from Odoo 19 with QWeb and wkhtmltopdf: company header and logo, customer block, work items with hours, a progress bar and signature lines. One click from the form, and customers can download it from the portal too. Built with a table-based layout (wkhtmltopdf has no flexbox) and scoped CSS, so the report doesn't inherit Odoo's default table borders. Demo project with invented data.

**Skills**
Odoo, QWeb, Python, CSS, PDF Generation

**Images (in this order)**
05-pdf-report.png, 02-backend-form.png

---

## Project 3

**Title**
Role-Based Access and Audit Trail in Odoo

**Description**
Two roles for a service team in Odoo 19. Technicians work on their own and unassigned requests; Managers assign, cancel and delete. Every restriction is enforced twice: hidden in the interface and checked again on the server, so API calls can't bypass it. A read-only audit log records who changed what, with readable old and new values, and survives record deletion. Covered by 13 automated server-side permission checks. Demo project with invented data.

**Skills**
Odoo, Python, Access Control, PostgreSQL, ERP Software

**Images (in this order)**
04-audit-log.png, 06-technician-view.png, 03-backend-audit-tab.png, 01-backend-kanban.png
