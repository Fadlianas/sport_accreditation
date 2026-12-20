ICON_URL = '/sport_accreditation/static/description/icon.png?v=1.2.2'
MENU_WEB_ICON = 'sport_accreditation,static/description/icon.png'


def refresh_module_icon(env):
    """Versionne l'icône et force le recalcul de l'icône du menu racine.

    L'icône du module est servie comme fichier statique avec un cache
    navigateur d'une semaine : le suffixe ``?v=...`` évite de réafficher une
    ancienne icône en cache. Le menu racine stocke l'image dans un attachment
    ``web_icon_data`` ; réécrire ``web_icon`` force sa reconstruction depuis
    ``static/description/icon.png``.
    """
    module = env['ir.module.module'].search([('name', '=', 'sport_accreditation')], limit=1)
    if module:
        module.write({'icon': ICON_URL})
    menu = env.ref('sport_accreditation.menu_accreditation_root', raise_if_not_found=False)
    if menu:
        menu.write({'web_icon': MENU_WEB_ICON})


def post_init_hook(env):
    """Charge le jeu de démonstration complet lorsque les données de démo sont activées."""
    refresh_module_icon(env)
    module = env['ir.module.module'].search([('name', '=', 'sport_accreditation')], limit=1)
    if module.demo:
        from .demo.seed import seed_demo_data
        seed_demo_data(env)
