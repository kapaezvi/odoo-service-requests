from odoo import api, fields, models


class ServiceRequestAudit(models.Model):
    """Registro de solo lectura: nadie lo crea, edita ni borra desde la interfaz.

    Solo se escribe con sudo() desde los metodos de service.request y sus lineas.
    """

    _name = "service.request.audit"
    _description = "Service Request Audit Log"
    _order = "id desc"
    _rec_name = "request_ref"

    request_id = fields.Many2one("service.request", ondelete="set null", index=True, readonly=True)
    # Se guarda aparte para que la entrada siga diciendo de que solicitud era si la borran.
    request_ref = fields.Char(string="Request", readonly=True)
    user_id = fields.Many2one("res.users", string="Done By", readonly=True)
    action = fields.Selection(
        [
            ("create", "Created"),
            ("update", "Updated"),
            ("assign", "Assigned"),
            ("state", "Status Change"),
            ("line", "Work Item"),
            ("delete", "Deleted"),
        ],
        readonly=True,
        required=True,
    )
    field_label = fields.Char(string="Field", readonly=True)
    old_value = fields.Char(readonly=True)
    new_value = fields.Char(readonly=True)

    @api.model
    def _log(self, requests, action, field_label=False, old_value=False, new_value=False):
        # Al instalar el modulo (datos demo) no hay nadie a quien auditar.
        if self.env.context.get("install_mode"):
            return self.browse()
        vals = [{
            "request_id": req.id if req.exists() else False,
            "request_ref": req.name,
            "user_id": self.env.uid,
            "action": action,
            "field_label": field_label,
            "old_value": old_value,
            "new_value": new_value,
        } for req in requests]
        return self.sudo().create(vals)
