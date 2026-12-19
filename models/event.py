from odoo import api, fields, models
from odoo.exceptions import ValidationError


class AccreditationEvent(models.Model):
    _name = 'accreditation.event'
    _description = "Événement d'accréditation"
    _order = 'date_start desc, name'

    name = fields.Char(string="Nom de l'événement", required=True)
    code = fields.Char(string="Code", required=True)
    date_start = fields.Date(string="Début", required=True)
    date_end = fields.Date(string="Fin", required=True)
    location = fields.Char(string="Lieu")
    default_language = fields.Selection([
        ('fr', 'Français'),
        ('en', 'English'),
        ('ar', 'العربية'),
    ], string="Langue par défaut", default='fr', required=True)
    badge_valid_from = fields.Date(string="Badge valable du")
    badge_valid_to = fields.Date(string="Badge valable au")
    active = fields.Boolean(default=True)
    notes = fields.Text(string="Notes")

    _code_uniq = models.Constraint(
        'unique(code)',
        "Le code de l'événement doit être unique.",
    )

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for event in self:
            if event.date_start and event.date_end and event.date_end < event.date_start:
                raise ValidationError("La date de fin doit être postérieure à la date de début.")
