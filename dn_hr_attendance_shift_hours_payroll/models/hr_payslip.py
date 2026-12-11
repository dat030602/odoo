from collections import defaultdict

from odoo import models


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    def _use_shift_payroll_worked_days(self):
        """Return True when the payslip should compute worked days from shift hour lines."""
        self.ensure_one()
        shift_type = self.employee_id.shift_type_id
        return bool(shift_type and shift_type.shift_mode != 'off' and shift_type.use_shift_payroll)

    def _get_shift_worked_day_lines_values(self):
        """Aggregate hr.attendance.hours.line within [date_from, date_to] into worked day dicts."""
        self.ensure_one()
        shift_type = self.employee_id.shift_type_id
        type_mapping = shift_type._get_work_entry_type_mapping()

        grouped_hours = self.env['hr.attendance.hours.line']._read_group(
            domain=[
                ('employee_id', '=', self.employee_id.id),
                ('work_date', '>=', self.date_from),
                ('work_date', '<=', self.date_to),
            ],
            groupby=['line_type'],
            aggregates=['hours:sum'],
        )

        hours_by_work_entry_type = defaultdict(float)
        for line_type, total_hours in grouped_hours:
            if not total_hours or total_hours <= 0:
                continue
            work_entry_type = type_mapping.get(line_type)
            if work_entry_type:
                hours_by_work_entry_type[work_entry_type] += total_hours

        hours_per_day = self._get_worked_day_lines_hours_per_day()
        res = []
        for work_entry_type, hours in hours_by_work_entry_type.items():
            days = round(hours / hours_per_day, 5) if hours_per_day else 0.0
            day_rounded = self._round_days(work_entry_type, days)
            res.append({
                'sequence': work_entry_type.sequence,
                'work_entry_type_id': work_entry_type.id,
                'number_of_days': day_rounded,
                'number_of_hours': hours,
            })

        return sorted(res, key=lambda d: d['sequence'])

    def _get_worked_day_lines_values(self, domain=None):
        self.ensure_one()
        if self._use_shift_payroll_worked_days():
            # Replace standard work-entry-based lines to avoid double-counting attendance hours.
            return self._get_shift_worked_day_lines_values()
        return super()._get_worked_day_lines_values(domain=domain)
