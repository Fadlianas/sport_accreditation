from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class AccreditationDocument(models.Model):
    _name = 'accreditation.document'
    _description = "Document d'un dossier d'accréditation"
    _order = 'dossier_id, id'

    dossier_id = fields.Many2one('accreditation.dossier', string="Dossier", required=True, ondelete='cascade', index=True)
    document_type_id = fields.Many2one(
        'accreditation.document.type', string="Type de document", required=True, ondelete='restrict',
    )
    name = fields.Char(string="Libellé", required=True)
    file = fields.Binary(string="Fichier", attachment=True)
    filename = fields.Char(string="Nom du fichier")
    state = fields.Selection([
        ('pending', 'À vérifier'),
        ('valid', 'Valide'),
        ('rejected', 'Rejeté'),
    ], string="Statut", default='pending', required=True)
    verified_by_id = fields.Many2one('res.users', string="Vérifié par", readonly=True)
    verified_on = fields.Datetime(string="Vérifié le", readonly=True)
    expiry_date = fields.Date(string="Date d'expiration")
    notes = fields.Text(string="Notes")

    _PROVIDER_ONLY_DOC_FIELDS = ('name', 'file', 'filename', 'expiry_date', 'notes', 'document_type_id')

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
                vals['state'] = 'pending'
                vals.pop('verified_by_id', None)
                vals.pop('verified_on', None)
            if not vals.get('name') and vals.get('document_type_id'):
                doc_type = self.env['accreditation.document.type'].browse(vals['document_type_id'])
                vals['name'] = doc_type.name
        docs = super().create(vals_list)
        if provider_only:
            # Re-vérifie le domaine d'accès après création (dossier du prestataire).
            docs.check_access('read')
        return docs

    def write(self, vals):
        if vals and self._is_provider_only():
            forbidden = set(vals) - set(self._PROVIDER_ONLY_DOC_FIELDS)
            if forbidden:
                raise AccessError(
                    "Un prestataire ne peut pas modifier le statut de vérification d'un document."
                )
        return super().write(vals)

    def action_validate(self):
        for doc in self:
            if doc.document_type_id.requires_expiry and not doc.expiry_date:
                raise UserError("La date d'expiration est obligatoire pour ce type de document.")
            doc.write({
                'state': 'valid',
                'verified_by_id': self.env.user.id,
                'verified_on': fields.Datetime.now(),
            })
            self.env['accreditation.audit.log'].sudo().log(
                "Validation document", doc.dossier_id,
                f"{doc.name} validé pour {doc.dossier_id.partner_id.display_name}.",
            )
        return True

    def action_reject(self):
        for doc in self:
            doc.write({
                'state': 'rejected',
                'verified_by_id': self.env.user.id,
                'verified_on': fields.Datetime.now(),
            })
            self.env['accreditation.audit.log'].sudo().log(
                "Rejet document", doc.dossier_id,
                f"{doc.name} rejeté pour {doc.dossier_id.partner_id.display_name}.",
            )
        return True
