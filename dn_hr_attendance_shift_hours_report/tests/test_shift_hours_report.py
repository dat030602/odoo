from datetime import datetime
import pytz

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install', 'dn_hr_attendance_shift_hours_report')
class TestShiftHoursReport(TransactionCase):
    """Unit tests for hr.attendance.shift.report SQL view, security, and views."""

    TZ_NAME = 'Asia/Ho_Chi_Minh'

    @classmethod
    def _local_dt(cls, year, month, day, hour, minute=0, second=0):
        tz = pytz.timezone(cls.TZ_NAME)
        local_dt = tz.localize(datetime(year, month, day, hour, minute, second))
        return local_dt.astimezone(pytz.UTC).replace(tzinfo=None)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env['res.company'].create({
            'name': 'DN Shift Report Test Company',
        })
        cls.department = cls.env['hr.department'].create({
            'name': 'Operations',
            'company_id': cls.company.id,
        })
        cls.calendar = cls.env['resource.calendar'].create({
            'name': 'Standard 8h VN',
            'company_id': cls.company.id,
            'tz': cls.TZ_NAME,
            'flexible_hours': False,
        })
        cls.shift_multi = cls.env['hr.shift.type'].create({
            'name': 'Report Multi Shift',
            'company_id': cls.company.id,
            'shift_mode': 'multi',
            'night_workdate_basis': 'shift_start',
            'night_start_hour': 22.0,
            'night_end_hour': 6.0,
            'mult_night': 1.3,
            'break_hours': 0.0,
            'split_max_gap_hours': 2.0,
            'split_gap_paid': True,
            'grace_in_minutes': 5,
            'grace_out_minutes': 5,
        })
        cls.env['hr.shift.segment'].create({
            'shift_type_id': cls.shift_multi.id,
            'name': 'Evening Segment',
            'sequence': 10,
            'hour_from': 18.0,
            'hour_to': 23.0,
        })

        cls.user_own = new_test_user(
            cls.env,
            login='shift_report_own_reader',
            groups='base.group_user,hr_attendance.group_hr_attendance_own_reader',
            company_id=cls.company.id,
            company_ids=[(6, 0, [cls.company.id])],
        )
        cls.user_manager = new_test_user(
            cls.env,
            login='shift_report_manager',
            groups='base.group_user,hr_attendance.group_hr_attendance_manager',
            company_id=cls.company.id,
            company_ids=[(6, 0, [cls.company.id])],
        )

        cls.emp_a = cls.env['hr.employee'].create({
            'name': 'Report Employee A',
            'user_id': cls.user_own.id,
            'department_id': cls.department.id,
            'company_id': cls.company.id,
            'resource_calendar_id': cls.calendar.id,
            'tz': cls.TZ_NAME,
            'shift_type_id': cls.shift_multi.id,
        })
        cls.emp_b = cls.env['hr.employee'].create({
            'name': 'Report Employee B',
            'department_id': cls.department.id,
            'company_id': cls.company.id,
            'resource_calendar_id': cls.calendar.id,
            'tz': cls.TZ_NAME,
            'shift_type_id': cls.shift_multi.id,
        })

    def test_01_sql_view_aggregation_and_fields(self):
        """Verify SQL view aggregates hours, weighted_hours, line_type, anomaly, holiday, leave overlap."""
        # Late check-in at 18:30 -> 23:00 (3.5h regular + 1.0h night * 1.3 = 4.8h weighted)
        att_a = self.env['hr.attendance'].create({
            'employee_id': self.emp_a.id,
            'check_in': self._local_dt(2026, 6, 1, 18, 30),
            'check_out': self._local_dt(2026, 6, 1, 23, 0),
        })
        # Create explicit holiday + leave overlap line on att_b for complete coverage
        att_b = self.env['hr.attendance'].create({
            'employee_id': self.emp_b.id,
            'check_in': self._local_dt(2026, 6, 2, 18, 0),
            'check_out': self._local_dt(2026, 6, 2, 22, 0),
        })
        self.env.flush_all()
        self.env['hr.attendance.hours.line'].create({
            'attendance_id': att_b.id,
            'work_date': '2026-06-02',
            'line_type': 'holiday',
            'hours': 2.0,
            'multiplier': 3.0,
            'is_holiday': True,
            'has_leave_overlap': True,
        })
        self.env.flush_all()

        Report = self.env['hr.attendance.shift.report']
        domain = [('attendance_id', 'in', [att_a.id, att_b.id])]

        grouped = Report._read_group(
            domain,
            groupby=['line_type'],
            aggregates=['hours:sum', 'weighted_hours:sum'],
        )
        by_type = {
            line_type: (hours_sum, weighted_sum)
            for line_type, hours_sum, weighted_sum in grouped
        }

        self.assertIn('regular', by_type)
        self.assertIn('night', by_type)
        self.assertIn('holiday', by_type)
        # att_a: 3.5h regular (18:30-22:00) + att_b: 4.0h regular (18:00-22:00) = 7.5h
        self.assertAlmostEqual(by_type['regular'][0], 7.5, places=2)
        self.assertAlmostEqual(by_type['regular'][1], 7.5, places=2)
        # att_a: 1.0h night (22:00-23:00) * 1.3
        self.assertAlmostEqual(by_type['night'][0], 1.0, places=2)
        self.assertAlmostEqual(by_type['night'][1], 1.3, places=2)
        # att_b explicit holiday line: 2.0h * 3.0 = 6.0h
        self.assertAlmostEqual(by_type['holiday'][0], 2.0, places=2)
        self.assertAlmostEqual(by_type['holiday'][1], 6.0, places=2)

        # Verify anomaly, holiday, leave_overlap, and employee/shift metadata in SQL view
        rows_a = Report.search([('attendance_id', '=', att_a.id)])
        self.assertTrue(rows_a)
        self.assertEqual(rows_a[0].department_id, self.department)
        self.assertEqual(rows_a[0].shift_type_id, self.shift_multi)
        self.assertEqual(rows_a[0].shift_anomaly, 'late_in')

        holiday_rows = Report.search([
            ('attendance_id', '=', att_b.id),
            ('is_holiday', '=', True),
            ('has_leave_overlap', '=', True),
        ])
        self.assertEqual(len(holiday_rows), 1)
        self.assertEqual(holiday_rows.line_type, 'holiday')

    def test_02_security_own_reader_vs_manager(self):
        """Own reader sees only own records; manager sees all; report is read-only."""
        att_a = self.env['hr.attendance'].create({
            'employee_id': self.emp_a.id,
            'check_in': self._local_dt(2026, 6, 3, 18, 0),
            'check_out': self._local_dt(2026, 6, 3, 22, 0),
        })
        att_b = self.env['hr.attendance'].create({
            'employee_id': self.emp_b.id,
            'check_in': self._local_dt(2026, 6, 3, 18, 0),
            'check_out': self._local_dt(2026, 6, 3, 22, 0),
        })
        self.env.flush_all()

        Report = self.env['hr.attendance.shift.report']
        domain = [('attendance_id', 'in', [att_a.id, att_b.id])]

        own_records = Report.with_user(self.user_own).search(domain)
        self.assertTrue(own_records)
        self.assertEqual(own_records.mapped('employee_id'), self.emp_a)

        other_record = Report.search([('attendance_id', '=', att_b.id)], limit=1)
        with self.assertRaises(AccessError):
            other_record.with_user(self.user_own).read(['hours'])

        with self.assertRaises(AccessError):
            Report.with_user(self.user_own).create({'hours': 1.0})

        with self.assertRaises(AccessError):
            own_records[0].with_user(self.user_own).unlink()

        manager_records = Report.with_user(self.user_manager).search(domain)
        self.assertEqual(
            set(manager_records.mapped('employee_id').ids),
            {self.emp_a.id, self.emp_b.id},
        )

    def test_03_views_load(self):
        """Verify pivot, graph, list, and search views load cleanly."""
        Report = self.env['hr.attendance.shift.report']
        result = Report.get_views([
            (False, 'pivot'),
            (False, 'graph'),
            (False, 'list'),
            (False, 'search'),
        ])
        views = result.get('views', {})
        for view_type in ('pivot', 'graph', 'list', 'search'):
            self.assertIn(view_type, views)
            self.assertTrue(views[view_type].get('arch'))
            self.assertTrue(views[view_type].get('id'))

        action = self.env.ref('dn_hr_attendance_shift_hours_report.action_hr_attendance_shift_report')
        self.assertEqual(action.res_model, 'hr.attendance.shift.report')
