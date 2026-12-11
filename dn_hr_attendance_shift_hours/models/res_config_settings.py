from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    shift_mode = fields.Selection(
        related='company_id.shift_mode',
        readonly=False,
    )
    override_native_overtime = fields.Boolean(
        related='company_id.override_native_overtime',
        readonly=False,
    )

