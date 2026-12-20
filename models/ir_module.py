"""Compatibilité de l'icône du module avec les URL versionnées.

Odoo expose l'icône d'une application dans la liste des Apps via le champ
`ir.module.module.icon`, servi comme fichier statique avec un cache navigateur
d'une semaine. Pour que le remplacement de l'icône soit visible immédiatement,
le module utilise une URL suffixée (`?v=...`).

`update_list()` réécrit normalement `icon` avec la valeur du manifeste (sans
query string) à chaque mise à jour de la liste des applications. On réapplique
donc l'URL versionnée après l'appel standard. Le petit héritage de
`_get_icon_image()` retire la query string avant la lecture du fichier pour que
le champ binaire `icon_image` continue de fonctionner normalement.
"""
from odoo import api, models
from odoo.addons.sport_accreditation.hooks import refresh_module_icon
from odoo.modules.module import Manifest
from odoo.tools import BinaryBytes
from odoo.tools.business_data import get_flag
from odoo.tools.misc import file_open


class IrModuleModule(models.Model):
    _inherit = 'ir.module.module'

    @api.model
    def update_list(self):
        res = super().update_list()
        refresh_module_icon(self.env)
        return res

    @api.model
    def refresh_sport_accreditation_icon(self):
        """Appelé par les données du module pour rafraîchir l'icône à chaque mise à jour."""
        refresh_module_icon(self.env)
        return True

    @api.depends('icon')
    def _get_icon_image(self):
        self.icon_image = ''
        self.icon_flag = ''
        for module in self:
            if not module.id:
                continue
            manifest = self.get_module_info(module.name)
            if module.icon:
                path = module.icon
            elif manifest:
                path = manifest.get('icon', '')
            else:
                path = Manifest.for_addon('base').icon
            path = path.removeprefix('/').split('?', 1)[0].split('#', 1)[0]
            if path:
                try:
                    with file_open(path, 'rb', filter_ext=('.png', '.svg', '.gif', '.jpeg', '.jpg')) as f:
                        module.icon_image = BinaryBytes(f.read())
                except OSError:
                    module.icon_image = False
            countries = manifest.get('countries', []) if manifest else []
            country_code = len(countries) == 1 and countries[0]
            module.icon_flag = get_flag(country_code.upper()) if country_code else ''
