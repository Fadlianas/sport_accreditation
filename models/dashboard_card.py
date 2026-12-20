import json

from odoo import api, fields, models


class AccreditationDashboardCard(models.Model):
    """Cartes du tableau de bord, exposées en lecture seule via une vue SQL.

    La vue est recalculée à chaque lecture : les compteurs restent donc
    toujours à jour, sans synchronisation manuelle ni données temporaires.
    """
    _name = 'accreditation.dashboard.card'
    _description = "Carte du tableau de bord d'accréditation"
    _auto = False
    _order = 'sequence, id'

    name = fields.Char(string="Libellé", readonly=True)
    subtitle = fields.Char(string="Sous-titre", readonly=True)
    hint = fields.Char(string="Précision", readonly=True)
    section = fields.Selection([
        ('dossiers', 'Dossiers'),
        ('badges', 'Badges'),
        ('controle', 'Contrôle & pilotage'),
        ('actions', 'Raccourcis'),
    ], string="Section", readonly=True)
    card_type = fields.Selection([
        ('metric', 'Indicateur'),
        ('action', 'Action'),
        ('flow', 'Flux'),
    ], string="Type de carte", readonly=True)
    value = fields.Integer(string="Valeur", readonly=True)
    tone = fields.Selection([
        ('blue', 'Bleu'),
        ('green', 'Vert'),
        ('amber', 'Ambre'),
        ('red', 'Rouge'),
        ('purple', 'Violet'),
        ('slate', 'Ardoise'),
    ], string="Tonalité", readonly=True)
    icon = fields.Selection([
        ('scan', 'Scan'),
        ('audit', 'Audit'),
    ], string="Icône", readonly=True)
    sequence = fields.Integer(string="Séquence", readonly=True)
    target_model = fields.Char(string="Modèle cible", readonly=True)
    domain_json = fields.Text(string="Domaine", readonly=True)
    view_mode = fields.Char(string="Mode de vue", readonly=True)
    action_xmlid = fields.Char(string="Action XML", readonly=True)

    def init(self):
        self.env.cr.execute("DROP VIEW IF EXISTS accreditation_dashboard_card CASCADE")
        self.env.cr.execute("""
            CREATE VIEW accreditation_dashboard_card AS
            SELECT
                1::int AS id,
                'Dossiers'::varchar AS name,
                NULL::varchar AS subtitle,
                'Tous les dossiers'::varchar AS hint,
                'dossiers'::varchar AS section,
                'metric'::varchar AS card_type,
                (SELECT count(*) FROM accreditation_dossier)::int AS value,
                'blue'::varchar AS tone,
                NULL::varchar AS icon,
                10::int AS sequence,
                'accreditation.dossier'::varchar AS target_model,
                '[]'::text AS domain_json,
                'list,form'::varchar AS view_mode,
                NULL::varchar AS action_xmlid
            UNION ALL
            SELECT
                2, 'Pré-dossiers', NULL, 'À instruire', 'dossiers', 'metric',
                (SELECT count(*) FROM accreditation_dossier WHERE state = 'pre_registered')::int,
                'amber', NULL, 20, 'accreditation.dossier',
                '[["state", "=", "pre_registered"]]', 'list,form', NULL
            UNION ALL
            SELECT
                3, 'Prêts à décider', NULL, 'Pièces complètes', 'dossiers', 'metric',
                (SELECT count(*) FROM accreditation_dossier WHERE state = 'ready')::int,
                'purple', NULL, 30, 'accreditation.dossier',
                '[["state", "=", "ready"]]', 'list,form', NULL
            UNION ALL
            SELECT
                4, 'Approuvés', NULL, 'Décision favorable', 'dossiers', 'metric',
                (SELECT count(*) FROM accreditation_dossier WHERE state = 'approved')::int,
                'green', NULL, 40, 'accreditation.dossier',
                '[["state", "=", "approved"]]', 'list,form', NULL
            UNION ALL
            SELECT
                5, 'Refusés', NULL, 'Décision défavorable', 'dossiers', 'metric',
                (SELECT count(*) FROM accreditation_dossier WHERE state = 'refused')::int,
                'red', NULL, 50, 'accreditation.dossier',
                '[["state", "=", "refused"]]', 'list,form', NULL
            UNION ALL
            SELECT
                6, 'Annulés', NULL, 'Dossiers clos', 'dossiers', 'metric',
                (SELECT count(*) FROM accreditation_dossier WHERE state = 'cancelled')::int,
                'slate', NULL, 60, 'accreditation.dossier',
                '[["state", "=", "cancelled"]]', 'list,form', NULL
            UNION ALL
            SELECT
                7, 'Badges', NULL, 'Tous les badges', 'badges', 'metric',
                (SELECT count(*) FROM accreditation_badge)::int,
                'blue', NULL, 10, 'accreditation.badge',
                '[]', 'list,form', NULL
            UNION ALL
            SELECT
                8, 'Badges actifs', NULL, 'Utilisables au contrôle', 'badges', 'metric',
                (SELECT count(*) FROM accreditation_badge WHERE state = 'active')::int,
                'green', NULL, 20, 'accreditation.badge',
                '[["state", "=", "active"]]', 'list,form', NULL
            UNION ALL
            SELECT
                9, 'À imprimer / remettre', NULL, 'Cycle en cours', 'badges', 'metric',
                (SELECT count(*) FROM accreditation_badge WHERE state IN ('draft', 'to_print', 'printed', 'issued'))::int,
                'amber', NULL, 30, 'accreditation.badge',
                '[["state", "in", ["draft", "to_print", "printed", "issued"]]]', 'list,form', NULL
            UNION ALL
            SELECT
                10, 'Révoqués / remplacés', NULL, 'Badges invalidés', 'badges', 'metric',
                (SELECT count(*) FROM accreditation_badge WHERE state IN ('revoked', 'replaced'))::int,
                'red', NULL, 40, 'accreditation.badge',
                '[["state", "in", ["revoked", "replaced"]]]', 'list,form', NULL
            UNION ALL
            SELECT
                11, 'Scans enregistrés', NULL, 'Journal complet', 'controle', 'metric',
                (SELECT count(*) FROM accreditation_scan)::int,
                'blue', NULL, 10, 'accreditation.scan',
                '[]', 'list,form', NULL
            UNION ALL
            SELECT
                12, 'Refus d''accès', NULL, 'Contrôles refusés', 'controle', 'metric',
                (SELECT count(*) FROM accreditation_scan WHERE result = 'denied')::int,
                'red', NULL, 20, 'accreditation.scan',
                '[["result", "=", "denied"]]', 'list,form', NULL
            UNION ALL
            SELECT
                13, 'Liste noire active', NULL, 'Personnes bloquées', 'controle', 'metric',
                (SELECT count(*) FROM accreditation_blacklist WHERE active IS TRUE)::int,
                'red', NULL, 30, 'accreditation.blacklist',
                '[["active", "=", true]]', 'list,form', NULL
            UNION ALL
            SELECT
                14, 'Listes finales confirmées', NULL, 'Rosters finalisés', 'controle', 'metric',
                (SELECT count(*) FROM accreditation_roster WHERE list_type = 'final' AND state = 'confirmed')::int,
                'purple', NULL, 40, 'accreditation.roster',
                '[["list_type", "=", "final"], ["state", "=", "confirmed"]]', 'list,form', NULL
            UNION ALL
            SELECT
                15, 'Prestataires', NULL, 'Sociétés enregistrées', 'controle', 'metric',
                (SELECT count(*) FROM accreditation_provider)::int,
                'slate', NULL, 50, 'accreditation.provider',
                '[]', 'list,form', NULL
            UNION ALL
            SELECT
                16, 'Contrôle d''accès', 'Scanner un badge ou saisir un code', NULL, 'actions', 'action',
                0, 'blue', 'scan', 10, NULL, NULL, NULL,
                'sport_accreditation.action_accreditation_scan_wizard'
            UNION ALL
            SELECT
                17, 'Journal d''audit', 'Consulter les actions sensibles', NULL, 'actions', 'action',
                0, 'slate', 'audit', 20, NULL, NULL, NULL,
                'sport_accreditation.action_accreditation_audit_log'
            UNION ALL
            SELECT
                18, 'Flux d''accréditation', NULL, NULL, 'actions', 'flow',
                0, 'slate', NULL, 30, NULL, NULL, NULL, NULL
        """)

    def action_open(self):
        self.ensure_one()
        if self.action_xmlid:
            action = self.env['ir.actions.actions']._for_xml_id(self.action_xmlid)
            return dict(action)
        domain = []
        if self.domain_json:
            try:
                domain = json.loads(self.domain_json)
            except (TypeError, ValueError):
                domain = []
        return {
            'type': 'ir.actions.act_window',
            'name': self.name,
            'res_model': self.target_model,
            'view_mode': self.view_mode or 'list,form',
            'domain': domain,
            'target': 'current',
        }
