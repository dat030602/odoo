# -*- coding: utf-8 -*-
import json
import logging
import time
from datetime import datetime, timedelta
import requests

from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class MisaOrganization(models.Model):
    _name = 'misa.organization'
    _description = 'MISA INBOT Organization'
    _order = 'org_name, id'

    name = fields.Char(string='Organization Name', help='MISA organization or branch name', compute='_compute_name', store=True)
    org_id = fields.Char(string='Organization ID', help='Organization ID from MISA', required=True, index=True, readonly=True)
    org_code = fields.Char(string='Organization Code', help='Organization code', readonly=True)
    org_name = fields.Char(string='Name', required=True, readonly=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    parent_org_id = fields.Char(string='Parent Org ID', help='Parent organization ID', readonly=True)
    parent_id = fields.Many2one('misa.organization', string='Parent Organization', help='Direct parent organization', compute='_compute_parent_id', store=True)

    # Subscription / Pack Quotas
    product_pack_code = fields.Char(string='Product Pack', help='MISA service package code', readonly=True)
    start_date = fields.Date(string='Start Date', help='Package start date', readonly=True)
    expired_date = fields.Date(string='Expired Date', help='Package expiration date', readonly=True)
    number_of_invoice = fields.Integer(string='Total Invoices', help='Total allocated invoices', readonly=True)
    number_inv_used = fields.Integer(string='Used Invoices', help='Number of used invoices', readonly=True)
    number_inv_still = fields.Integer(string='Remaining Invoices', help='Remaining invoices in package', readonly=True)
    status = fields.Selection([
        ('0', 'Official (Standard)'),
        ('1', 'Official (Active)'),
        ('2', 'Trial'),
    ], string='Package Status', help='MISA package status', readonly=True)

    active = fields.Boolean(default=True)

    # INBOT Connection Credentials
    misa_inbot_tax_code = fields.Char(string='Tax Code', help='Tax code for MISA INBOT login')
    misa_inbot_username = fields.Char(string='Username', help='MISA INBOT login username')
    misa_inbot_password = fields.Char(string='Password', help='MISA INBOT login password')
    misa_inbot_client_id = fields.Char(string='Client ID', help='MISA INBOT Client ID')
    misa_inbot_base_url = fields.Char(
        string='INBOT Base URL',
        help='MISA INBOT API server URL',
        default='https://developer.misa.vn/apis',
    )
    misa_inbot_subscribers_id = fields.Char(string='Subscriber ID', readonly=True)
    misa_inbot_secure_token = fields.Char(string='Secure Token', readonly=True)
    misa_inbot_jwt_token = fields.Char(string='JWT Token', readonly=True)
    misa_inbot_token_expiry = fields.Datetime(string='Token Expiry', readonly=True)

    _org_company_uniq = models.Constraint(
        'UNIQUE(org_id, company_id)',
        'Organization ID must be unique per Company!',
    )

    @api.depends('org_name', 'org_code')
    def _compute_name(self):
        for rec in self:
            if rec.org_code:
                rec.name = f"[{rec.org_code}] {rec.org_name}"
            else:
                rec.name = rec.org_name or rec.org_id

    @api.depends('parent_org_id', 'company_id')
    def _compute_parent_id(self):
        for rec in self:
            if rec.parent_org_id:
                parent = self.search([
                    ('org_id', '=', rec.parent_org_id),
                    ('company_id', '=', rec.company_id.id)
                ], limit=1)
                rec.parent_id = parent.id
            else:
                rec.parent_id = False

    def action_get_inbot_jwt_token(self, force_refresh=False):
        """2-step authentication flow to retrieve INBOT JWT token."""
        self.ensure_one()
        now = fields.Datetime.now()
        if not force_refresh and self.misa_inbot_jwt_token and self.misa_inbot_token_expiry and self.misa_inbot_token_expiry > (now + timedelta(minutes=10)):
            return self.misa_inbot_jwt_token

        if not self.misa_inbot_tax_code or not self.misa_inbot_username or not self.misa_inbot_password:
            raise UserError(_("Please configure Tax Code, Username, and Password for MISA INBOT on organization %s.") % self.name)

        headers_step1 = {
            'username': self.misa_inbot_username,
            'password': self.misa_inbot_password,
            'taxcode': self.misa_inbot_tax_code,
            'Content-Type': 'application/json',
        }

        res1 = self.company_id._misa_request(
            service_type='inbot',
            endpoint='meinvoicebot/v1/auth/token',
            base_url=self.misa_inbot_base_url,
            method='POST',
            headers=headers_step1
        )

        if not res1['is_success']:
            raise UserError(_("Failed to get INBOT Secure Token: %s (%s)") % (res1['error_message'], res1['error_code']))

        res1_data = res1['data']
        secure_token = None
        company_id = None
        if isinstance(res1_data, dict):
            data_dict = res1_data.get('Data') or res1_data
            if isinstance(data_dict, dict):
                secure_token = data_dict.get('SecureToken') or data_dict.get('securetoken')
                company_id = str(data_dict.get('CompanyID') or data_dict.get('companyid') or '')

        if not secure_token:
            raise UserError(_("SecureToken not found in INBOT response: %s") % res1_data)

        headers_step2 = {
            'taxcode': self.misa_inbot_tax_code,
            'username': self.misa_inbot_username,
            'securetoken': secure_token,
            'Content-Type': 'application/json',
        }

        res2 = self.company_id._misa_request(
            service_type='inbot',
            endpoint='meinvoicebot/v1/auth/jwttoken',
            base_url=self.misa_inbot_base_url,
            method='POST',
            headers=headers_step2
        )

        if not res2['is_success']:
            raise UserError(_("Failed to get INBOT JWT Token: %s (%s)") % (res2['error_message'], res2['error_code']))

        res2_data = res2['data']
        jwt_token = None
        if isinstance(res2_data, dict):
            jwt_token = res2_data.get('Data') or res2_data.get('AccessToken') or res2_data.get('token')
        if not jwt_token:
            raise UserError(_("AccessToken not found in INBOT JWT response: %s") % res2_data)

        self.write({
            'misa_inbot_subscribers_id': company_id or self.misa_inbot_subscribers_id,
            'misa_inbot_secure_token': secure_token,
            'misa_inbot_jwt_token': jwt_token,
            'misa_inbot_token_expiry': now + timedelta(hours=23),
        })

        return jwt_token

    def _execute_inbot_api(self, endpoint, method='GET', headers=None, json_data=None, data=None, params=None):
        """Execute an INBOT request using this organization's token."""
        self.ensure_one()
        jwt_token = self.action_get_inbot_jwt_token()
        headers = headers or {}
        headers['Authorization'] = f"Bearer {jwt_token}"
        headers['ClientID'] = self.misa_inbot_client_id or ''

        res = self.company_id._misa_request(
            'inbot', endpoint,
            base_url=self.misa_inbot_base_url,
            method=method, headers=headers, json_data=json_data, data=data, params=params
        )

        err_code = str(res.get('error_code') or '')
        err_msg = str(res.get('error_message') or '')
        expired_patterns = ['TokenExpiredCode', 'InvalidTokenCode', 'INVALIDTOKEN', 'TOKENEXPIRED', '401']

        if any(p in err_code for p in expired_patterns) or any(p in err_msg for p in expired_patterns):
            _logger.info("INBOT Token expired (%s), re-authenticating...", err_code)
            new_token = self.action_get_inbot_jwt_token(force_refresh=True)
            headers['Authorization'] = f"Bearer {new_token}"
            res = self.company_id._misa_request(
                'inbot', endpoint,
                base_url=self.misa_inbot_base_url,
                method=method, headers=headers, json_data=json_data, data=data, params=params
            )

        return res

    def action_test_inbot_connection(self):
        """Test connection to MISA INBOT."""
        self.ensure_one()
        jwt_token = self.action_get_inbot_jwt_token(force_refresh=True)
        if jwt_token:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Connection Successful'),
                    'message': _('Successfully connected to INBOT and obtained JWT Token. Subscriber ID: %s') % (self.misa_inbot_subscribers_id or 'N/A'),
                    'type': 'success',
                    'sticky': False,
                }
            }

    @api.model
    def sync_organizations(self, company):
        """Synchronize organizations from MISA INBOT."""
        # Find organization with credentials
        org = self.search([('company_id', '=', company.id), ('misa_inbot_tax_code', '!=', False)], limit=1)
        if not org:
            raise UserError(_("Please configure connection credentials on at least one MISA Organization for this company."))

        if not org.misa_inbot_subscribers_id and org.misa_inbot_tax_code:
            endpoint_sub = f"meinvoicebot/v1/subscribers/code/{org.misa_inbot_tax_code}"
            res_sub = org._execute_inbot_api(endpoint_sub, method='GET')
            if res_sub['is_success'] and isinstance(res_sub['data'], dict):
                data_obj = res_sub['data'].get('Data') or res_sub['data']
                sub_id = data_obj.get('Id') if isinstance(data_obj, dict) else False
                if sub_id:
                    org.misa_inbot_subscribers_id = str(sub_id)

        if not org.misa_inbot_subscribers_id:
            raise UserError(_("Could not resolve Subscriber ID. Please check the Tax Code."))

        endpoint = f"meinvoicebot/v1/{org.misa_inbot_subscribers_id}/organizations"
        res = org._execute_inbot_api(endpoint, method='GET')

        if not res['is_success']:
            raise UserError(_("Failed to fetch organizations: %s (%s)") % (res['error_message'], res['error_code']))

        data = res['data']
        org_list = []
        if isinstance(data, dict):
            org_list = data.get('Data') or []
            if not isinstance(org_list, list):
                org_list = [org_list]
        elif isinstance(data, list):
            org_list = data

        synced_count = 0
        for item in org_list:
            if not isinstance(item, dict):
                continue
            item_org_id = str(item.get('Id') or item.get('OrganizationID') or item.get('OrgId') or '')
            if not item_org_id:
                continue

            vals = {
                'org_id': item_org_id,
                'org_code': item.get('OrganizationCode') or item.get('OrgCode') or '',
                'org_name': item.get('OrganizationName') or item.get('OrgName') or item.get('Name') or item_org_id,
                'parent_org_id': str(item.get('ParentID') or item.get('ParentOrgId') or '') or False,
                'company_id': company.id,
            }

            if 'ProductPackCode' in item:
                vals['product_pack_code'] = item.get('ProductPackCode')
            if 'NumberOfInvoice' in item:
                vals['number_of_invoice'] = item.get('NumberOfInvoice') or 0
            if 'NumberInvUsed' in item:
                vals['number_inv_used'] = item.get('NumberInvUsed') or 0
            if 'NumberInvStill' in item:
                vals['number_inv_still'] = item.get('NumberInvStill') or 0

            existing = self.search([
                ('org_id', '=', item_org_id),
                ('company_id', '=', company.id)
            ], limit=1)

            if existing:
                existing.write(vals)
            else:
                self.create(vals)
            synced_count += 1

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Sync Successful'),
                'message': _('Synchronized %s organization(s) for company %s.') % (synced_count, company.name),
                'type': 'success',
                'sticky': False,
            }
        }
