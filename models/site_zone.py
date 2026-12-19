from odoo import api, fields, models


class AccreditationSite(models.Model):
    _name = 'accreditation.site'
    _description = "Site d'accréditation"
    _order = 'event_id, code, name'

    name = fields.Char(string="Site", required=True)
    code = fields.Char(string="Code", required=True)
    event_id = fields.Many2one('accreditation.event', string="Événement", required=True, ondelete='cascade')
    address = fields.Char(string="Adresse")
    active = fields.Boolean(default=True)
    zone_ids = fields.One2many('accreditation.zone', 'site_id', string="Zones")

    _code_uniq = models.Constraint(
        'unique(event_id, code)',
        "Le code du site doit être unique pour un événement.",
    )


class AccreditationZone(models.Model):
    _name = 'accreditation.zone'
    _description = "Zone contrôlée"
    _order = 'event_id, site_id, code, name'

    name = fields.Char(string="Zone", required=True)
    code = fields.Char(string="Code", required=True)
    site_id = fields.Many2one('accreditation.site', string="Site", required=True, ondelete='restrict')
    event_id = fields.Many2one(
        'accreditation.event', string="Événement",
        related='site_id.event_id', store=True, readonly=True, index=True,
    )
    parent_id = fields.Many2one('accreditation.zone', string="Zone parente", ondelete='set null')
    child_ids = fields.One2many('accreditation.zone', 'parent_id', string="Sous-zones")
    level = fields.Selection([
        ('site', 'Site'),
        ('building', 'Bâtiment'),
        ('area', 'Espace'),
        ('field', 'Terrain / salle'),
        ('vip', 'VIP'),
        ('backstage', 'Backstage'),
    ], string="Niveau", default='area', required=True)
    active = fields.Boolean(default=True)
    notes = fields.Text(string="Notes")
    complete_name = fields.Char(compute='_compute_complete_name', store=True, recursive=True)
    access_rule_ids = fields.One2many('accreditation.access.rule', 'zone_id', string="Règles d'accès")

    _code_uniq = models.Constraint(
        'unique(event_id, code)',
        "Le code de la zone doit être unique pour un événement.",
    )

    @api.depends('name', 'parent_id.complete_name')
    def _compute_complete_name(self):
        for zone in self:
            if zone.parent_id:
                zone.complete_name = f"{zone.parent_id.complete_name} / {zone.name or ''}"
            else:
                zone.complete_name = zone.name or ''
