from odoo import api, fields, models
from odoo.exceptions import UserError


class AccreditationScanWizard(models.TransientModel):
    _name = 'accreditation.scan.wizard'
    _description = "Écran de contrôle d'accès"

    zone_id = fields.Many2one('accreditation.zone', string="Zone contrôlée", required=True, domain="[('active', '=', True)]")
    terminal_id = fields.Many2one('accreditation.terminal', string="Terminal", domain="[('active', '=', True)]")
    operator_id = fields.Many2one('res.users', string="Opérateur", default=lambda self: self.env.user, required=True)
    direction = fields.Selection([
        ('entry', 'Entrée'),
        ('exit', 'Sortie'),
    ], string="Sens", default='entry', required=True)
    token_input = fields.Char(string="Token / QR")
    badge_number_input = fields.Char(string="Numéro de badge")
    result = fields.Selection([
        ('none', 'Aucun contrôle'),
        ('granted', 'Accès autorisé'),
        ('denied', 'Accès refusé'),
    ], string="Résultat", default='none', readonly=True)
    reason = fields.Char(string="Motif", readonly=True)
    badge_id = fields.Many2one('accreditation.badge', string="Badge identifié", readonly=True)
    badge_partner_id = fields.Many2one('res.partner', string="Personne", related='badge_id.partner_id', readonly=True)
    badge_category_id = fields.Many2one('accreditation.category', string="Catégorie", related='badge_id.category_id', readonly=True)
    badge_state = fields.Selection(related='badge_id.state', string="Statut du badge", readonly=True)
    badge_zones = fields.Char(string="Zones du badge", related='badge_id.zone_names', readonly=True)
    scan_id = fields.Many2one('accreditation.scan', string="Scan enregistré", readonly=True)

    def action_check(self):
        self.ensure_one()
        if not self.zone_id:
            raise UserError("Sélectionnez une zone de contrôle.")
        if not (self.token_input or self.badge_number_input):
            raise UserError("Saisissez ou scannez un token ou un numéro de badge.")
        scan = self.env['accreditation.scan'].process_scan(
            zone_id=self.zone_id.id,
            token=self.token_input,
            badge_number=self.badge_number_input,
            terminal_id=self.terminal_id.id if self.terminal_id else None,
            direction=self.direction,
            operator_id=self.operator_id.id,
        )
        self.write({
            'scan_id': scan.id,
            'badge_id': scan.badge_id.id,
            'result': scan.result,
            'reason': scan.reason or '',
        })
        return True

    def action_reset(self):
        self.write({
            'token_input': False,
            'badge_number_input': False,
            'result': 'none',
            'reason': False,
            'badge_id': False,
            'scan_id': False,
        })
        return True
