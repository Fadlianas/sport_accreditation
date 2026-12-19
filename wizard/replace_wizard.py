from odoo import api, fields, models
from odoo.exceptions import UserError


class AccreditationReplaceWizard(models.TransientModel):
    _name = 'accreditation.replace.wizard'
    _description = "Assistant de remplacement d'une personne sur la liste finale"

    old_line_id = fields.Many2one(
        'accreditation.roster.line', string="Personne à remplacer",
        required=True, readonly=True, ondelete='cascade',
    )
    roster_id = fields.Many2one('accreditation.roster', string="Roster", related='old_line_id.roster_id', readonly=True)
    event_id = fields.Many2one('accreditation.event', string="Événement", related='old_line_id.event_id', readonly=True)
    old_partner_id = fields.Many2one('res.partner', string="Ancienne personne", related='old_line_id.partner_id', readonly=True)
    old_badge_id = fields.Many2one('accreditation.badge', string="Badge à révoquer", compute='_compute_old_badge')
    new_partner_id = fields.Many2one('res.partner', string="Nouvelle personne", required=True)
    new_category_id = fields.Many2one('accreditation.category', string="Catégorie", required=True)
    reason = fields.Text(string="Motif du remplacement", required=True)
    new_line_id = fields.Many2one('accreditation.roster.line', string="Nouvelle ligne", readonly=True)

    @api.depends('old_line_id.dossier_id.active_badge_id')
    def _compute_old_badge(self):
        for wiz in self:
            wiz.old_badge_id = wiz.old_line_id.dossier_id.active_badge_id

    @api.onchange('old_line_id')
    def _onchange_old_line(self):
        if self.old_line_id:
            self.new_category_id = self.old_line_id.category_id

    def action_replace(self):
        self.ensure_one()
        old_line = self.old_line_id
        roster = old_line.roster_id
        if old_line.list_type != 'final' or old_line.roster_state != 'confirmed' or old_line.state != 'selected':
            raise UserError("La personne doit être retenue sur une liste finale confirmée.")
        if not self.new_partner_id or not self.new_category_id:
            raise UserError("Sélectionnez la nouvelle personne et sa catégorie.")
        if roster.line_ids.filtered(lambda l: l.partner_id == self.new_partner_id and l.id != old_line.id):
            raise UserError("Cette personne figure déjà dans le roster.")
        roster._check_final_quota()

        existing_versions = self.env['accreditation.roster'].search([
            ('event_id', '=', roster.event_id.id),
            ('sport_context_id', '=', roster.sport_context_id.id),
            ('list_type', '=', 'final'),
        ]).mapped('version')
        new_version = max(existing_versions or [0]) + 1
        roster.write({'version': new_version})

        old_badge = old_line.dossier_id.active_badge_id
        if old_badge:
            old_badge.action_revoke(f"Remplacement par {self.new_partner_id.display_name}")

        new_line = self.env['accreditation.roster.line'].create({
            'roster_id': roster.id,
            'partner_id': self.new_partner_id.id,
            'category_id': self.new_category_id.id,
            'role': old_line.role,
            'state': 'selected',
            'replaces_line_id': old_line.id,
            'replacement_reason': self.reason,
        })
        old_line.write({
            'state': 'replaced',
            'replaced_by_line_id': new_line.id,
            'replacement_reason': self.reason,
        })
        if old_line.dossier_id and old_line.dossier_id.state not in ('cancelled', 'refused'):
            old_line.dossier_id.action_cancel(f"Remplacé par {self.new_partner_id.display_name}")

        dossier = new_line._ensure_dossier()
        dossier.action_mark_ready()
        # Si la catégorie ne demande aucun document, que la photo est disponible
        # et qu'aucun autre blocage n'existe, le remplacement peut être finalisé immédiatement.
        other_blocks = (dossier.approval_block_reason or '').replace(
            "Éligibilité non confirmée", ""
        ).strip(" ;")
        photo_ok = (not dossier.category_id.requires_photo) or bool(dossier.photo)
        if photo_ok and dossier.documents_ok and not other_blocks:
            dossier.write({'eligibility_ok': True})
            dossier.action_approve()
            dossier._ensure_badge()

        self.write({'new_line_id': new_line.id})
        self.env['accreditation.audit.log'].sudo().log(
            "Remplacement liste finale", roster,
            f"{old_line.partner_id.display_name} remplacé par {self.new_partner_id.display_name} (version {new_version}).",
        )
        return {
            'type': 'ir.actions.act_window',
            'name': "Dossier de la nouvelle personne",
            'res_model': 'accreditation.dossier',
            'view_mode': 'form',
            'res_id': dossier.id,
        }
