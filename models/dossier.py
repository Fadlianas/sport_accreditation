from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class AccreditationDossier(models.Model):
    _name = 'accreditation.dossier'
    _description = "Dossier d'accréditation"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'
    _rec_name = 'name'

    name = fields.Char(string="Référence", default="Nouveau", required=True, copy=False, readonly=True)
    partner_id = fields.Many2one('res.partner', string="Personne", required=True, ondelete='restrict', tracking=True)
    event_id = fields.Many2one('accreditation.event', string="Événement", required=True, ondelete='restrict', index=True)
    category_id = fields.Many2one('accreditation.category', string="Catégorie", required=True, ondelete='restrict', tracking=True)
    sport_context_id = fields.Many2one(
        'accreditation.sport_context', string="Cadre sportif",
        ondelete='set null', index=True,
    )
    roster_line_id = fields.Many2one('accreditation.roster.line', string="Ligne de roster", ondelete='set null', index=True)
    roster_id = fields.Many2one(
        'accreditation.roster', string="Roster", related='roster_line_id.roster_id', store=True, readonly=True,
    )
    roster_list_type = fields.Selection(related='roster_line_id.list_type', string="Type de liste", readonly=True)
    roster_line_state = fields.Selection(related='roster_line_id.state', string="Statut ligne roster", readonly=True)
    roster_state = fields.Selection(related='roster_id.state', string="Statut du roster", readonly=True)
    provider_id = fields.Many2one('accreditation.provider', string="Société prestataire", ondelete='set null')
    provider_person_id = fields.Many2one("accreditation.provider.person", string="Personnel prestataire", ondelete='set null')

    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('pre_registered', 'Pré-dossier'),
        ('ready', 'Prêt à décider'),
        ('approved', 'Approuvé'),
        ('refused', 'Refusé'),
        ('cancelled', 'Annulé'),
    ], string="Statut", default='pre_registered', required=True, tracking=True)

    photo = fields.Binary(string="Photo", attachment=True)
    photo_verified = fields.Boolean(string="Photo vérifiée", tracking=True)
    identity_verified = fields.Boolean(string="Identité vérifiée", tracking=True)
    eligibility_ok = fields.Boolean(string="Éligible", tracking=True)
    eligibility_notes = fields.Text(string="Notes d'éligibilité")

    document_ids = fields.One2many('accreditation.document', 'dossier_id', string="Documents")
    required_document_type_ids = fields.Many2many(
        'accreditation.document.type', string="Documents requis",
        related='category_id.required_document_type_ids', readonly=True,
    )
    missing_document_count = fields.Integer(string="Documents manquants", compute='_compute_document_status')
    documents_ok = fields.Boolean(string="Documents complets", compute='_compute_document_status')
    approval_block_reason = fields.Char(string="Blocage", compute='_compute_approval_block_reason')

    decision_by_id = fields.Many2one('res.users', string="Décidé par", readonly=True)
    decision_date = fields.Datetime(string="Décidé le", readonly=True)
    refusal_reason = fields.Text(string="Motif de refus")
    notes = fields.Text(string="Notes")

    badge_ids = fields.One2many('accreditation.badge', 'dossier_id', string="Badges")
    active_badge_id = fields.Many2one('accreditation.badge', string="Badge actif", compute='_compute_badge_info')
    badge_count = fields.Integer(string="Nombre de badges", compute='_compute_badge_info')

    _ACTIVE_BADGE_STATES = ('draft', 'to_print', 'printed', 'issued', 'active', 'suspended')

    _PROVIDER_ONLY_DOSSIER_FIELDS = ('document_ids', 'photo', 'notes', 'eligibility_notes')

    def _is_provider_only(self):
        user = self.env.user
        return (
            not self.env.su
            and user.has_group('sport_accreditation.group_accreditation_provider')
            and not user.has_group('sport_accreditation.group_accreditation_agent')
        )

    @api.model_create_multi
    def create(self, vals_list):
        provider_only = self._is_provider_only()
        for vals in vals_list:
            if provider_only:
                # Un prestataire crée un pré-dossier pour son personnel, sans
                # pouvoir contourner le circuit de validation.
                for field_name in (
                    'state', 'decision_by_id', 'decision_date', 'refusal_reason',
                    'eligibility_ok', 'photo_verified', 'identity_verified',
                    'roster_line_id', 'sport_context_id',
                ):
                    vals.pop(field_name, None)
                vals['state'] = 'pre_registered'
            if not vals.get('name') or vals.get('name') == 'Nouveau':
                vals['name'] = self.env['ir.sequence'].next_by_code('accreditation.dossier') or 'DOS/00001'
        return super().create(vals_list)

    def write(self, vals):
        if vals and self._is_provider_only():
            forbidden = set(vals) - set(self._PROVIDER_ONLY_DOSSIER_FIELDS)
            if forbidden:
                raise AccessError(
                    "Un prestataire ne peut modifier que les documents, la photo et les notes de son dossier."
                )
        return super().write(vals)

    @api.depends('document_ids.state', 'document_ids.document_type_id', 'category_id.required_document_type_ids')
    def _compute_document_status(self):
        for dossier in self:
            required = dossier.category_id.required_document_type_ids
            missing = 0
            for doc_type in required:
                if not dossier.document_ids.filtered(
                    lambda d, dt=doc_type: d.document_type_id == dt and d.state == 'valid'
                ):
                    missing += 1
            dossier.missing_document_count = missing
            dossier.documents_ok = missing == 0

    @api.depends('badge_ids.state', 'partner_id', 'event_id')
    def _compute_badge_info(self):
        for dossier in self:
            badges = dossier.badge_ids
            dossier.badge_count = len(badges)
            dossier.active_badge_id = badges.filtered(
                lambda b: b.state in self._ACTIVE_BADGE_STATES
            )[:1]

    @api.depends(
        'category_id.requires_photo', 'photo', 'eligibility_ok',
        'missing_document_count', 'documents_ok', 'partner_id', 'event_id', 'state',
    )
    def _compute_approval_block_reason(self):
        for dossier in self:
            reasons = []
            if dossier.category_id.requires_photo and not dossier.photo:
                reasons.append("Photo obligatoire manquante")
            if not dossier.documents_ok:
                reasons.append(f"{dossier.missing_document_count} document(s) obligatoire(s) manquant(s)")
            if not dossier.eligibility_ok:
                reasons.append("Éligibilité non confirmée")
            if dossier.state not in ('approved', 'refused', 'cancelled'):
                existing = self.env['accreditation.badge'].sudo().search([
                    ('partner_id', '=', dossier.partner_id.id),
                    ('event_id', '=', dossier.event_id.id),
                    ('state', 'in', list(self._ACTIVE_BADGE_STATES)),
                    ('id', 'not in', dossier.badge_ids.ids),
                ], limit=1)
                if existing:
                    reasons.append("Un badge actif existe déjà pour cette personne sur cet événement")
            dossier.approval_block_reason = " ; ".join(reasons)

    def action_mark_ready(self):
        for dossier in self:
            if dossier.state in ('draft', 'pre_registered'):
                dossier.write({'state': 'ready'})
                self.env['accreditation.audit.log'].sudo().log(
                    "Dossier prêt", dossier, f"Dossier {dossier.name} prêt à décider.",
                )
        return True

    def action_approve(self):
        for dossier in self:
            if dossier.state == 'approved':
                continue
            if dossier.state in ('refused', 'cancelled'):
                raise UserError("Impossible d'approuver un dossier refusé ou annulé.")
            if dossier.approval_block_reason:
                raise UserError(f"Approbation bloquée : {dossier.approval_block_reason}.")
            dossier.write({
                'state': 'approved',
                'decision_by_id': self.env.user.id,
                'decision_date': fields.Datetime.now(),
            })
            self.env['accreditation.audit.log'].sudo().log(
                "Approbation dossier", dossier,
                f"Dossier {dossier.name} approuvé pour {dossier.partner_id.display_name}.",
            )
            # Le badge n'est créé que si la liste finale est confirmée et la personne retenue.
            if (
                dossier.roster_list_type == 'final'
                and dossier.roster_state == 'confirmed'
                and dossier.roster_line_state == 'selected'
            ):
                dossier._ensure_badge()
        return True

    def action_refuse(self):
        for dossier in self:
            if dossier.state in ('approved',) and dossier.active_badge_id:
                raise UserError("Révoquez d'abord le badge actif avant de refuser ce dossier.")
            if not dossier.refusal_reason:
                raise UserError("Indiquez un motif de refus.")
            dossier.write({
                'state': 'refused',
                'decision_by_id': self.env.user.id,
                'decision_date': fields.Datetime.now(),
            })
            badge = dossier.active_badge_id
            if badge:
                badge.action_revoke("Dossier refusé")
            self.env['accreditation.audit.log'].sudo().log(
                "Refus dossier", dossier,
                f"Dossier {dossier.name} refusé : {dossier.refusal_reason}",
            )
        return True

    def action_cancel(self, reason=None):
        for dossier in self:
            if dossier.state == 'cancelled':
                continue
            badge = dossier.active_badge_id
            if badge:
                badge.action_revoke(reason or "Annulation du dossier")
            dossier.write({'state': 'cancelled'})
            self.env['accreditation.audit.log'].sudo().log(
                "Annulation dossier", dossier, reason or "Dossier annulé.",
            )
        return True

    def _ensure_badge(self):
        self.ensure_one()
        existing = self.env['accreditation.badge'].search([
            ('dossier_id', '=', self.id),
            ('state', 'in', list(self._ACTIVE_BADGE_STATES)),
        ], limit=1)
        if existing:
            return existing
        if self.state != 'approved':
            raise UserError("Un badge ne peut être créé que pour un dossier approuvé.")
        badge = self.env['accreditation.badge'].create({
            'dossier_id': self.id,
            'template_id': self._get_badge_template().id,
        })
        line = self.roster_line_id
        if line and line.replaces_line_id and line.replaces_line_id.dossier_id:
            old_badge = self.env['accreditation.badge'].sudo().search([
                ('dossier_id', '=', line.replaces_line_id.dossier_id.id),
            ], order='id desc', limit=1)
            if old_badge:
                badge.write({'replaces_badge_id': old_badge.id})
                old_badge.write({'replaced_by_badge_id': badge.id})
        self.env['accreditation.audit.log'].sudo().log(
            "Génération badge", badge,
            f"Badge {badge.badge_number} généré pour {self.partner_id.display_name}.",
        )
        return badge

    def _get_badge_template(self):
        self.ensure_one()
        template = self.env['accreditation.badge.template'].search([
            ('event_id', '=', self.event_id.id),
            ('category_id', '=', self.category_id.id),
            ('active', '=', True),
        ], limit=1)
        if not template:
            template = self.env['accreditation.badge.template'].search([
                ('event_id', '=', self.event_id.id),
                ('category_id', '=', False),
                ('active', '=', True),
            ], limit=1)
        return template

    def action_create_badge(self):
        for dossier in self:
            if dossier.state != 'approved':
                raise UserError("Le dossier doit être approuvé avant de générer un badge.")
            dossier._ensure_badge()
        return True

    def action_view_badges(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': "Badges du dossier",
            'res_model': 'accreditation.badge',
            'view_mode': 'list,form',
            'domain': [('dossier_id', '=', self.id)],
            'context': {'default_dossier_id': self.id},
        }
