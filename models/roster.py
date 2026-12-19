from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class AccreditationRoster(models.Model):
    _name = 'accreditation.roster'
    _description = "Roster d'accréditation (liste provisoire ou finale)"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'event_id, sport_context_id, list_type, version desc, id desc'

    name = fields.Char(string="Roster", compute='_compute_name', store=True)
    event_id = fields.Many2one('accreditation.event', string="Événement", required=True, tracking=True)
    sport_context_id = fields.Many2one(
        'accreditation.sport_context', string="Cadre sportif (mock Inscription Sportive)",
        required=True, tracking=True,
    )
    list_type = fields.Selection([
        ('provisional', 'Liste provisoire'),
        ('final', 'Liste finale'),
    ], string="Type de liste", required=True, default='provisional', tracking=True)
    version = fields.Integer(string="Version", default=1, required=True, tracking=True)
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('confirmed', 'Confirmée'),
        ('superseded', 'Remplacée'),
        ('cancelled', 'Annulée'),
    ], string="Statut", default='draft', tracking=True)
    author_id = fields.Many2one('res.users', string="Auteur", default=lambda self: self.env.user, required=True)
    confirmed_by_id = fields.Many2one('res.users', string="Confirmé par", readonly=True)
    confirmed_at = fields.Datetime(string="Confirmé le", readonly=True)
    note = fields.Text(string="Note de version")

    line_ids = fields.One2many('accreditation.roster.line', 'roster_id', string="Personnes du roster")
    line_count = fields.Integer(string="Lignes", compute='_compute_counts')
    selected_count = fields.Integer(string="Sélectionnés", compute='_compute_counts')
    reserve_count = fields.Integer(string="Suppléants", compute='_compute_counts')
    withdrawn_count = fields.Integer(string="Retirés", compute='_compute_counts')

    quota_provisional_max = fields.Integer(related='sport_context_id.quota_provisional_max', string="Quota provisoire")
    quota_final_max = fields.Integer(related='sport_context_id.quota_final_max', string="Quota final")
    quota_reserve_max = fields.Integer(related='sport_context_id.quota_reserve_max', string="Quota réserves")

    _unique_roster_version = models.Constraint(
        'unique(event_id, sport_context_id, list_type, version)',
        "Cette version de roster existe déjà pour ce cadre sportif et ce type de liste.",
    )

    @api.depends('sport_context_id.name', 'list_type', 'version')
    def _compute_name(self):
        for roster in self:
            label = dict(self._fields['list_type'].selection).get(roster.list_type, "Roster")
            team = roster.sport_context_id.name or "Équipe"
            roster.name = f"{team} — {label} v{roster.version}"

    @api.depends('line_ids.state')
    def _compute_counts(self):
        for roster in self:
            roster.line_count = len(roster.line_ids)
            roster.selected_count = len(roster.line_ids.filtered(lambda l: l.state == 'selected'))
            roster.reserve_count = len(roster.line_ids.filtered(lambda l: l.state == 'reserve'))
            roster.withdrawn_count = len(roster.line_ids.filtered(
                lambda l: l.state in ('withdrawn', 'replaced')
            ))

    @api.constrains('event_id', 'sport_context_id')
    def _check_context_event(self):
        for roster in self:
            if roster.sport_context_id and roster.sport_context_id.event_id != roster.event_id:
                raise ValidationError("Le cadre sportif doit appartenir au même événement que le roster.")

    def _check_provisional_quota(self):
        self.ensure_one()
        quota = self.sport_context_id.quota_id
        if not quota or not quota.provisional_max:
            return
        count = len(self.line_ids.filtered(lambda l: l.state != 'withdrawn'))
        if count > quota.provisional_max:
            raise UserError(
                f"Quota provisoire dépassé : {count} personnes pour un maximum de {quota.provisional_max}."
            )

    def _check_final_quota(self, extra_selected=0, extra_reserve=0):
        self.ensure_one()
        quota = self.sport_context_id.quota_id
        if not quota:
            return
        selected = len(self.line_ids.filtered(lambda l: l.state == 'selected')) + extra_selected
        reserve = len(self.line_ids.filtered(lambda l: l.state == 'reserve')) + extra_reserve
        if quota.final_max and selected > quota.final_max:
            raise UserError(
                f"Quota final dépassé : {selected} sélectionnés pour un maximum de {quota.final_max}."
            )
        if quota.reserve_max and reserve > quota.reserve_max:
            raise UserError(
                f"Quota de suppléants dépassé : {reserve} réserves pour un maximum de {quota.reserve_max}."
            )

    def action_confirm_provisional(self):
        for roster in self:
            if roster.list_type != 'provisional':
                raise UserError("Cette action ne concerne que la liste provisoire.")
            if roster.state != 'draft':
                raise UserError("Seul un roster brouillon peut être confirmé.")
            if not roster.line_ids:
                raise UserError("Ajoutez au moins une personne avant de confirmer la liste provisoire.")
            roster._check_provisional_quota()
            for line in roster.line_ids:
                if line.state == 'withdrawn':
                    if line.dossier_id and line.dossier_id.state not in ('cancelled', 'refused'):
                        line.dossier_id.action_cancel("Retiré de la liste provisoire")
                else:
                    dossier = line._ensure_dossier()
                    if dossier.state == 'draft':
                        dossier.write({'state': 'pre_registered'})
            roster.write({
                'state': 'confirmed',
                'confirmed_by_id': self.env.user.id,
                'confirmed_at': fields.Datetime.now(),
            })
            self.env['accreditation.audit.log'].sudo().log(
                "Confirmation liste provisoire", roster,
                f"{len(roster.line_ids)} ligne(s), aucun badge généré.",
            )
        return True

    def action_confirm_final(self):
        for roster in self:
            if roster.list_type != 'final':
                raise UserError("Cette action ne concerne que la liste finale.")
            if roster.state != 'draft':
                raise UserError("Seul un roster brouillon peut être confirmé.")
            if not roster.line_ids:
                raise UserError("Ajoutez au moins une personne avant de confirmer la liste finale.")

            # Les lignes non positionnées sont considérées comme non retenues.
            for line in roster.line_ids:
                if line.state == 'pre_registered':
                    line.write({'state': 'withdrawn'})

            roster._check_final_quota()

            selected_partners = roster.line_ids.filtered(lambda l: l.state == 'selected').partner_id
            for line in roster.line_ids:
                if line.state in ('selected', 'reserve'):
                    dossier = line._ensure_dossier()
                    if dossier.state == 'pre_registered':
                        dossier.action_mark_ready()
                    if line.state == 'selected' and dossier.state == 'approved':
                        dossier._ensure_badge()
                    elif line.state == 'reserve':
                        # Un suppléant garde un dossier préparé, sans badge tant qu'il n'est pas promu.
                        pass
                else:
                    dossier = line.dossier_id
                    if not dossier and line.roster_id:
                        dossier = line._find_existing_dossier()
                        if dossier:
                            line.write({'dossier_id': dossier.id})
                    if dossier and dossier.state not in ('cancelled', 'refused'):
                        dossier.write({'roster_line_id': line.id})
                        dossier.action_cancel("Non retenu dans la liste finale")

            # Si une autre liste finale confirmée existe pour le même cadre sportif,
            # elle devient une version remplacée et ses badges hors nouvelle liste sont révoqués.
            other_rosters = self.search([
                ('id', '!=', roster.id),
                ('sport_context_id', '=', roster.sport_context_id.id),
                ('list_type', '=', 'final'),
                ('state', '=', 'confirmed'),
            ])
            for other in other_rosters:
                for line in other.line_ids.filtered(lambda l: l.state == 'selected'):
                    if line.partner_id not in selected_partners:
                        badge = line.dossier_id.active_badge_id
                        if badge:
                            badge.action_revoke("Retrait de la liste finale (nouvelle version)")
                other.write({'state': 'superseded'})

            roster.write({
                'state': 'confirmed',
                'confirmed_by_id': self.env.user.id,
                'confirmed_at': fields.Datetime.now(),
            })
            self.env['accreditation.audit.log'].sudo().log(
                "Confirmation liste finale", roster,
                f"{roster.selected_count} sélectionné(s), {roster.reserve_count} suppléant(s).",
            )
        return True

    def action_cancel(self):
        for roster in self:
            for line in roster.line_ids:
                if line.dossier_id and line.dossier_id.active_badge_id:
                    line.dossier_id.active_badge_id.action_revoke("Annulation du roster")
                if line.dossier_id and line.dossier_id.state not in ('cancelled', 'refused'):
                    line.dossier_id.action_cancel("Annulation du roster")
            roster.write({'state': 'cancelled'})
            self.env['accreditation.audit.log'].sudo().log("Annulation roster", roster, "Roster annulé.")
        return True

    def action_view_dossiers(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': "Dossiers du roster",
            'res_model': 'accreditation.dossier',
            'view_mode': 'list,form',
            'domain': [('roster_line_id', 'in', self.line_ids.ids)],
        }


class AccreditationRosterLine(models.Model):
    _name = 'accreditation.roster.line'
    _description = "Ligne de roster"
    _order = 'roster_id, id'

    roster_id = fields.Many2one('accreditation.roster', string="Roster", required=True, ondelete='cascade', index=True)
    event_id = fields.Many2one('accreditation.event', string="Événement", related='roster_id.event_id', store=True, readonly=True)
    sport_context_id = fields.Many2one(
        'accreditation.sport_context', string="Cadre sportif",
        related='roster_id.sport_context_id', store=True, readonly=True,
    )
    roster_state = fields.Selection(related='roster_id.state', string="Statut du roster", readonly=True)
    list_type = fields.Selection(related='roster_id.list_type', string="Type de liste", readonly=True)
    partner_id = fields.Many2one('res.partner', string="Personne", required=True, ondelete='restrict')
    category_id = fields.Many2one('accreditation.category', string="Catégorie", required=True, ondelete='restrict')
    role = fields.Char(string="Fonction / rôle")
    state = fields.Selection([
        ('pre_registered', 'Pré-inscrit'),
        ('selected', 'Retenu'),
        ('reserve', 'Suppléant / réserve'),
        ('withdrawn', 'Retiré'),
        ('replaced', 'Remplacé'),
    ], string="Statut", default='pre_registered', required=True)
    dossier_id = fields.Many2one('accreditation.dossier', string="Dossier", readonly=True, copy=False)
    badge_id = fields.Many2one('accreditation.badge', string="Badge actif", compute='_compute_badge')
    replaces_line_id = fields.Many2one('accreditation.roster.line', string="Remplace", ondelete='set null')
    replaced_by_line_id = fields.Many2one('accreditation.roster.line', string="Remplacé par", ondelete='set null')
    replacement_reason = fields.Text(string="Motif du remplacement")
    notes = fields.Text(string="Notes")

    _unique_person_roster = models.Constraint(
        'unique(roster_id, partner_id)',
        "Cette personne figure déjà dans ce roster.",
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if 'state' in fields_list and res.get('roster_id'):
            roster = self.env['accreditation.roster'].browse(res['roster_id'])
            if roster.list_type == 'final':
                res['state'] = 'selected'
        return res

    @api.depends('dossier_id.active_badge_id')
    def _compute_badge(self):
        for line in self:
            line.badge_id = line.dossier_id.active_badge_id

    def _find_existing_dossier(self):
        self.ensure_one()
        return self.env['accreditation.dossier'].search([
            ('event_id', '=', self.event_id.id),
            ('partner_id', '=', self.partner_id.id),
            ('sport_context_id', '=', self.sport_context_id.id),
            ('state', 'not in', ['cancelled', 'refused']),
        ], order='id desc', limit=1)

    def _ensure_dossier(self):
        self.ensure_one()
        if self.dossier_id and (
            self.dossier_id.state not in ('cancelled', 'refused')
            or self.dossier_id.active_badge_id
        ):
            return self.dossier_id
        # Un dossier existe déjà pour cette personne dans le même cadre sportif
        # (par exemple créé par la liste provisoire) : on le rattache à la nouvelle ligne.
        existing = self._find_existing_dossier()
        if existing:
            existing.write({'roster_line_id': self.id, 'category_id': self.category_id.id})
            self.write({'dossier_id': existing.id})
            return existing
        dossier = self.env['accreditation.dossier'].create({
            'partner_id': self.partner_id.id,
            'event_id': self.event_id.id,
            'category_id': self.category_id.id,
            'sport_context_id': self.sport_context_id.id,
            'roster_line_id': self.id,
            'state': 'pre_registered',
            'photo': self.partner_id.image_1920 or False,
        })
        self.write({'dossier_id': dossier.id})
        return dossier

    def action_withdraw(self):
        for line in self:
            if line.roster_state == 'confirmed' and line.list_type == 'final':
                badge = line.dossier_id.active_badge_id
                if badge:
                    badge.action_revoke("Retrait de la liste finale")
            line.write({'state': 'withdrawn'})
            if line.dossier_id and line.dossier_id.state not in ('cancelled', 'refused'):
                line.dossier_id.action_cancel("Retrait de la liste")
            self.env['accreditation.audit.log'].sudo().log(
                "Retrait roster", line, f"{line.partner_id.display_name} retiré de la liste."
            )
        return True

    def action_promote(self):
        for line in self:
            if line.list_type != 'final' or line.roster_state != 'confirmed':
                raise UserError("Seule une liste finale confirmée peut promouvoir un suppléant.")
            if line.state != 'reserve':
                raise UserError("Cette personne n'est pas un suppléant.")
            line.roster_id._check_final_quota(extra_selected=0, extra_reserve=0)
            # Le quota est vérifié en comptant la ligne promue comme sélectionnée.
            quota = line.sport_context_id.quota_id
            selected = len(line.roster_id.line_ids.filtered(lambda l: l.state == 'selected'))
            if quota and quota.final_max and selected >= quota.final_max:
                raise UserError(
                    f"Quota final atteint : {selected} sélectionnés pour un maximum de {quota.final_max}."
                )
            line.write({'state': 'selected'})
            dossier = line._ensure_dossier()
            if dossier.state == 'pre_registered':
                dossier.action_mark_ready()
            if dossier.state == 'approved':
                dossier._ensure_badge()
            self.env['accreditation.audit.log'].sudo().log(
                "Promotion suppléant", line, f"{line.partner_id.display_name} promu en sélectionné."
            )
        return True

    def action_replace(self):
        self.ensure_one()
        if self.list_type != 'final' or self.roster_state != 'confirmed' or self.state != 'selected':
            raise UserError("Seule une personne retenue sur une liste finale confirmée peut être remplacée.")
        return {
            'type': 'ir.actions.act_window',
            'name': "Remplacer une personne",
            'res_model': 'accreditation.replace.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_old_line_id': self.id},
        }

    def action_open_dossier(self):
        self.ensure_one()
        if not self.dossier_id:
            self._ensure_dossier()
        return {
            'type': 'ir.actions.act_window',
            'name': "Dossier d'accréditation",
            'res_model': 'accreditation.dossier',
            'view_mode': 'form',
            'res_id': self.dossier_id.id,
        }

    def action_open_badge(self):
        self.ensure_one()
        badge = self.dossier_id.active_badge_id
        if not badge:
            raise UserError("Aucun badge actif pour cette ligne.")
        return {
            'type': 'ir.actions.act_window',
            'name': "Badge",
            'res_model': 'accreditation.badge',
            'view_mode': 'form',
            'res_id': badge.id,
        }

    def unlink(self):
        for line in self:
            if line.roster_id.state == 'confirmed':
                raise UserError("Impossible de supprimer une ligne d'un roster confirmé. Utilisez un remplacement ou un retrait.")
        return super().unlink()
