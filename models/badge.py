import secrets

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import BinaryBytes


class AccreditationBadge(models.Model):
    _name = 'accreditation.badge'
    _description = "Badge d'accréditation"
    _order = 'id desc'
    _rec_name = 'badge_number'

    _ACTIVE_BADGE_STATES = ('draft', 'to_print', 'printed', 'issued', 'active', 'suspended')
    _INVALID_BADGE_STATES = ('revoked', 'expired', 'replaced')

    badge_number = fields.Char(
        string="Numéro de badge", required=True, readonly=True, copy=False, index=True,
        default=lambda self: self.env['ir.sequence'].next_by_code('accreditation.badge') or 'BADGE/00001',
    )
    token = fields.Char(
        string="Token opaque", required=True, readonly=True, copy=False, index=True,
        default=lambda self: self._generate_token(),
    )
    qr_payload = fields.Char(string="Contenu QR", compute='_compute_qr_payload')
    qr_image = fields.Binary(string="QR code", compute='_compute_qr_image')
    dossier_id = fields.Many2one('accreditation.dossier', string="Dossier", required=True, ondelete='cascade', index=True)
    partner_id = fields.Many2one(
        'res.partner', string="Personne", related='dossier_id.partner_id',
        store=True, readonly=True, index=True,
    )
    event_id = fields.Many2one(
        'accreditation.event', string="Événement", related='dossier_id.event_id',
        store=True, readonly=True, index=True,
    )
    category_id = fields.Many2one(
        'accreditation.category', string="Catégorie", related='dossier_id.category_id',
        store=True, readonly=True,
    )
    sport_context_id = fields.Many2one(
        'accreditation.sport_context', string="Cadre sportif",
        related='dossier_id.sport_context_id', store=True, readonly=True,
    )
    roster_line_id = fields.Many2one(
        'accreditation.roster.line', string="Ligne de roster",
        related='dossier_id.roster_line_id', store=True, readonly=True,
    )
    template_id = fields.Many2one('accreditation.badge.template', string="Modèle de badge", ondelete='set null')
    state = fields.Selection([
        ('draft', 'Généré'),
        ('to_print', 'À imprimer'),
        ('printed', 'Imprimé'),
        ('issued', 'Remis'),
        ('active', 'Actif'),
        ('suspended', 'Suspendu'),
        ('revoked', 'Révoqué'),
        ('expired', 'Expiré'),
        ('replaced', 'Remplacé'),
    ], string="Statut", default='draft', required=True)
    valid_from = fields.Date(string="Valable du", required=True)
    valid_to = fields.Date(string="Valable au", required=True)

    printed_at = fields.Datetime(string="Imprimé le", readonly=True)
    printed_by_id = fields.Many2one('res.users', string="Imprimé par", readonly=True)
    handed_over_at = fields.Datetime(string="Remis le", readonly=True)
    handed_over_by_id = fields.Many2one('res.users', string="Remis par", readonly=True)
    handover_location = fields.Char(string="Lieu de remise")
    reason = fields.Text(string="Motif (suspension / révocation)")
    revoked_at = fields.Datetime(string="Révoqué le", readonly=True)
    revoked_by_id = fields.Many2one('res.users', string="Révoqué par", readonly=True)
    reprint_count = fields.Integer(string="Réimpressions", default=0, readonly=True)
    replaces_badge_id = fields.Many2one('accreditation.badge', string="Remplace le badge", readonly=True)
    replaced_by_badge_id = fields.Many2one('accreditation.badge', string="Remplacé par", readonly=True)

    zone_right_ids = fields.One2many('accreditation.zone.right', 'badge_id', string="Droits de zone")
    scan_ids = fields.One2many('accreditation.scan', 'badge_id', string="Scans")
    zone_names = fields.Char(string="Zones autorisées", compute='_compute_zone_names')
    scan_count = fields.Integer(string="Nombre de scans", compute='_compute_scan_count')

    _number_uniq = models.Constraint('unique(badge_number)', "Le numéro de badge doit être unique.")
    _token_uniq = models.Constraint('unique(token)', "Le token de badge doit être unique.")

    @api.model
    def _generate_token(self):
        return secrets.token_urlsafe(24)

    @api.depends('token')
    def _compute_qr_payload(self):
        for badge in self:
            badge.qr_payload = badge.token or ''

    @api.depends('qr_payload')
    def _compute_qr_image(self):
        Report = self.env['ir.actions.report']
        for badge in self:
            if not badge.qr_payload:
                badge.qr_image = False
                continue
            png = Report.barcode(
                'QR', badge.qr_payload,
                width=256, height=256, quiet=True, barLevel='Q',
            )
            badge.qr_image = BinaryBytes(png)

    @api.depends('zone_right_ids.zone_id.complete_name', 'zone_right_ids.active')
    def _compute_zone_names(self):
        for badge in self:
            zones = badge.zone_right_ids.filtered(lambda r: r.active).mapped('zone_id.complete_name')
            badge.zone_names = ", ".join(zones)

    @api.depends('scan_ids')
    def _compute_scan_count(self):
        for badge in self:
            badge.scan_count = len(badge.scan_ids)

    @api.constrains('partner_id', 'event_id', 'state')
    def _check_single_active_badge(self):
        for badge in self:
            if badge.state not in self._ACTIVE_BADGE_STATES:
                continue
            others = self.search([
                ('id', '!=', badge.id),
                ('partner_id', '=', badge.partner_id.id),
                ('event_id', '=', badge.event_id.id),
                ('state', 'in', list(self._ACTIVE_BADGE_STATES)),
            ], limit=1)
            if others:
                raise ValidationError(
                    "Cette personne possède déjà un badge actif pour cet événement. "
                    "Un seul badge actif par personne et par événement est autorisé."
                )

    @api.constrains('valid_from', 'valid_to')
    def _check_dates(self):
        for badge in self:
            if badge.valid_from and badge.valid_to and badge.valid_to < badge.valid_from:
                raise ValidationError("La période de validité du badge est invalide.")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('badge_number'):
                vals['badge_number'] = self.env['ir.sequence'].next_by_code('accreditation.badge') or 'BADGE/00001'
            if not vals.get('token'):
                vals['token'] = self._generate_token()
            if vals.get('dossier_id'):
                dossier = self.env['accreditation.dossier'].browse(vals['dossier_id'])
                event = dossier.event_id
                if not vals.get('valid_from'):
                    vals['valid_from'] = event.badge_valid_from or event.date_start
                if not vals.get('valid_to'):
                    vals['valid_to'] = event.badge_valid_to or event.date_end
                if not vals.get('template_id'):
                    template = dossier._get_badge_template()
                    if template:
                        vals['template_id'] = template.id
        badges = super().create(vals_list)
        for badge in badges:
            badge._create_zone_rights()
        return badges

    def _create_zone_rights(self):
        self.ensure_one()
        if self.zone_right_ids:
            return
        category = self.category_id
        if not category:
            return
        rules = self.env['accreditation.access.rule'].search([
            ('category_id', '=', category.id),
            ('zone_id.event_id', '=', self.event_id.id),
            ('active', '=', True),
        ])
        vals_list = []
        if rules:
            for rule in rules:
                valid_from = max(self.valid_from, rule.valid_from) if rule.valid_from else self.valid_from
                valid_to = min(self.valid_to, rule.valid_to) if rule.valid_to else self.valid_to
                if valid_from and valid_to and valid_from <= valid_to:
                    vals_list.append({
                        'badge_id': self.id,
                        'zone_id': rule.zone_id.id,
                        'valid_from': valid_from,
                        'valid_to': valid_to,
                        'access_level': rule.access_level,
                    })
        elif category.default_zone_ids:
            for zone in category.default_zone_ids.filtered(lambda z: z.event_id == self.event_id):
                vals_list.append({
                    'badge_id': self.id,
                    'zone_id': zone.id,
                    'valid_from': self.valid_from,
                    'valid_to': self.valid_to,
                })
        if vals_list:
            self.env['accreditation.zone.right'].create(vals_list)

    # ------------------------------------------------------------------
    # Cycle de vie du badge
    # ------------------------------------------------------------------
    def action_mark_printed(self):
        for badge in self:
            if badge.state not in ('draft', 'to_print'):
                raise UserError("Ce badge n'est pas en attente d'impression.")
            badge.write({
                'state': 'printed',
                'printed_at': fields.Datetime.now(),
                'printed_by_id': self.env.user.id,
            })
            self.env['accreditation.audit.log'].sudo().log(
                "Impression badge", badge, f"Badge {badge.badge_number} imprimé.",
            )
        return True

    def action_hand_over(self):
        for badge in self:
            if badge.state in self._INVALID_BADGE_STATES or badge.state == 'suspended':
                raise UserError("Impossible de remettre un badge révoqué, expiré, remplacé ou suspendu.")
            badge.write({
                'state': 'active',
                'handed_over_at': fields.Datetime.now(),
                'handed_over_by_id': self.env.user.id,
            })
            self.env['accreditation.audit.log'].sudo().log(
                "Remise badge", badge,
                f"Badge {badge.badge_number} remis et activé ({badge.handover_location or 'lieu non précisé'}).",
            )
        return True

    def action_activate(self):
        for badge in self:
            if badge.state not in ('printed', 'issued', 'to_print'):
                raise UserError("Ce badge ne peut pas être activé dans son statut actuel.")
            badge.write({'state': 'active'})
            self.env['accreditation.audit.log'].sudo().log(
                "Activation badge", badge, f"Badge {badge.badge_number} activé.",
            )
        return True

    def action_suspend(self):
        for badge in self:
            if badge.state != 'active':
                raise UserError("Seul un badge actif peut être suspendu.")
            if not badge.reason:
                raise UserError("Indiquez un motif de suspension.")
            badge.write({'state': 'suspended'})
            self.env['accreditation.audit.log'].sudo().log(
                "Suspension badge", badge, f"Badge {badge.badge_number} suspendu : {badge.reason}",
            )
        return True

    def action_unsuspend(self):
        for badge in self:
            if badge.state != 'suspended':
                raise UserError("Seul un badge suspendu peut voir sa suspension levée.")
            old_reason = badge.reason or ''
            badge.write({'state': 'active', 'reason': False})
            self.env['accreditation.audit.log'].sudo().log(
                "Levée de suspension", badge,
                f"Badge {badge.badge_number} réactivé. Motif précédent : {old_reason or 'non précisé'}",
            )
        return True

    def action_revoke(self, reason=None):
        for badge in self:
            if badge.state == 'revoked':
                continue
            badge.write({
                'state': 'revoked',
                'reason': reason or badge.reason or "Révocation",
                'revoked_at': fields.Datetime.now(),
                'revoked_by_id': self.env.user.id,
            })
            self.env['accreditation.audit.log'].sudo().log(
                "Révocation badge", badge,
                f"Badge {badge.badge_number} révoqué : {badge.reason}",
            )
        return True

    def action_reprint(self):
        for badge in self:
            if badge.state in self._INVALID_BADGE_STATES:
                raise UserError("Impossible de réimprimer un badge révoqué, expiré ou remplacé.")
            badge.write({
                'token': self._generate_token(),
                'reprint_count': badge.reprint_count + 1,
                'printed_at': fields.Datetime.now(),
                'printed_by_id': self.env.user.id,
            })
            self.env['accreditation.audit.log'].sudo().log(
                "Réimpression badge", badge,
                f"Badge {badge.badge_number} réimprimé ; l'ancien token est invalidé.",
            )
        return True

    def action_print_badge(self):
        self.ensure_one()
        return self.env.ref('sport_accreditation.action_report_accreditation_badge').report_action(self)

    def action_open_dossier(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': "Dossier d'accréditation",
            'res_model': 'accreditation.dossier',
            'view_mode': 'form',
            'res_id': self.dossier_id.id,
        }

    @api.model
    def _cron_expire_badges(self):
        today = fields.Date.context_today(self)
        badges = self.search([
            ('state', 'in', list(self._ACTIVE_BADGE_STATES)),
            ('valid_to', '<', today),
        ])
        for badge in badges:
            badge.write({'state': 'expired'})
            self.env['accreditation.audit.log'].sudo().log(
                "Expiration badge", badge, f"Badge {badge.badge_number} expiré automatiquement.",
            )
        return True

    # ------------------------------------------------------------------
    # Contrôle d'accès
    # ------------------------------------------------------------------
    def _get_access_denial_reason(self, zone, direction='entry'):
        self.ensure_one()
        today = fields.Date.context_today(self)
        if zone.event_id != self.event_id:
            return "Zone d'un autre événement"
        if not zone.active:
            return "Zone inactive"
        if self.state != 'active':
            labels = {
                'draft': "Badge non imprimé",
                'to_print': "Badge à imprimer",
                'printed': "Badge non remis / non activé",
                'issued': "Badge non activé",
                'suspended': "Badge suspendu",
                'revoked': "Badge révoqué",
                'expired': "Badge expiré",
                'replaced': "Badge remplacé",
            }
            return labels.get(self.state, "Badge inactif")
        if self.valid_from and today < self.valid_from:
            return "Badge pas encore valide"
        if self.valid_to and today > self.valid_to:
            return "Badge expiré (hors période)"
        right = self.env['accreditation.zone.right'].sudo().search([
            ('badge_id', '=', self.id),
            ('zone_id', '=', zone.id),
            ('active', '=', True),
            ('valid_from', '<=', today),
            ('valid_to', '>=', today),
        ], limit=1)
        if not right:
            return "Zone non autorisée pour ce badge"
        blacklist = self.env['accreditation.blacklist'].sudo().search([
            ('active', '=', True),
            ('event_id', '=', self.event_id.id),
            ('partner_id', '=', self.partner_id.id),
        ])
        for item in blacklist:
            if item.date_from and today < item.date_from:
                continue
            if item.date_to and today > item.date_to:
                continue
            if not item.badge_id or item.badge_id == self:
                return f"Personne en liste noire : {item.reason or 'motif non précisé'}"
        anti_passback = self.env['ir.config_parameter'].sudo().get_bool('sport_accreditation.enable_anti_passback')
        if anti_passback and direction == 'entry':
            last_scan = self.env['accreditation.scan'].sudo().search([
                ('badge_id', '=', self.id),
                ('zone_id', '=', zone.id),
                ('result', '=', 'granted'),
            ], order='scanned_at desc, id desc', limit=1)
            if last_scan and last_scan.direction == 'entry':
                return "Anti-passback : entrée déjà enregistrée sans sortie"
        return False
