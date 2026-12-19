from odoo import api, fields, models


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

    @api.depends("line_ids.hours", "line_ids.is_done")
    def _compute_progress(self):
        for request in self:
            lines = request.line_ids
            request.total_hours = sum(lines.mapped("hours"))
            done = len(lines.filtered("is_done"))
            request.progress = (done / len(lines) * 100) if lines else 0.0

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("service.request") or "New"
        return super().create(vals_list)

    def _compute_access_url(self):
        super()._compute_access_url()
        for request in self:
            request.access_url = f"/my/requests/{request.id}"

    def _get_report_base_filename(self):
        self.ensure_one()
        return f"Service Request - {self.name.replace('/', '-')}"

    def _group_expand_states(self, states, domain):
        return [key for key, _label in self._fields["state"].selection]

    def action_start(self):
        self.write({"state": "in_progress"})

    def action_done(self):
        self.write({"state": "done"})

    def action_cancel(self):
        self.write({"state": "cancelled"})
