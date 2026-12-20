"""Rafraîchit l'icône du menu racine lors du passage en 1.1.0.

Le champ `web_icon_data` est stocké dans un ir.attachment. Modifier le fichier
PNG sur disque ne recalcule pas cet attachment : on force donc sa
recalculculation à la mise à jour du module.
"""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    menu = env.ref('sport_accreditation.menu_accreditation_root', raise_if_not_found=False)
    if menu and menu.web_icon:
        menu.write({'web_icon': menu.web_icon})
