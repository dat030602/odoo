from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    shift_type_id = fields.Many2one(
        'hr.shift.type',
        string='Shift Type',
        help='Default shift configuration used for attendance hour calculations.',
    )

