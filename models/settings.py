from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    accreditation_default_event_id = fields.Many2one(
        'accreditation.event', string="Événement d'accréditation par défaut",
        config_parameter='sport_accreditation.default_event_id',
    )
    accreditation_enable_anti_passback = fields.Boolean(
        string="Activer l'anti-passback",
        config_parameter='sport_accreditation.enable_anti_passback',
        help="Refuse une nouvelle entrée dans la même zone sans sortie enregistrée.",
    )
    accreditation_api_key = fields.Char(
        string="Clé API des terminaux externes",
        config_parameter='sport_accreditation.api_key',
        help="Clé attendue par l'endpoint optionnel /api/accreditation/v1/check.",
    )
    accreditation_retention_days = fields.Integer(
        string="Durée de conservation (jours)",
        config_parameter='sport_accreditation.retention_days',
        default=30,
    )
