from datetime import date, datetime
import pytz

from odoo.tests import Form, TransactionCase, tagged


@tagged('post_install', '-at_install', 'dn_hr_attendance_shift_hours_payroll')
class TestShiftHoursPayroll(TransactionCase):
    """Unit tests for dn_hr_attendance_shift_hours_payroll."""

    TZ_NAME = 'Asia/Ho_Chi_Minh'

    @classmethod
    def _local_dt(cls, year, month, day, hour, minute=0, second=0):
        tz = pytz.timezone(cls.TZ_NAME)
        local_dt = tz.localize(datetime(year, month, day, hour, minute, second))
        return local_dt.astimezone(pytz.UTC).replace(tzinfo=None)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids |= cls.env.ref('hr_payroll.group_hr_payroll_manager')

        cls.company = cls.env['res.company'].create({
            'name': 'DN Shift Payroll Test Company',
        })
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=cls.company.ids))

        # 8h/day Mon-Fri calendar so hours_per_day == 8.0 and standard work entries are generated
        cls.calendar = cls.env['resource.calendar'].create({
            'name': 'Standard 8h Mon-Fri',
            'company_id': cls.company.id,
            'tz': cls.TZ_NAME,
            'hours_per_day': 8.0,
            'flexible_hours': False,
            'attendance_ids': [
                (0, 0, {
                    'name': f'Day {dow} Morning',
                    'dayofweek': str(dow),
                    'hour_from': 8.0,
                    'hour_to': 12.0,
                    'day_period': 'morning',
                })
                for dow in range(5)
            ] + [
                (0, 0, {
                    'name': f'Day {dow} Afternoon',
                    'dayofweek': str(dow),
                    'hour_from': 13.0,
                    'hour_to': 17.0,
                    'day_period': 'afternoon',
                })
                for dow in range(5)
            ],
        })
        cls.company.resource_calendar_id = cls.calendar

        cls.structure_type = cls.env['hr.payroll.structure.type'].create({
            'name': 'Shift Test Structure Type',
            'default_resource_calendar_id': cls.calendar.id,
        })
        cls.structure = cls.env['hr.payroll.structure'].create({
            'name': 'Shift Test Structure',
            'type_id': cls.structure_type.id,
            'use_worked_day_lines': True,
        })

        cls.shift_type = cls.env['hr.shift.type'].create({
            'name': 'Night Shift Payroll',
            'company_id': cls.company.id,
            'shift_mode': 'night_only',
            'use_shift_payroll': True,
            'night_start_hour': 22.0,
            'night_end_hour': 6.0,
            'break_hours': 0.0,
        })

        cls.employee = cls.env['hr.employee'].create({
            'name': 'Shift Payroll Employee',
            'company_id': cls.company.id,
            'resource_calendar_id': cls.calendar.id,
            'shift_type_id': cls.shift_type.id,
            'date_version': date(2026, 1, 1),
            'contract_date_start': date(2026, 1, 1),
            'contract_date_end': date(2026, 12, 31),
            'wage': 10000000.0,
            'structure_type_id': cls.structure_type.id,
        })

        cls.wet_regular = cls.env.ref('dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_regular')
        cls.wet_night = cls.env.ref('dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_night')
        cls.wet_gap_paid = cls.env.ref('dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_gap_paid')
        cls.wet_overtime = cls.env.ref('dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_overtime')
        cls.wet_holiday = cls.env.ref('dn_hr_attendance_shift_hours_payroll.work_entry_type_shift_holiday')

    def _create_payslip(self, date_from=date(2026, 3, 1), date_to=date(2026, 3, 31)):
        return self.env['hr.payslip'].create({
            'name': f'Payslip {date_from} - {date_to}',
            'employee_id': self.employee.id,
            'version_id': self.employee.version_id.id,
            'struct_id': self.structure.id,
            'date_from': date_from,
            'date_to': date_to,
        })

    def test_01_payslip_aggregates_shift_hour_lines_within_period(self):
        """Payslip aggregates all 5 shift hour line types within [date_from, date_to]."""
        attendance = self.env['hr.attendance'].create({
            'employee_id': self.employee.id,
            'shift_type_id': False,
            'check_in': self._local_dt(2026, 3, 2, 8, 0),
            'check_out': self._local_dt(2026, 3, 2, 17, 0),
        })
        self.env.flush_all()

        HoursLine = self.env['hr.attendance.hours.line']
        # Inside [2026-03-01, 2026-03-31]
        HoursLine.create([
            {'attendance_id': attendance.id, 'work_date': date(2026, 3, 1), 'line_type': 'regular', 'hours': 8.0},
            {'attendance_id': attendance.id, 'work_date': date(2026, 3, 2), 'line_type': 'regular', 'hours': 8.0},
            {'attendance_id': attendance.id, 'work_date': date(2026, 3, 3), 'line_type': 'night', 'hours': 8.0},
            {'attendance_id': attendance.id, 'work_date': date(2026, 3, 4), 'line_type': 'gap_paid', 'hours': 2.0},
            {'attendance_id': attendance.id, 'work_date': date(2026, 3, 5), 'line_type': 'overtime', 'hours': 4.0},
            {'attendance_id': attendance.id, 'work_date': date(2026, 3, 31), 'line_type': 'holiday', 'hours': 8.0},
            # Outside period: must be ignored
            {'attendance_id': attendance.id, 'work_date': date(2026, 2, 28), 'line_type': 'regular', 'hours': 8.0},
            {'attendance_id': attendance.id, 'work_date': date(2026, 4, 1), 'line_type': 'overtime', 'hours': 5.0},
        ])

        payslip = self._create_payslip(date(2026, 3, 1), date(2026, 3, 31))
        self.assertTrue(payslip._use_shift_payroll_worked_days())

        lines_by_wet = {line.work_entry_type_id: line for line in payslip.worked_days_line_ids}
        self.assertEqual(
            set(lines_by_wet.keys()),
            {self.wet_regular, self.wet_night, self.wet_gap_paid, self.wet_overtime, self.wet_holiday},
        )

        self.assertAlmostEqual(lines_by_wet[self.wet_regular].number_of_hours, 16.0)
        self.assertAlmostEqual(lines_by_wet[self.wet_regular].number_of_days, 2.0)

        self.assertAlmostEqual(lines_by_wet[self.wet_night].number_of_hours, 8.0)
        self.assertAlmostEqual(lines_by_wet[self.wet_night].number_of_days, 1.0)

        self.assertAlmostEqual(lines_by_wet[self.wet_gap_paid].number_of_hours, 2.0)
        self.assertAlmostEqual(lines_by_wet[self.wet_gap_paid].number_of_days, 0.25)

        self.assertAlmostEqual(lines_by_wet[self.wet_overtime].number_of_hours, 4.0)
        self.assertAlmostEqual(lines_by_wet[self.wet_overtime].number_of_days, 0.5)

        self.assertAlmostEqual(lines_by_wet[self.wet_holiday].number_of_hours, 8.0)
        self.assertAlmostEqual(lines_by_wet[self.wet_holiday].number_of_days, 1.0)

    def test_02_payslip_end_to_end_from_real_attendance(self):
        """Payslip picks up hr.attendance.hours.line auto-generated by night attendance."""
        self.env['hr.attendance'].create({
            'employee_id': self.employee.id,
            'shift_type_id': self.shift_type.id,
            'check_in': self._local_dt(2026, 3, 10, 22, 0),
            'check_out': self._local_dt(2026, 3, 11, 6, 0),
        })
        self.env.flush_all()

        payslip = self._create_payslip(date(2026, 3, 1), date(2026, 3, 31))
        night_lines = payslip.worked_days_line_ids.filtered(
            lambda l: l.work_entry_type_id == self.wet_night
        )
        self.assertEqual(len(night_lines), 1)
        self.assertAlmostEqual(night_lines.number_of_hours, 8.0)
        self.assertAlmostEqual(night_lines.number_of_days, 1.0)

    def test_03_fallback_when_shift_mode_off(self):
        """When shift_mode == 'off', payslip falls back to standard Odoo worked days."""
        off_shift = self.env['hr.shift.type'].create({
            'name': 'Off Shift',
            'company_id': self.company.id,
            'shift_mode': 'off',
            'use_shift_payroll': True,
        })
        self.employee.shift_type_id = off_shift

        attendance = self.env['hr.attendance'].create({
            'employee_id': self.employee.id,
            'shift_type_id': False,
            'check_in': self._local_dt(2026, 3, 2, 8, 0),
            'check_out': self._local_dt(2026, 3, 2, 17, 0),
        })
        self.env.flush_all()
        self.env['hr.attendance.hours.line'].create({
            'attendance_id': attendance.id,
            'work_date': date(2026, 3, 2),
            'line_type': 'night',
            'hours': 8.0,
        })

        payslip = self._create_payslip(date(2026, 3, 1), date(2026, 3, 31))
        self.assertFalse(payslip._use_shift_payroll_worked_days())
        self.assertNotIn(self.wet_night, payslip.worked_days_line_ids.work_entry_type_id)
        self.assertTrue(payslip.worked_days_line_ids)

    def test_04_fallback_when_use_shift_payroll_false(self):
        """When use_shift_payroll is False, payslip falls back to standard Odoo worked days."""
        self.shift_type.use_shift_payroll = False

        attendance = self.env['hr.attendance'].create({
            'employee_id': self.employee.id,
            'shift_type_id': False,
            'check_in': self._local_dt(2026, 3, 2, 8, 0),
            'check_out': self._local_dt(2026, 3, 2, 17, 0),
        })
        self.env.flush_all()
        self.env['hr.attendance.hours.line'].create({
            'attendance_id': attendance.id,
            'work_date': date(2026, 3, 2),
            'line_type': 'night',
            'hours': 8.0,
        })

        payslip = self._create_payslip(date(2026, 3, 1), date(2026, 3, 31))
        self.assertFalse(payslip._use_shift_payroll_worked_days())
        self.assertNotIn(self.wet_night, payslip.worked_days_line_ids.work_entry_type_id)
        self.assertTrue(payslip.worked_days_line_ids)

    def test_05_shift_type_form_view_has_payroll_page(self):
        """Form view of hr.shift.type loads cleanly and includes the Payroll page."""
        view_info = self.env['hr.shift.type'].get_view(view_type='form')
        self.assertIn('name="payroll"', view_info['arch'])
        self.assertIn('string="Payroll"', view_info['arch'])
        self.assertIn('use_shift_payroll', view_info['arch'])

        with Form(self.env['hr.shift.type']) as form:
            form.name = 'Form Test Shift'
            self.assertTrue(form.use_shift_payroll)
            form.use_shift_payroll = False
            self.assertFalse(form.use_shift_payroll)
