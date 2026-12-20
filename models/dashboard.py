from odoo import api, fields, models


class AccreditationDashboard(models.TransientModel):
    _name = 'accreditation.dashboard'
    _description = "Tableau de bord Accréditation"

    dossier_total = fields.Integer(string="Dossiers", compute='_compute_stats')
    dossier_pre = fields.Integer(string="Pré-dossiers", compute='_compute_stats')
    dossier_ready = fields.Integer(string="Prêts à décider", compute='_compute_stats')
    dossier_approved = fields.Integer(string="Approuvés", compute='_compute_stats')
    dossier_refused = fields.Integer(string="Refusés", compute='_compute_stats')
    dossier_cancelled = fields.Integer(string="Annulés", compute='_compute_stats')
    badge_total = fields.Integer(string="Badges", compute='_compute_stats')
    badge_active = fields.Integer(string="Badges actifs", compute='_compute_stats')
    badge_to_process = fields.Integer(string="À imprimer / remettre", compute='_compute_stats')
    badge_revoked = fields.Integer(string="Badges révoqués", compute='_compute_stats')
    final_lists = fields.Integer(string="Listes finales confirmées", compute='_compute_stats')
    provider_total = fields.Integer(string="Prestataires", compute='_compute_stats')
    scan_total = fields.Integer(string="Scans", compute='_compute_stats')
    scan_denied = fields.Integer(string="Refus d'accès", compute='_compute_stats')
    blacklist_active = fields.Integer(string="Liste noire", compute='_compute_stats')

    @api.depends_context('lang')
    def _compute_display_name(self):
        for dash in self:
            dash.display_name = "Tableau de bord"

    @api.depends()
    def _compute_stats(self):
        Dossier = self.env['accreditation.dossier']
        Badge = self.env['accreditation.badge']
        Roster = self.env['accreditation.roster']
        Scan = self.env['accreditation.scan']
        for dash in self:
            dash.dossier_total = Dossier.search_count([])
            dash.dossier_pre = Dossier.search_count([('state', '=', 'pre_registered')])
            dash.dossier_ready = Dossier.search_count([('state', '=', 'ready')])
            dash.dossier_approved = Dossier.search_count([('state', '=', 'approved')])
            dash.dossier_refused = Dossier.search_count([('state', '=', 'refused')])
            dash.dossier_cancelled = Dossier.search_count([('state', '=', 'cancelled')])
            dash.badge_total = Badge.search_count([])
            dash.badge_active = Badge.search_count([('state', '=', 'active')])
            dash.badge_to_process = Badge.search_count([
                ('state', 'in', ['draft', 'to_print', 'printed', 'issued'])
            ])
            dash.badge_revoked = Badge.search_count([('state', 'in', ['revoked', 'replaced'])])
            dash.final_lists = Roster.search_count([('list_type', '=', 'final'), ('state', '=', 'confirmed')])
            dash.provider_total = self.env['accreditation.provider'].search_count([])
            dash.scan_total = Scan.search_count([])
            dash.scan_denied = Scan.search_count([('result', '=', 'denied')])
            dash.blacklist_active = self.env['accreditation.blacklist'].search_count([('active', '=', True)])

    def _open_dossiers(self, name, domain):
        return {
            'type': 'ir.actions.act_window',
            'name': name,
            'res_model': 'accreditation.dossier',
            'view_mode': 'list,form',
            'domain': domain,
        }

    def _open_badges(self, name, domain):
        return {
            'type': 'ir.actions.act_window',
            'name': name,
            'res_model': 'accreditation.badge',
            'view_mode': 'list,form',
            'domain': domain,
        }

    def action_open_dossiers(self):
        return self._open_dossiers("Dossiers d'accréditation", [])

    def action_open_pre_dossiers(self):
        return self._open_dossiers("Pré-dossiers", [('state', '=', 'pre_registered')])

    def action_open_ready_dossiers(self):
        return self._open_dossiers("Prêts à décider", [('state', '=', 'ready')])

    def action_open_approved_dossiers(self):
        return self._open_dossiers("Dossiers approuvés", [('state', '=', 'approved')])

    def action_open_refused_dossiers(self):
        return self._open_dossiers("Dossiers refusés", [('state', '=', 'refused')])

    def action_open_cancelled_dossiers(self):
        return self._open_dossiers("Dossiers annulés", [('state', '=', 'cancelled')])

    def action_open_badges(self):
        return self._open_badges("Badges", [])

    def action_open_active_badges(self):
        return self._open_badges("Badges actifs", [('state', '=', 'active')])

    def action_open_pending_badges(self):
        return self._open_badges("Badges à traiter", [('state', 'in', ['draft', 'to_print', 'printed', 'issued'])])

    def action_open_revoked_badges(self):
        return self._open_badges("Badges révoqués / remplacés", [('state', 'in', ['revoked', 'replaced'])])

    def action_open_final_rosters(self):
        return {
            'type': 'ir.actions.act_window',
            'name': "Listes finales confirmées",
            'res_model': 'accreditation.roster',
            'view_mode': 'list,form',
            'domain': [('list_type', '=', 'final'), ('state', '=', 'confirmed')],
        }

    def action_open_scans(self):
        return {
            'type': 'ir.actions.act_window',
            'name': "Journal des scans",
            'res_model': 'accreditation.scan',
            'view_mode': 'list,form',
        }

    def action_open_denied_scans(self):
        return {
            'type': 'ir.actions.act_window',
            'name': "Refus d'accès",
            'res_model': 'accreditation.scan',
            'view_mode': 'list,form',
            'domain': [('result', '=', 'denied')],
        }

    def action_open_blacklist(self):
        return {
            'type': 'ir.actions.act_window',
            'name': "Liste noire",
            'res_model': 'accreditation.blacklist',
            'view_mode': 'list,form',
            'domain': [('active', '=', True)],
        }

    def action_open_providers(self):
        return {
            'type': 'ir.actions.act_window',
            'name': "Prestataires",
            'res_model': 'accreditation.provider',
            'view_mode': 'list,form',
        }

    def action_open_scan_wizard(self):
        return self.env['ir.actions.actions']._for_xml_id(
            'sport_accreditation.action_accreditation_scan_wizard'
        )

    def action_open_audit_log(self):
        return self.env['ir.actions.actions']._for_xml_id(
            'sport_accreditation.action_accreditation_audit_log'
        )
