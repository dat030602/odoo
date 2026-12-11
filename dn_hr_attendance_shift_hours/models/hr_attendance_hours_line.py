from odoo import api, fields, models


class HrAttendanceHoursLine(models.Model):
    _name = 'hr.attendance.hours.line'
    _description = 'Attendance Shift Hours Line'
    _order = 'work_date, id'

    attendance_id = fields.Many2one(
        'hr.attendance',
        string='Attendance',
        required=True,
        ondelete='cascade',
        index=True,
    )
    employee_id = fields.Many2one(
        'hr.employee',
        string='Employee',
        related='attendance_id.employee_id',
        store=True,
        index=True,
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        related='attendance_id.employee_id.company_id',
        store=True,
        index=True,
    )
    work_date = fields.Date(string='Work Date', required=True, index=True)
    line_type = fields.Selection(
        [
            ('regular', 'Regular'),
            ('night', 'Night'),
            ('gap_paid', 'Paid Gap'),
            ('overtime', 'Overtime'),
            ('holiday', 'Holiday'),
        ],
        string='Type',
        required=True,
        default='regular',
    )
    hours = fields.Float(string='Hours', required=True, default=0.0)
    multiplier = fields.Float(string='Multiplier', required=True, default=1.0)
    weighted_hours = fields.Float(
        string='Weighted Hours',
        compute='_compute_weighted_hours',
        store=True,
    )
    is_holiday = fields.Boolean(string='Public Holiday', default=False)
    has_leave_overlap = fields.Boolean(string='Leave Overlap', default=False)

    _employee_work_date_idx = models.Index('(employee_id, work_date)')

    @api.depends('hours', 'multiplier')
    def _compute_weighted_hours(self):
        for line in self:
            line.weighted_hours = line.hours * line.multiplier
