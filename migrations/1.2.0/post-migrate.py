"""Recalcule l'icône du menu racine et versionne l'URL de l'icône pour la 1.2.0.

Le fichier `static/description/icon.png` reste l'icône fournie par le projet.
On force la reconstruction de l'attachment `web_icon_data` et on ajoute un
paramètre de version à l'URL de l'icône de l'application pour que le navigateur
ne réutilise pas une ancienne icône mise en cache pendant 7 jours.
"""
from odoo import SUPERUSER_ID, api
from odoo.addons.sport_accreditation.hooks import refresh_module_icon


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    menu = env.ref('sport_accreditation.menu_accreditation_root', raise_if_not_found=False)
    if menu:
        menu.write({'web_icon': 'sport_accreditation,static/description/icon.png'})
    refresh_module_icon(env)
