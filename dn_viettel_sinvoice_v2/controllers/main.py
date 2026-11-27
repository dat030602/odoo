# -*- coding: utf-8 -*-
from odoo import http, _
from odoo.http import request


class SaasViettel(http.Controller):

    @http.route('/saas/viettel/update-expired', type='jsonrpc', auth='public', methods=["POST"], csrf=False)
    def update_expired(self, **kwargs):
        data = request.get_json_data() or {}
        if data.get('date_expired'):
            request.env['ir.config_parameter'].sudo().set_param('viettel.expire_date', data['date_expired'])
        return {'success': True}
