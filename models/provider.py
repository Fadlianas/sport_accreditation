from odoo import api, fields, models
from odoo.exceptions import ValidationError


class AccreditationProvider(models.Model):
    _name = 'accreditation.provider'
    _description = "Société prestataire"
    _order = 'name'

    name = fields.Char(string="Société", required=True)
    code = fields.Char(string="Code", required=True)
    partner_id = fields.Many2one('res.partner', string="Contact société", domain="[('is_company', '=', True)]")
    contact_name = fields.Char(string="Personne de contact")
    email = fields.Char(string="Email")
    phone = fields.Char(string="Téléphone")
    user_ids = fields.Many2many('res.users', string="Utilisateurs du prestataire")
    person_ids = fields.One2many('accreditation.provider.person', 'provider_id', string="Personnels")
    active = fields.Boolean(default=True)
    notes = fields.Text(string="Notes")

    _code_uniq = models.Constraint('unique(code)', "Le code du prestataire doit être unique.")


class AccreditationProviderPerson(models.Model):
    _name = 'accreditation.provider.person'
    _description = "Personnel d'un prestataire"
    _order = 'provider_id, id'

    provider_id = fields.Many2one('accreditation.provider', string="Société prestataire", required=True, ondelete='cascade')
    partner_id = fields.Many2one('res.partner', string="Personne", required=True, ondelete='restrict')
    name = fields.Char(string="Nom", compute='_compute_name', store=True)
    event_id = fields.Many2one('accreditation.event', string="Événement", required=True, ondelete='restrict')
    category_id = fields.Many2one('accreditation.category', string="Catégorie", required=True, ondelete='restrict')
    job_title = fields.Char(string="Fonction")
    valid_from = fields.Date(string="Du")
    valid_to = fields.Date(string="Au")
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('active', 'Actif'),
        ('suspended', 'Suspendu'),
        ('revoked', 'Révoqué'),
    ], string="Statut", default='draft', required=True)
    dossier_id = fields.Many2one('accreditation.dossier', string="Dossier", readonly=True, copy=False)
    badge_id = fields.Many2one('accreditation.badge', string="Badge actif", compute='_compute_badge')
    notes = fields.Text(string="Notes")

    @api.depends('partner_id.name')
    def _compute_name(self):
        for person in self:
            person.name = person.partner_id.display_name or "Personnel prestataire"

    @api.depends('dossier_id.active_badge_id')
    def _compute_badge(self):
        for person in self:
            person.badge_id = person.dossier_id.active_badge_id

    @api.constrains('valid_from', 'valid_to')
    def _check_dates(self):
        for person in self:
            if person.valid_from and person.valid_to and person.valid_to < person.valid_from:
                raise ValidationError("La période de validité du personnel prestataire est invalide.")

    def action_create_dossier(self):
        for person in self:
            if not person.dossier_id:
                dossier = self.env['accreditation.dossier'].create({
                    'partner_id': person.partner_id.id,
                    'event_id': person.event_id.id,
                    'category_id': person.category_id.id,
                    'provider_id': person.provider_id.id,
                    'provider_person_id': person.id,
                    'photo': person.partner_id.image_1920 or False,
                    'state': 'pre_registered',
                })
                person.write({'dossier_id': dossier.id})
                self.env['accreditation.audit.log'].sudo().log(
                    "Création dossier prestataire", dossier,
                    f"{person.partner_id.display_name} ({person.provider_id.name}).",
                )
        return True

    def action_open_dossier(self):
        self.ensure_one()
        if not self.dossier_id:
            self.action_create_dossier()
        return {
            'type': 'ir.actions.act_window',
            'name': "Dossier d'accréditation",
            'res_model': 'accreditation.dossier',
            'view_mode': 'form',
            'res_id': self.dossier_id.id,
        }

    def action_open_badge(self):
        self.ensure_one()
        if not self.badge_id:
            raise ValidationError("Aucun badge actif pour ce personnel prestataire.")
        return {
            'type': 'ir.actions.act_window',
            'name': "Badge",
            'res_model': 'accreditation.badge',
            'view_mode': 'form',
            'res_id': self.badge_id.id,
        }
