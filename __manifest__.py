{
    'name': "Système d'Accréditation",
    'summary': "Accréditation, badges et contrôle d'accès pour événements sportifs",
    'description': """
Système d'Accréditation
=======================
Module Odoo de gestion de l'accréditation et du contrôle d'accès aux
événements sportifs.

Il couvre le roster nominatif (liste provisoire puis liste finale), les
pré-dossiers et dossiers d'accréditation, les badges et leurs droits de
zone, le contrôle d'accès avec journal des scans, les prestataires, le
reporting et l'audit.

Les données des modules partenaires (Inscription Sportive, RH &
Volontaires, etc.) sont simulées dans ce module pour permettre une
démonstration autonome. Les contrats d'interface restent isolés afin de
pouvoir être remplacés par les données réelles des autres modules.
    """,
    'author': "Projet ERP — Groupe 3",
    'website': "https://github.com/",
    'category': 'Operations/Event Management',
    'version': '1.1.0',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'web'],
    'data': [
        'security/security.xml',
        'security/ir.access.csv',
        'data/sequences.xml',
        'data/config_data.xml',
        'data/cron.xml',
        'views/event_views.xml',
        'views/referential_views.xml',
        'views/roster_views.xml',
        'views/dossier_views.xml',
        'views/badge_views.xml',
        'views/access_views.xml',
        'views/provider_views.xml',
        'views/audit_views.xml',
        'views/dashboard_views.xml',
        'views/settings_views.xml',
        'views/wizard_views.xml',
        'views/menus.xml',
        'report/badge_report.xml',
        'report/badge_template.xml',
    ],
    'demo': [
        'demo/demo.xml',
    ],
    'assets': {
        'web._assets_primary_variables': [
            'sport_accreditation/static/src/scss/primary_variables.scss',
        ],
        'web.assets_backend': [
            'sport_accreditation/static/src/scss/accreditation.scss',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': True,
    'auto_install': False,
}
