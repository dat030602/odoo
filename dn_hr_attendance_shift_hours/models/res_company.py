from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    shift_mode = fields.Selection(
        [
            ('off', 'Off (Odoo Default)'),
            ('night_only', 'Night Shift'),
            ('split_only', 'Split Shift'),
            ('multi', 'Multi-Shift'),
        ],
        string='Default Shift Mode',
        default='off',
    )
    override_native_overtime = fields.Boolean(
        string='Override Native Overtime with Shift Calculation',
        default=True,
    )

