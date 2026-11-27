# -*- coding: utf-8 -*-
import json
import logging
from datetime import datetime, timedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ResCompany(models.Model):
    _inherit = 'res.company'

    def _auto_init(self):
        # Ensure new columns exist before ORM queries during upgrade
        columns = [
            ('misa_meinvoice_tax_code', 'VARCHAR'),
            ('misa_meinvoice_username', 'VARCHAR'),
            ('misa_meinvoice_password', 'VARCHAR'),
            ('misa_meinvoice_client_id', 'VARCHAR'),
            ('misa_meinvoice_client_secret', 'VARCHAR'),
            ('misa_meinvoice_device_id', 'VARCHAR'),
            ('misa_meinvoice_otp_code', 'VARCHAR'),
            ('misa_meinvoice_base_url', 'VARCHAR'),
            ('misa_meinvoice_token', 'VARCHAR'),
            ('misa_meinvoice_token_draft', 'VARCHAR'),
            ('misa_meinvoice_token_expiry', 'TIMESTAMP'),
            ('misa_meinvoice_user_id', 'VARCHAR'),
        ]
        for col, col_type in columns:
            self.env.cr.execute(f'''
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name = 'res_company' AND column_name = '{col}'
                    ) THEN
                        ALTER TABLE res_company ADD COLUMN "{col}" {col_type};
                    END IF;
                END $$;
            ''')
        return super()._auto_init()

    # meInvoice Connection Credentials
    misa_meinvoice_tax_code = fields.Char(string='Tax Code', help='Company tax code registered with MISA meInvoice')
    misa_meinvoice_username = fields.Char(string='Username', help='MISA meInvoice login username or email')
    misa_meinvoice_password = fields.Char(string='Password', help='MISA meInvoice login password')
    misa_meinvoice_client_id = fields.Char(string='Client ID', help='Client ID provided by MISA for meInvoice')
    misa_meinvoice_client_secret = fields.Char(string='Client Secret', help='Client Secret provided by MISA for meInvoice')
    misa_meinvoice_device_id = fields.Char(string='Device ID', help='Device ID for meInvoice authentication')
    misa_meinvoice_otp_code = fields.Char(string='OTP Code', help='2FA OTP code for meInvoice login')

    # meInvoice URL & Token cache
    misa_meinvoice_base_url = fields.Char(
        string='meInvoice Base URL',
        help='MISA meInvoice API server URL',
        default='https://developer.misa.vn/apis/itg/meinvoice/',
    )
    misa_meinvoice_token = fields.Char(string='Publish Token', readonly=True)
    misa_meinvoice_token_draft = fields.Char(string='Draft Token', readonly=True)
    misa_meinvoice_token_expiry = fields.Datetime(string='Token Expiry', help='meInvoice token expiration time', readonly=True)
    misa_meinvoice_user_id = fields.Char(string='MISA User ID', readonly=True)

    def action_get_meinvoice_token(self, is_draft=False, force_refresh=False):
        """Fetch or refresh Bearer token for meInvoice."""
        self.ensure_one()
        now = fields.Datetime.now()
        cache_field = 'misa_meinvoice_token_draft' if is_draft else 'misa_meinvoice_token'
        cached_token = getattr(self, cache_field)

        if not force_refresh and cached_token and self.misa_meinvoice_token_expiry and self.misa_meinvoice_token_expiry > (now + timedelta(minutes=10)):
            return cached_token

        if not self.misa_meinvoice_client_id or not self.misa_meinvoice_tax_code or not self.misa_meinvoice_username or not self.misa_meinvoice_password:
            raise UserError(_("Please configure ClientID, Tax Code, Username, and Password for meInvoice on company %s.") % self.name)

        headers = {
            'TaxCode': self.misa_meinvoice_tax_code,
            'Username': self.misa_meinvoice_username,
            'Password': self.misa_meinvoice_password,
            'ClientID': self.misa_meinvoice_client_id,
            'ClientSecret': self.misa_meinvoice_client_secret or '',
            'DeviceId': self.misa_meinvoice_device_id or '',
            'Content-Type': 'application/json',
        }

        res = self._misa_request(
            service_type='meinvoice',
            endpoint='auth/token',
            base_url=self.misa_meinvoice_base_url,
            method='POST',
            headers=headers
        )

        if not res['is_success']:
            err_code = str(res.get('error_code') or '')
            if err_code in ['Require2FA', '2FA', 'OTP_REQUIRED'] or '2fa' in (res.get('error_message') or '').lower():
                res_data = res.get('data') or {}
                if isinstance(res_data, dict):
                    user_id = res_data.get('Data', {}).get('UserId') or res_data.get('UserId')
                    if user_id:
                        self.misa_meinvoice_user_id = user_id
                raise UserError(_("MISA requires 2FA verification. Please enter the OTP code and click Verify 2FA."))
            raise UserError(_("Failed to obtain meInvoice token: %s (%s)") % (res['error_message'], res['error_code']))

        res_data = res['data']
        token_data = res_data.get('Data') if isinstance(res_data, dict) else res_data
        if not isinstance(token_data, dict):
            token_data = res_data

        token = token_data.get('Token') or token_data.get('token')
        token_draft = token_data.get('TokenDraft') or token_data.get('tokenDraft') or token
        expires_in = token_data.get('ExpiresIn', 3600)
        user_id = token_data.get('UserId') or token_data.get('userId')

        self.write({
            'misa_meinvoice_token': token,
            'misa_meinvoice_token_draft': token_draft,
            'misa_meinvoice_token_expiry': now + timedelta(seconds=int(expires_in)),
            'misa_meinvoice_user_id': user_id or self.misa_meinvoice_user_id,
        })

        return token_draft if is_draft else token

    def action_verify_meinvoice_2fa(self):
        """Verify 2FA with OTP code for meInvoice."""
        self.ensure_one()
        if not self.misa_meinvoice_otp_code:
            raise UserError(_("Please enter the OTP code before clicking Verify 2FA."))

        headers = {
            'TaxCode': self.misa_meinvoice_tax_code,
            'Username': self.misa_meinvoice_username,
            'Password': self.misa_meinvoice_password,
            'ClientID': self.misa_meinvoice_client_id or '',
            'ClientSecret': self.misa_meinvoice_client_secret or '',
            'DeviceId': self.misa_meinvoice_device_id or '',
            'OTP': self.misa_meinvoice_otp_code,
            'UserId': self.misa_meinvoice_user_id or '',
            'Content-Type': 'application/json',
        }

        res = self._misa_request(
            service_type='meinvoice',
            endpoint='auth/verify-2fa',
            base_url=self.misa_meinvoice_base_url,
            method='POST',
            headers=headers
        )

        if not res['is_success']:
            raise UserError(_("meInvoice 2FA verification failed: %s (%s)") % (res['error_message'], res['error_code']))

        self.misa_meinvoice_otp_code = False
        self.action_get_meinvoice_token(force_refresh=True)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Verification Successful'),
                'message': _('Successfully verified meInvoice 2FA and saved publish token.'),
                'type': 'success',
                'sticky': False,
            }
        }

    def action_test_meinvoice_connection(self):
        """Test connection to MISA meInvoice."""
        self.ensure_one()
        token = self.action_get_meinvoice_token(force_refresh=True)
        if token:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Connection Successful'),
                    'message': _('Successfully connected to MISA meInvoice and obtained token.'),
                    'type': 'success',
                    'sticky': False,
                }
            }
