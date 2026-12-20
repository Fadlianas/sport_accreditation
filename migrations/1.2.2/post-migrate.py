"""Réapplique l'URL versionnée de l'icône et rafraîchit l'icône du menu racine (1.2.2).

Les versions précédentes pouvaient réinitialiser l'URL de l'icône du module
sans suffixe de cache lors d'une mise à jour, réaffichant une ancienne icône
déjà en cache dans le navigateur. Ce script réapplique l'URL versionnée et
force la reconstruction de l'attachment `web_icon_data` du menu racine.
"""
from odoo import SUPERUSER_ID, api
from odoo.addons.sport_accreditation.hooks import refresh_module_icon


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    refresh_module_icon(env)
