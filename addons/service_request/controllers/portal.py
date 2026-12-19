import base64

from markupsafe import Markup, escape

from odoo import http
from odoo.exceptions import AccessError, MissingError
from odoo.http import request

from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager

MAX_FILES = 5
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB por archivo


class ServiceRequestPortal(CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if "service_request_count" in counters:
            Request = request.env["service.request"]
            values["service_request_count"] = (
                Request.search_count([]) if Request.has_access("read") else 0
            )
        return values

    # ------------------------------------------------------------------ lista

    @http.route(["/my/requests", "/my/requests/page/<int:page>"], type="http", auth="user", website=True)
    def portal_my_requests(self, page=1, sortby="date", filterby="all", **kw):
        Request = request.env["service.request"]
        sortings = {
            "date": {"label": "Newest", "order": "id desc"},
            "name": {"label": "Reference", "order": "name"},
            "state": {"label": "Status", "order": "state, id desc"},
        }
        filters = {
            "all": {"label": "All", "domain": []},
            "open": {"label": "Open", "domain": [("state", "in", ("new", "in_progress"))]},
            "done": {"label": "Done", "domain": [("state", "=", "done")]},
        }
        sortby = sortby if sortby in sortings else "date"
        filterby = filterby if filterby in filters else "all"
        domain = filters[filterby]["domain"]

        count = Request.search_count(domain)
        pager = portal_pager(
            url="/my/requests",
            url_args={"sortby": sortby, "filterby": filterby},
            total=count,
            page=page,
            step=self._items_per_page,
        )
        requests = Request.search(
            domain, order=sortings[sortby]["order"], limit=self._items_per_page, offset=pager["offset"]
        )
        request.session["my_requests_history"] = requests.ids[:100]

        values = self._prepare_portal_layout_values()
        values.update({
            "requests": requests,
            "page_name": "service_request",
            "pager": pager,
            "default_url": "/my/requests",
            "searchbar_sortings": sortings,
            "sortby": sortby,
            "searchbar_filters": filters,
            "filterby": filterby,
        })
        return request.render("service_request.portal_my_requests", values)

    # ---------------------------------------------------------------- detalle

    @http.route(["/my/requests/<int:request_id>"], type="http", auth="public", website=True)
    def portal_my_request(self, request_id, access_token=None, report_type=None, download=False, **kw):
        try:
            request_sudo = self._document_check_access("service.request", request_id, access_token)
        except (AccessError, MissingError):
            return request.redirect("/my")

        if report_type in ("html", "pdf", "text"):
            return self._show_report(
                model=request_sudo,
                report_type=report_type,
                report_ref="service_request.action_report_service_request",
                download=download,
            )

        values = self._get_page_view_values(
            request_sudo, access_token, {
                "service_request": request_sudo,
                "page_name": "service_request",
                "attachments": request.env["ir.attachment"].sudo().search([
                    ("res_model", "=", "service.request"),
                    ("res_id", "=", request_sudo.id),
                ], order="id"),
                "created": kw.get("created"),
            }, "my_requests_history", False,
        )
        return request.render("service_request.portal_my_request", values)

    # ------------------------------------------------------- nueva solicitud

    @http.route(["/my/requests/new"], type="http", auth="user", website=True, methods=["GET"])
    def portal_new_request(self, **kw):
        values = self._prepare_portal_layout_values()
        values.update({
            "page_name": "service_request_new",
            "error": {},
            "form": {},
            "max_files": MAX_FILES,
            "max_mb": MAX_FILE_SIZE // (1024 * 1024),
        })
        return request.render("service_request.portal_new_request", values)

    @http.route(["/my/requests/new"], type="http", auth="user", website=True, methods=["POST"])
    def portal_new_request_submit(self, subject="", description="", priority="0", **kw):
        files = [f for f in request.httprequest.files.getlist("attachments") if f.filename]
        error = {}
        if not subject.strip():
            error["subject"] = "Please add a short subject."
        if len(files) > MAX_FILES:
            error["attachments"] = f"You can attach up to {MAX_FILES} files."
        payloads = []
        for f in files:
            data = f.read()
            if len(data) > MAX_FILE_SIZE:
                error["attachments"] = f"{f.filename} is larger than {MAX_FILE_SIZE // (1024 * 1024)} MB."
                break
            payloads.append((f.filename, f.mimetype, data))

        if error:
            values = self._prepare_portal_layout_values()
            values.update({
                "page_name": "service_request_new",
                "error": error,
                "form": {"subject": subject, "description": description, "priority": priority},
                "max_files": MAX_FILES,
                "max_mb": MAX_FILE_SIZE // (1024 * 1024),
            })
            return request.render("service_request.portal_new_request", values)

        partner = request.env.user.partner_id
        # El portal solo tiene lectura: la creacion va con sudo, pero el cliente
        # y el autor salen del usuario conectado, nunca del formulario.
        request_sudo = request.env["service.request"].sudo().create({
            "subject": subject.strip(),
            "description": escape(description).replace("\n", Markup("<br/>")) if description else False,
            "priority": priority if priority in ("0", "1", "2") else "0",
            "customer_id": partner.id,
            "user_id": False,
            "source": "portal",
        })
        attachments = request.env["ir.attachment"].sudo().create([{
            "name": name,
            "mimetype": mimetype,
            "datas": base64.b64encode(data),
            "res_model": "service.request",
            "res_id": request_sudo.id,
        } for name, mimetype, data in payloads])
        request_sudo.message_subscribe(partner_ids=partner.ids)
        request_sudo.message_post(
            body="Request submitted from the customer portal.",
            author_id=partner.id,
            message_type="comment",
            subtype_xmlid="mail.mt_comment",
            attachment_ids=attachments.ids,
        )
        return request.redirect(f"/my/requests/{request_sudo.id}?created=1")
