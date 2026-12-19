from odoo import api, fields, models
from odoo.exceptions import AccessError

MANAGER_GROUP = "service_request.group_manager"

# Campos cuyo cambio queda en la bitacora, con el tipo de accion que se registra.
AUDITED_FIELDS = {
    "subject": "update",
    "customer_id": "update",
    "priority": "update",
    "due_date": "update",
    "user_id": "assign",
    "state": "state",
}


class ServiceRequest(models.Model):
    _name = "service.request"
    _description = "Service Request"
    _inherit = ["portal.mixin", "mail.thread", "mail.activity.mixin"]
    _order = "priority desc, id desc"
    # Los clientes del portal solo tienen lectura, pero deben poder escribir en el chatter.
    _mail_post_access = "read"

    name = fields.Char(
        string="Reference", required=True, copy=False, readonly=True, default="New"
    )
    subject = fields.Char(tracking=True)
    source = fields.Selection(
        [("internal", "Internal"), ("portal", "Customer Portal")], default="internal", readonly=True
    )
    customer_id = fields.Many2one("res.partner", string="Customer", required=True, tracking=True)
    user_id = fields.Many2one(
        "res.users", string="Assigned To", default=lambda self: self.env.user, tracking=True
    )
    description = fields.Html()
    priority = fields.Selection(
        [("0", "Normal"), ("1", "High"), ("2", "Urgent")], default="0"
    )
    state = fields.Selection(
        [
            ("new", "New"),
            ("in_progress", "In Progress"),
            ("done", "Done"),
            ("cancelled", "Cancelled"),
        ],
        default="new",
        required=True,
        tracking=True,
        group_expand="_group_expand_states",
    )
    due_date = fields.Date(tracking=True)
    line_ids = fields.One2many("service.request.line", "request_id", string="Work Items")
    total_hours = fields.Float(compute="_compute_progress", store=True)
    progress = fields.Float(compute="_compute_progress", store=True, help="Percent of work items done")
    audit_ids = fields.One2many("service.request.audit", "request_id", string="Audit Log", readonly=True)
    is_manager = fields.Boolean(compute="_compute_is_manager")

    @api.depends("line_ids.hours", "line_ids.is_done")
    def _compute_progress(self):
        for request in self:
            lines = request.line_ids
            request.total_hours = sum(lines.mapped("hours"))
            done = len(lines.filtered("is_done"))
            request.progress = (done / len(lines) * 100) if lines else 0.0

    @api.depends_context("uid")
    def _compute_is_manager(self):
        is_manager = self.env.user.has_group(MANAGER_GROUP)
        for request in self:
            request.is_manager = is_manager

    # ------------------------------------------------------------- permisos

    def _is_privileged(self):
        """sudo (portal, crons) o Manager."""
        return self.env.su or self.env.user.has_group(MANAGER_GROUP)

    def _check_assignment(self, new_user_id):
        """Un tecnico solo puede tomar una solicitud libre para si mismo.

        La vista ya oculta el campo, pero el candado va aqui: un boton o una
        llamada RPC pueden saltarse la vista.
        """
        if self._is_privileged():
            return
        for request in self:
            taking_free_one = not request.user_id and new_user_id == self.env.uid
            if not taking_free_one:
                raise AccessError(self.env._("Only a Service Request Manager can reassign requests."))

    def _check_manager(self, action_label):
        if not self._is_privileged():
            raise AccessError(self.env._("Only a Service Request Manager can %s.", action_label))

    # ----------------------------------------------------------------- CRUD

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("service.request") or "New"
            if vals.get("user_id") and vals["user_id"] != self.env.uid and not self._is_privileged():
                raise AccessError(self.env._("Only a Service Request Manager can assign requests to others."))
        requests = super().create(vals_list)
        self.env["service.request.audit"]._log(requests, "create")
        return requests

    def write(self, vals):
        if "user_id" in vals:
            self._check_assignment(vals["user_id"])
        if vals.get("state") == "cancelled":
            self._check_manager(self.env._("cancel requests"))

        tracked = [f for f in AUDITED_FIELDS if f in vals]
        before = {req.id: {f: req._audit_value(f) for f in tracked} for req in self} if tracked else {}
        res = super().write(vals)
        if tracked:
            Audit = self.env["service.request.audit"]
            for req in self:
                for fname in tracked:
                    old, new = before[req.id][fname], req._audit_value(fname)
                    if old != new:
                        Audit._log(req, AUDITED_FIELDS[fname], self._fields[fname].string, old, new)
        return res

    def unlink(self):
        self._check_manager(self.env._("delete requests"))
        self.env["service.request.audit"]._log(self, "delete")
        return super().unlink()

    def _audit_value(self, fname):
        """Valor legible para la bitacora (nombre, etiqueta o fecha), no el id."""
        field = self._fields[fname]
        value = self[fname]
        if field.type == "many2one":
            return value.display_name or False
        if field.type == "selection":
            return dict(field._description_selection(self.env)).get(value) or False
        return str(value) if value else False

    # ------------------------------------------------------------- acciones

    def _compute_access_url(self):
        super()._compute_access_url()
        for request in self:
            request.access_url = f"/my/requests/{request.id}"

    def _get_report_base_filename(self):
        self.ensure_one()
        return f"Service Request - {self.name.replace('/', '-')}"

    def _group_expand_states(self, states, domain):
        return [key for key, _label in self._fields["state"].selection]

    def action_assign_to_me(self):
        self.write({"user_id": self.env.uid})

    def action_start(self):
        self.write({"state": "in_progress"})

    def action_done(self):
        self.write({"state": "done"})

    def action_cancel(self):
        self.write({"state": "cancelled"})

    def action_reopen(self):
        self._check_manager(self.env._("reopen requests"))
        self.write({"state": "in_progress"})
