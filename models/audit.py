from odoo import api, fields, models
from odoo.exceptions import UserError


class AccreditationAuditLog(models.Model):
    _name = 'accreditation.audit.log'
    _description = "Journal d'audit d'accréditation"
    _order = 'date desc, id desc'

    name = fields.Char(string="Événement", compute='_compute_name', store=True)
    date = fields.Datetime(string="Date", required=True, default=fields.Datetime.now, index=True)
    user_id = fields.Many2one('res.users', string="Utilisateur", default=lambda self: self.env.user, required=True)
    action = fields.Char(string="Action", required=True)
    model_name = fields.Char(string="Modèle")
    res_id = fields.Integer(string="ID enregistrement")
    object_name = fields.Char(string="Objet")
    description = fields.Text(string="Description")
    before_value = fields.Text(string="Avant")
    after_value = fields.Text(string="Après")

    @api.depends('action', 'object_name')
    def _compute_name(self):
        for log in self:
            log.name = f"{log.action or 'Action'} — {log.object_name or ''}".strip(" —")

    @api.model
    def log(self, action, target=None, description='', before_value=None, after_value=None):
        vals = {
            'action': action,
            'user_id': self.env.uid,
            'description': description or False,
            'before_value': before_value or False,
            'after_value': after_value or False,
        }
        if target is not None:
            if isinstance(target, str):
                vals['object_name'] = target[:255]
            else:
                if getattr(target, '_name', None):
                    vals['model_name'] = target._name
                if getattr(target, 'id', None) and isinstance(target.id, int):
                    vals['res_id'] = target.id
                if hasattr(target, 'display_name'):
                    vals['object_name'] = (target.display_name or '')[:255]
        return self.sudo().create(vals)

    def write(self, vals):
        raise UserError("Le journal d'audit est non modifiable.")

    def unlink(self):
        raise UserError("Le journal d'audit ne peut pas être supprimé.")
