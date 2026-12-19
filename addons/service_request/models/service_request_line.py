from odoo import api, fields, models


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

    def _log(self, old_value, new_value):
        Audit = self.env["service.request.audit"]
        for line in self:
            Audit._log(line.request_id, "line", line.name, old_value, new_value)

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._log(False, "Added")
        return lines

    def write(self, vals):
        if "is_done" in vals:
            changed = self.filtered(lambda line: line.is_done != bool(vals["is_done"]))
        res = super().write(vals)
        if "is_done" in vals:
            changed._log(
                "Pending" if vals["is_done"] else "Done",
                "Done" if vals["is_done"] else "Pending",
            )
        return res

    def unlink(self):
        # Al borrar la solicitud, ondelete=cascade borra las lineas en la base sin pasar por aqui.
        self._log("Removed", False)
        return super().unlink()
