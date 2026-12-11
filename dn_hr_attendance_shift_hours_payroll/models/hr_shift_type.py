from odoo import fields, models


class HrShiftType(models.Model):
    _inherit = 'hr.shift.type'

    use_shift_payroll = fields.Boolean(
        string='Use Shift Hours in Payroll',
        default=True,
        help='When enabled, payslip worked days are computed from attendance shift hour lines instead of standard work entries.',
    )
    regular_work_entry_type_id = fields.Many2one(
        'hr.work.entry.type',
        string='Regular Work Entry Type',
        default=lambda self: self.env.ref(
            'dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_regular',
            raise_if_not_found=False,
        ),
    )
    night_work_entry_type_id = fields.Many2one(
        'hr.work.entry.type',
        string='Night Work Entry Type',
        default=lambda self: self.env.ref(
            'dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_night',
            raise_if_not_found=False,
        ),
    )
    gap_paid_work_entry_type_id = fields.Many2one(
        'hr.work.entry.type',
        string='Paid Gap Work Entry Type',
        default=lambda self: self.env.ref(
            'dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_gap_paid',
            raise_if_not_found=False,
        ),
    )
    overtime_work_entry_type_id = fields.Many2one(
        'hr.work.entry.type',
        string='Overtime Work Entry Type',
        default=lambda self: self.env.ref(
            'dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_overtime',
            raise_if_not_found=False,
        ),
    )
    holiday_work_entry_type_id = fields.Many2one(
        'hr.work.entry.type',
        string='Holiday Work Entry Type',
        default=lambda self: self.env.ref(
            'dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_holiday',
            raise_if_not_found=False,
        ),
    )

    def _get_work_entry_type_mapping(self):
        """Return a mapping of attendance hour line_type to hr.work.entry.type."""
        self.ensure_one()
        return {
            'regular': self.regular_work_entry_type_id or self.env.ref(
                'dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_regular',
                raise_if_not_found=False,
            ),
            'night': self.night_work_entry_type_id or self.env.ref(
                'dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_night',
                raise_if_not_found=False,
            ),
            'gap_paid': self.gap_paid_work_entry_type_id or self.env.ref(
                'dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_gap_paid',
                raise_if_not_found=False,
            ),
            'overtime': self.overtime_work_entry_type_id or self.env.ref(
                'dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_overtime',
                raise_if_not_found=False,
            ),
            'holiday': self.holiday_work_entry_type_id or self.env.ref(
                'dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_holiday',
                raise_if_not_found=False,
            ),
        }
