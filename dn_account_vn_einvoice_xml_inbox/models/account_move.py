from odoo import fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    vn_einvoice_xml_id = fields.Many2one(
        'vn.einvoice.xml',
        string='VN E-Invoice XML',
        copy=False,
        readonly=True,
    )
