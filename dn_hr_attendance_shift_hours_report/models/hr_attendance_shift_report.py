from odoo import fields, models
from odoo.tools.sql import SQL, drop_view_if_exists


class HrAttendanceShiftReport(models.Model):
    _name = 'hr.attendance.shift.report'
    _description = 'Attendance Shift Hours Report'
    _auto = False
    _order = 'work_date desc, employee_id, id'

    attendance_id = fields.Many2one('hr.attendance', string='Attendance', readonly=True)
    employee_id = fields.Many2one('hr.employee', string='Employee', readonly=True)
    department_id = fields.Many2one('hr.department', string='Department', readonly=True)
    company_id = fields.Many2one('res.company', string='Company', readonly=True)
    shift_type_id = fields.Many2one('hr.shift.type', string='Shift Type', readonly=True)
    work_date = fields.Date(string='Work Date', readonly=True)
    line_type = fields.Selection(
        [
            ('regular', 'Regular'),
            ('night', 'Night'),
            ('gap_paid', 'Paid Gap'),
            ('overtime', 'Overtime'),
            ('holiday', 'Holiday'),
        ],
        string='Line Type',
        readonly=True,
    )
    hours = fields.Float(string='Hours', readonly=True)
    multiplier = fields.Float(string='Multiplier', readonly=True, aggregator='avg')
    weighted_hours = fields.Float(string='Weighted Hours', readonly=True)
    is_holiday = fields.Boolean(string='Public Holiday', readonly=True)
    has_leave_overlap = fields.Boolean(string='Leave Overlap', readonly=True)
    shift_anomaly = fields.Selection(
        [
            ('none', 'None'),
            ('missing_checkout', 'Missing Check-Out'),
            ('late_in', 'Late Check-In'),
            ('early_out', 'Early Check-Out'),
            ('overlap_office', 'Overlap Office'),
        ],
        string='Shift Anomaly',
        readonly=True,
    )
    worked_hours = fields.Float(string='Worked Hours', readonly=True)
    break_hours = fields.Float(string='Break Hours', readonly=True)
    paid_hours = fields.Float(string='Paid Hours', readonly=True)
    overtime_hours = fields.Float(string='Overtime Hours', readonly=True)

    def init(self):
        drop_view_if_exists(self.env.cr, self._table)
        query = """
            SELECT
                line.id AS id,
                line.attendance_id AS attendance_id,
                line.employee_id AS employee_id,
                ver.department_id AS department_id,
                line.company_id AS company_id,
                st.id AS shift_type_id,
                line.work_date AS work_date,
                line.line_type AS line_type,
                line.hours AS hours,
                line.multiplier AS multiplier,
                line.weighted_hours AS weighted_hours,
                line.is_holiday AS is_holiday,
                line.has_leave_overlap AS has_leave_overlap,
                att.shift_anomaly AS shift_anomaly,
                att.worked_hours AS worked_hours,
                att.break_hours AS break_hours,
                att.paid_hours AS paid_hours,
                att.overtime_hours AS overtime_hours
            FROM hr_attendance_hours_line line
            JOIN hr_attendance att ON att.id = line.attendance_id
            JOIN hr_employee emp ON emp.id = line.employee_id
            LEFT JOIN hr_version ver ON ver.id = emp.current_version_id
            LEFT JOIN hr_shift_type st ON st.id = att.shift_type_id
        """
        self.env.cr.execute(
            SQL("CREATE OR REPLACE VIEW %s AS (%s)", SQL.identifier(self._table), SQL(query))
        )
