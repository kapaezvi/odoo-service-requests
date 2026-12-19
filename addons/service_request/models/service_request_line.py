from odoo import fields, models


class ServiceRequestLine(models.Model):
    _name = "service.request.line"
    _description = "Service Request Work Item"
    _order = "sequence, id"

    request_id = fields.Many2one(
        "service.request", required=True, ondelete="cascade", index=True
    )
    sequence = fields.Integer(default=10)
    name = fields.Char(string="Work Item", required=True)
    hours = fields.Float()
    is_done = fields.Boolean(string="Done")
