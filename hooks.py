ICON_URL = '/sport_accreditation/static/description/icon.png?v=1.2.0'


def refresh_module_icon(env):
    """Versionne l'URL de l'icône pour contourner le cache statique de 7 jours."""
    module = env['ir.module.module'].search([('name', '=', 'sport_accreditation')], limit=1)
    if module:
        module.write({'icon': ICON_URL})


def post_init_hook(env):
    """Charge le jeu de démonstration complet lorsque les données de démo sont activées."""
    refresh_module_icon(env)
    module = env['ir.module.module'].search([('name', '=', 'sport_accreditation')], limit=1)
    if module.demo:
        from .demo.seed import seed_demo_data
        seed_demo_data(env)
