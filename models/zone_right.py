from odoo import api, fields, models
from odoo.exceptions import ValidationError


class AccreditationZoneRight(models.Model):
    _name = 'accreditation.zone.right'
    _description = "Droit d'accès à une zone pour un badge"
    _order = 'badge_id, zone_id, valid_from'

    name = fields.Char(string="Droit de zone", compute='_compute_name', store=True)
    badge_id = fields.Many2one('accreditation.badge', string="Badge", required=True, ondelete='cascade', index=True)
    zone_id = fields.Many2one('accreditation.zone', string="Zone", required=True, ondelete='cascade', index=True)
    event_id = fields.Many2one('accreditation.event', string="Événement", related='zone_id.event_id', store=True, readonly=True)
    valid_from = fields.Date(string="Du", required=True)
    valid_to = fields.Date(string="Au", required=True)
    access_level = fields.Selection([
        ('full', 'Accès complet'),
        ('escort', 'Accompagné'),
        ('restricted', 'Restreint'),
    ], string="Niveau d'accès", default='full', required=True)
    active = fields.Boolean(default=True)

    @api.depends('badge_id.badge_number', 'zone_id.complete_name')
    def _compute_name(self):
        for right in self:
            badge = right.badge_id.badge_number or "Badge"
            zone = right.zone_id.complete_name or right.zone_id.name or "Zone"
            right.name = f"{badge} → {zone}"

    @api.constrains('valid_from', 'valid_to')
    def _check_dates(self):
        for right in self:
            if right.valid_from and right.valid_to and right.valid_to < right.valid_from:
                raise ValidationError("La période du droit de zone est invalide.")
