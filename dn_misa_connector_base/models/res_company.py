# -*- coding: utf-8 -*-
import json
import logging
import time
import requests

from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ResCompany(models.Model):
    _inherit = 'res.company'

    def _misa_request(self, service_type, endpoint, base_url=None, method='GET', headers=None, json_data=None, data=None, params=None):
        """Unified HTTP request executor logging into misa.api.log.
        Callable by any MISA module (meinvoice, inbot, etc.).
        """
        self.ensure_one()
        url = endpoint
        if not (url.startswith('http://') or url.startswith('https://')):
            if not base_url:
                raise UserError(_("Base URL is required to execute MISA API request."))
            url = f"{base_url.rstrip('/')}/{endpoint.lstrip('/')}"

        headers = headers or {}
        req_body = json.dumps(json_data, ensure_ascii=False) if json_data else (data if isinstance(data, str) else json.dumps(data) if data else None)

        start_time = time.time()
        is_success = False
        error_code = None
        error_message = None
        status_code = 0
        resp_text = ''
        res_json = None

        try:
            resp = requests.request(
                method=method,
                url=url,
                headers=headers,
                data=data if not json_data else None,
                json=json_data,
                params=params,
                timeout=45
            )
            duration = time.time() - start_time
            status_code = resp.status_code
            resp_text = resp.text

            try:
                res_json = resp.json()
            except Exception:
                res_json = None

            if 200 <= status_code < 300:
                if isinstance(res_json, dict):
                    success_flag = res_json.get('Success', res_json.get('success', res_json.get('isSuccess', True)))
                    if success_flag:
                        is_success = True
                    else:
                        is_success = False
                        error_code = res_json.get('ErrorCode') or res_json.get('errorCode') or str(status_code)
                        error_message = res_json.get('ErrorMessage') or res_json.get('description') or res_json.get('error') or resp_text
                else:
                    is_success = True
            else:
                is_success = False
                error_code = str(status_code)
                if isinstance(res_json, dict):
                    error_message = res_json.get('ErrorMessage') or res_json.get('description') or res_json.get('error') or resp_text
                else:
                    error_message = resp_text

        except Exception as e:
            duration = time.time() - start_time
            is_success = False
            error_code = 'EXCEPTION'
            error_message = str(e)

        self.env['misa.api.log'].sudo().create({
            'name': f"[{service_type.upper()}] {method} {endpoint}",
            'company_id': self.id,
            'service_type': service_type,
            'endpoint': url,
            'http_method': method,
            'request_headers': json.dumps(headers, ensure_ascii=False) if headers else None,
            'request_body': req_body,
            'response_status': status_code,
            'response_body': resp_text[:10000] if resp_text else None,
            'duration': duration,
            'is_success': is_success,
            'error_code': error_code,
            'error_message': error_message,
        })

        return {
            'is_success': is_success,
            'status_code': status_code,
            'data': res_json,
            'raw_text': resp_text,
            'error_code': error_code,
            'error_message': error_message,
        }
