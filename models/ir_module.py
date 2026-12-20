"""Compatibilité de l'icône du module avec les URL versionnées.

Odoo expose l'icône d'une application dans la liste des Apps via le champ
`ir.module.module.icon`, servi comme fichier statique avec un cache navigateur
d'une semaine. Pour que le remplacement de l'icône soit visible immédiatement,
le module utilise une URL suffixée (`?v=...`). Ce petit héritage retire la
query string avant la lecture du fichier pour que le champ binaire
`icon_image` continue de fonctionner normalement.
"""
from textwrap import dedent

from odoo import api, models
from odoo.modules.module import Manifest
from odoo.tools import BinaryBytes
from odoo.tools.business_data import get_flag
from odoo.tools.misc import file_open


class IrModuleModule(models.Model):
    _inherit = 'ir.module.module'

    @staticmethod
    def get_values_from_terp(terp):
        # Reprend la conversion standard d'Odoo et versionne uniquement l'icône
        # de ce module pour contourner son cache statique de 7 jours.
        values = {
            'description': dedent(terp.get('description', '')),
            'shortdesc': terp.get('name', ''),
            'author': terp.get('author', 'Unknown'),
            'maintainer': terp.get('maintainer', False),
            'contributors': ', '.join(terp.get('contributors', [])) or False,
            'website': terp.get('website', ''),
            'license': terp.get('license', 'LGPL-3'),
            'sequence': terp.get('sequence', 100),
            'application': terp.get('application', False),
            'auto_install': terp.get('auto_install', False) is not False,
            'icon': terp.get('icon', False),
            'summary': terp.get('summary', ''),
            'url': terp.get('url') or terp.get('live_test_url', ''),
            'to_buy': False,
            'iap_paid_service': terp.get('iap_paid_service', False),
        }
        if terp.get('name') == 'sport_accreditation':
            values['icon'] = '/sport_accreditation/static/description/icon.png?v=1.2.0'
        return values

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
