from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    accreditation_dossier_ids = fields.One2many(
        'accreditation.dossier', 'partner_id', string="Dossiers d'accréditation",
    )
    accreditation_badge_ids = fields.One2many(
        'accreditation.badge', 'partner_id', string="Badges d'accréditation",
    )
    accreditation_dossier_count = fields.Integer(
        string="Dossiers", compute='_compute_accreditation_counts',
    )
    accreditation_badge_count = fields.Integer(
        string="Badges actifs", compute='_compute_accreditation_counts',
    )
    identity_document_type = fields.Selection([
        ('passport', 'Passeport'),
        ('id_card', "Carte d'identité"),
        ('other', 'Autre'),
    ], string="Type de pièce d'identité")
    identity_document_number = fields.Char(string="Numéro de pièce d'identité")

    @api.depends('accreditation_dossier_ids', 'accreditation_badge_ids.state')
    def _compute_accreditation_counts(self):
        for partner in self:
            partner.accreditation_dossier_count = len(partner.accreditation_dossier_ids)
            partner.accreditation_badge_count = len(partner.accreditation_badge_ids.filtered(
                lambda b: b.state in ('printed', 'issued', 'active')
            ))

    def action_open_accreditation_dossiers(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': "Dossiers d'accréditation",
            'res_model': 'accreditation.dossier',
            'view_mode': 'list,form',
            'domain': [('partner_id', '=', self.id)],
            'context': {'default_partner_id': self.id},
        }

    def action_open_accreditation_badges(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': "Badges d'accréditation",
            'res_model': 'accreditation.badge',
            'view_mode': 'list,form',
            'domain': [('partner_id', '=', self.id)],
            'context': {'default_partner_id': self.id},
        }
