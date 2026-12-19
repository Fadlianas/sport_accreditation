from odoo import api, fields, models
from odoo.exceptions import UserError


class AccreditationTerminal(models.Model):
    _name = 'accreditation.terminal'
    _description = "Terminal de contrôle d'accès"
    _order = 'name'

    name = fields.Char(string="Terminal", required=True)
    code = fields.Char(string="Code", required=True)
    site_id = fields.Many2one('accreditation.site', string="Site", ondelete='set null')
    default_zone_id = fields.Many2one('accreditation.zone', string="Zone par défaut", ondelete='set null')
    active = fields.Boolean(default=True)
    notes = fields.Text(string="Notes")

    _code_uniq = models.Constraint('unique(code)', "Le code du terminal doit être unique.")


class AccreditationBlacklist(models.Model):
    _name = 'accreditation.blacklist'
    _description = "Liste noire d'accès"
    _order = 'id desc'

    name = fields.Char(string="Entrée", compute='_compute_name', store=True)
    event_id = fields.Many2one('accreditation.event', string="Événement", required=True, ondelete='cascade')
    partner_id = fields.Many2one('res.partner', string="Personne", required=True, ondelete='cascade')
    badge_id = fields.Many2one('accreditation.badge', string="Badge concerné (optionnel)", ondelete='set null')
    reason = fields.Text(string="Motif")
    date_from = fields.Date(string="Du")
    date_to = fields.Date(string="Au")
    active = fields.Boolean(default=True)

    @api.depends('partner_id.display_name', 'reason')
    def _compute_name(self):
        for item in self:
            name = item.partner_id.display_name or "Personne"
            if item.reason:
                name = f"{name} — {item.reason[:40]}"
            item.name = name


class AccreditationScan(models.Model):
    _name = 'accreditation.scan'
    _description = "Journal des scans d'accès"
    _order = 'scanned_at desc, id desc'

    name = fields.Char(string="Scan", compute='_compute_name', store=True)
    badge_id = fields.Many2one('accreditation.badge', string="Badge", ondelete='set null', index=True)
    partner_id = fields.Many2one('res.partner', string="Personne", related='badge_id.partner_id', store=True, readonly=True)
    token_input = fields.Char(string="Token présenté")
    badge_number_input = fields.Char(string="Numéro présenté")
    zone_id = fields.Many2one('accreditation.zone', string="Zone", required=True, ondelete='restrict', index=True)
    terminal_id = fields.Many2one('accreditation.terminal', string="Terminal", ondelete='set null')
    terminal_name = fields.Char(string="Terminal (libellé)")
    operator_id = fields.Many2one('res.users', string="Opérateur", default=lambda self: self.env.user)
    scanned_at = fields.Datetime(string="Date et heure", required=True, default=fields.Datetime.now, index=True)
    direction = fields.Selection([
        ('entry', 'Entrée'),
        ('exit', 'Sortie'),
    ], string="Sens", default='entry', required=True)
    result = fields.Selection([
        ('granted', 'Autorisé'),
        ('denied', 'Refusé'),
    ], string="Résultat", required=True, index=True)
    reason = fields.Char(string="Motif")

    @api.depends('badge_id.badge_number', 'zone_id.complete_name', 'result', 'scanned_at')
    def _compute_name(self):
        for scan in self:
            badge = scan.badge_id.badge_number or scan.badge_number_input or "Badge inconnu"
            zone = scan.zone_id.complete_name or scan.zone_id.name or "Zone"
            result = dict(self._fields['result'].selection).get(scan.result, scan.result)
            scan.name = f"{badge} — {zone} — {result}"

    @api.model
    def process_scan(self, zone_id, token=None, badge_number=None, terminal_id=None,
                     direction='entry', operator_id=None, terminal_name=None):
        zone = self.env['accreditation.zone'].browse(zone_id)
        if not zone.exists():
            raise UserError("Zone de contrôle introuvable.")

        badge = self.env['accreditation.badge']
        token = (token or '').strip()
        badge_number = (badge_number or '').strip()
        if token:
            badge = self.env['accreditation.badge'].sudo().search([('token', '=', token)], limit=1)
        elif badge_number:
            badge = self.env['accreditation.badge'].sudo().search([('badge_number', '=', badge_number)], limit=1)

        if not badge:
            reason = "Token ou numéro de badge inconnu"
        else:
            reason = badge.sudo()._get_access_denial_reason(zone, direction=direction)

        result = 'denied' if reason else 'granted'
        vals = {
            'badge_id': badge.id if badge else False,
            'token_input': token or False,
            'badge_number_input': badge_number or False,
            'zone_id': zone.id,
            'terminal_id': terminal_id or False,
            'terminal_name': terminal_name or False,
            'operator_id': operator_id or self.env.uid,
            'scanned_at': fields.Datetime.now(),
            'direction': direction or 'entry',
            'result': result,
            'reason': reason or False,
        }
        scan = self.sudo().create(vals)
        if result == 'denied':
            self.env['accreditation.audit.log'].sudo().log(
                "Refus d'accès", scan,
                f"{zone.complete_name or zone.name} : {reason}",
            )
        return scan
