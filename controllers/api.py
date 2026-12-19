from odoo import fields, http
from odoo.http import request


class AccreditationApiController(http.Controller):
    """Endpoint optionnel et versionné pour terminaux externes de contrôle."""

    @http.route('/api/accreditation/v1/check', type='jsonrpc', auth='public', methods=['POST'], csrf=False)
    def check_access(self, **kwargs):
        payload = dict(kwargs or {})
        try:
            data = request.get_json_data()
            if isinstance(data, dict):
                payload.update({k: v for k, v in data.items() if k not in payload or payload[k] in (None, '')})
        except Exception:
            pass

        Param = request.env['ir.config_parameter'].sudo()
        expected_key = Param.get_str('sport_accreditation.api_key')
        provided_key = payload.get('api_key')
        if not expected_key or provided_key != expected_key:
            return {'ok': False, 'error': 'unauthorized', 'message': "Clé API absente ou invalide."}

        zone_code = (payload.get('zone_code') or '').strip()
        event_code = (payload.get('event_code') or '').strip()
        token = payload.get('token')
        badge_number = payload.get('badge_number')
        if not zone_code:
            return {'ok': False, 'error': 'missing_zone', 'message': "zone_code est obligatoire."}
        if not token and not badge_number:
            return {'ok': False, 'error': 'missing_badge', 'message': "token ou badge_number est obligatoire."}

        zone_domain = [('code', '=', zone_code), ('active', '=', True)]
        if event_code:
            zone_domain.append(('event_id.code', '=', event_code))
        zone = request.env['accreditation.zone'].sudo().search(zone_domain, limit=1)
        if not zone:
            return {'ok': False, 'error': 'zone_not_found', 'message': "Zone introuvable."}

        terminal = request.env['accreditation.terminal']
        terminal_code = (payload.get('terminal_code') or '').strip()
        if terminal_code:
            terminal = request.env['accreditation.terminal'].sudo().search([('code', '=', terminal_code)], limit=1)

        scan = request.env['accreditation.scan'].sudo().process_scan(
            zone_id=zone.id,
            token=token,
            badge_number=badge_number,
            terminal_id=terminal.id if terminal else None,
            direction=payload.get('direction') or 'entry',
            terminal_name=terminal_code or 'API externe',
        )
        return {
            'ok': scan.result == 'granted',
            'result': scan.result,
            'reason': scan.reason or '',
            'scan_id': scan.id,
            'scanned_at': fields.Datetime.to_string(scan.scanned_at),
            'zone': zone.code,
            'badge_number': scan.badge_id.badge_number if scan.badge_id else None,
            'partner': scan.badge_id.partner_id.display_name if scan.badge_id else None,
        }
