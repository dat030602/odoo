from datetime import date, datetime, timedelta
import pytz

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install', 'dn_hr_attendance_shift_hours')
class TestShiftHoursCore(TransactionCase):
    """Milestone 1 TDD Red tests for dn_hr_attendance_shift_hours."""

    TZ_NAME = 'Asia/Ho_Chi_Minh'

    @classmethod
    def _local_dt(cls, year, month, day, hour, minute=0, second=0):
        """Convert local Asia/Ho_Chi_Minh datetime to naive UTC datetime for ORM."""
        tz = pytz.timezone(cls.TZ_NAME)
        local_dt = tz.localize(datetime(year, month, day, hour, minute, second))
        return local_dt.astimezone(pytz.UTC).replace(tzinfo=None)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env['res.company'].create({
            'name': 'DN Shift Hours Test Company',
        })
        # Standard 08:00-12:00 / 13:00-17:00 calendar with 1h lunch break
        cls.calendar = cls.env['resource.calendar'].create({
            'name': 'Standard 8h VN',
            'company_id': cls.company.id,
            'tz': cls.TZ_NAME,
            'flexible_hours': False,
            'attendance_ids': [
                (0, 0, {
                    'name': f'Day {dow} Morning',
                    'dayofweek': str(dow),
                    'hour_from': 8.0,
                    'hour_to': 12.0,
                    'day_period': 'morning',
                })
                for dow in range(7)
            ] + [
                (0, 0, {
                    'name': f'Day {dow} Lunch',
                    'dayofweek': str(dow),
                    'hour_from': 12.0,
                    'hour_to': 13.0,
                    'day_period': 'lunch',
                })
                for dow in range(7)
            ] + [
                (0, 0, {
                    'name': f'Day {dow} Afternoon',
                    'dayofweek': str(dow),
                    'hour_from': 13.0,
                    'hour_to': 17.0,
                    'day_period': 'afternoon',
                })
                for dow in range(7)
            ],
        })

        # Shift types
        cls.shift_off = cls.env['hr.shift.type'].create({
            'name': 'Shift Off (Odoo Default)',
            'company_id': cls.company.id,
            'shift_mode': 'off',
        })

        cls.shift_night_start = cls.env['hr.shift.type'].create({
            'name': 'Night Shift (Shift Start Basis)',
            'company_id': cls.company.id,
            'shift_mode': 'night_only',
            'night_workdate_basis': 'shift_start',
            'night_start_hour': 22.0,
            'night_end_hour': 6.0,
            'mult_night': 1.3,
            'break_hours': 1.0,
        })

        cls.shift_night_cal = cls.env['hr.shift.type'].create({
            'name': 'Night Shift (Calendar Day Basis)',
            'company_id': cls.company.id,
            'shift_mode': 'night_only',
            'night_workdate_basis': 'calendar_day',
            'night_start_hour': 22.0,
            'night_end_hour': 6.0,
            'mult_night': 1.3,
            'break_hours': 0.0,
        })

        cls.shift_split_unpaid = cls.env['hr.shift.type'].create({
            'name': 'Split Shift (Unpaid Gap)',
            'company_id': cls.company.id,
            'shift_mode': 'split_only',
            'split_max_gap_hours': 4.0,
            'split_gap_paid': False,
        })
        cls.env['hr.shift.segment'].create([
            {
                'shift_type_id': cls.shift_split_unpaid.id,
                'name': 'Morning Segment',
                'sequence': 10,
                'hour_from': 7.0,
                'hour_to': 11.0,
            },
            {
                'shift_type_id': cls.shift_split_unpaid.id,
                'name': 'Afternoon Segment',
                'sequence': 20,
                'hour_from': 15.0,
                'hour_to': 19.0,
            },
        ])

        cls.shift_split_paid = cls.env['hr.shift.type'].create({
            'name': 'Split Shift (Paid Gap)',
            'company_id': cls.company.id,
            'shift_mode': 'split_only',
            'split_max_gap_hours': 4.0,
            'split_gap_paid': True,
        })
        cls.env['hr.shift.segment'].create([
            {
                'shift_type_id': cls.shift_split_paid.id,
                'name': 'Morning Segment',
                'sequence': 10,
                'hour_from': 7.0,
                'hour_to': 11.0,
            },
            {
                'shift_type_id': cls.shift_split_paid.id,
                'name': 'Afternoon Segment',
                'sequence': 20,
                'hour_from': 15.0,
                'hour_to': 19.0,
            },
        ])

        cls.shift_grace_round = cls.env['hr.shift.type'].create({
            'name': 'Grace & Rounding Shift',
            'company_id': cls.company.id,
            'shift_mode': 'night_only',
            'night_workdate_basis': 'shift_start',
            'night_start_hour': 22.0,
            'night_end_hour': 6.0,
            'mult_night': 1.3,
            'break_hours': 0.0,
            'grace_in_minutes': 10,
            'grace_out_minutes': 10,
            'rounding_minutes': 15,
            'rounding_mode': 'nearest',
        })
        cls.env['hr.shift.segment'].create({
            'shift_type_id': cls.shift_grace_round.id,
            'name': 'Day Segment',
            'sequence': 10,
            'hour_from': 8.0,
            'hour_to': 17.0,
        })

        cls.shift_multi = cls.env['hr.shift.type'].create({
            'name': 'Multi Shift (Day + Night + Split)',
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

        # Employees (no demo data reliance)
        cls.emp_off = cls.env['hr.employee'].create({
            'name': 'Employee Off',
            'company_id': cls.company.id,
            'resource_calendar_id': cls.calendar.id,
            'tz': cls.TZ_NAME,
            'shift_type_id': cls.shift_off.id,
        })
        cls.emp_night = cls.env['hr.employee'].create({
            'name': 'Employee Night',
            'company_id': cls.company.id,
            'resource_calendar_id': cls.calendar.id,
            'tz': cls.TZ_NAME,
            'shift_type_id': cls.shift_night_start.id,
        })
        cls.emp_split = cls.env['hr.employee'].create({
            'name': 'Employee Split',
            'company_id': cls.company.id,
            'resource_calendar_id': cls.calendar.id,
            'tz': cls.TZ_NAME,
            'shift_type_id': cls.shift_split_unpaid.id,
        })
        cls.emp_grace = cls.env['hr.employee'].create({
            'name': 'Employee Grace',
            'company_id': cls.company.id,
            'resource_calendar_id': cls.calendar.id,
            'tz': cls.TZ_NAME,
            'shift_type_id': cls.shift_grace_round.id,
        })
        cls.emp_multi = cls.env['hr.employee'].create({
            'name': 'Employee Multi',
            'company_id': cls.company.id,
            'resource_calendar_id': cls.calendar.id,
            'tz': cls.TZ_NAME,
            'shift_type_id': cls.shift_multi.id,
        })

    # ------------------------------------------------------------------
    # 1. shift_mode = 'off'
    # ------------------------------------------------------------------
    def test_01_shift_mode_off_preserves_odoo_worked_hours(self):
        """When shift_mode is 'off', keep standard Odoo worked_hours and create no hours_line_ids."""
        att = self.env['hr.attendance'].create({
            'employee_id': self.emp_off.id,
            'check_in': self._local_dt(2026, 11, 2, 8, 0),
            'check_out': self._local_dt(2026, 11, 2, 17, 0),
        })
        self.assertAlmostEqual(att.worked_hours, 8.0, places=2)
        self.assertFalse(att.hours_line_ids)

    # ------------------------------------------------------------------
    # 2. shift_mode = 'night_only'
    # ------------------------------------------------------------------
    def test_02_night_only_cross_midnight_shift_start_basis(self):
        """20:00 -> 05:00 next day with 1h break, shift_start basis: split regular/night & weighted."""
        att = self.env['hr.attendance'].create({
            'employee_id': self.emp_night.id,
            'check_in': self._local_dt(2026, 11, 2, 20, 0),
            'check_out': self._local_dt(2026, 11, 3, 5, 0),
        })
        self.assertEqual(att.work_date, datetime(2026, 11, 2).date())
        self.assertAlmostEqual(att.regular_hours, 2.0, places=2)
        self.assertAlmostEqual(att.night_hours, 6.0, places=2)
        self.assertAlmostEqual(att.break_hours, 1.0, places=2)
        self.assertAlmostEqual(att.paid_hours, 8.0, places=2)
        # 2.0 * 1.0 + 6.0 * 1.3 = 9.8
        self.assertAlmostEqual(att.weighted_hours, 9.8, places=2)
        self.assertTrue(att.hours_line_ids)
        self.assertAlmostEqual(sum(att.hours_line_ids.mapped('hours')), 8.0, places=2)

    def test_03_night_only_calendar_day_basis_and_odd_minutes(self):
        """20:02 -> 01:09 with calendar_day basis splits lines across midnight work_dates."""
        self.emp_night.shift_type_id = self.shift_night_cal
        att = self.env['hr.attendance'].create({
            'employee_id': self.emp_night.id,
            'check_in': self._local_dt(2026, 11, 2, 20, 2),
            'check_out': self._local_dt(2026, 11, 3, 1, 9),
        })
        lines = att.hours_line_ids
        self.assertTrue(lines)
        dates = set(lines.mapped('work_date'))
        self.assertEqual(dates, {datetime(2026, 11, 2).date(), datetime(2026, 11, 3).date()})
        # 20:02->22:00 = 1h58m = 118/60 h; 22:00->01:09 = 3h09m = 189/60 h
        self.assertAlmostEqual(att.regular_hours, 118.0 / 60.0, places=2)
        self.assertAlmostEqual(att.night_hours, 189.0 / 60.0, places=2)
        self.assertAlmostEqual(att.paid_hours, (118.0 + 189.0) / 60.0, places=2)

    def test_04_night_only_daytime_and_overlap_late_early(self):
        """Parallel daytime 08:00-17:00 and overlapping 15:00-00:00 (with late/early) work accurately."""
        self.emp_night.shift_type_id = self.shift_night_start
        # Daytime 08:00-17:00 (1h break -> 8h regular, 0h night)
        att_day = self.env['hr.attendance'].create({
            'employee_id': self.emp_night.id,
            'check_in': self._local_dt(2026, 11, 4, 8, 0),
            'check_out': self._local_dt(2026, 11, 4, 17, 0),
        })
        self.assertAlmostEqual(att_day.regular_hours, 8.0, places=2)
        self.assertAlmostEqual(att_day.night_hours, 0.0, places=2)
        self.assertAlmostEqual(att_day.paid_hours, 8.0, places=2)

        # Overlapping 15:15 -> 23:45 (late 15m, early 15m around 15:00-00:00)
        att_overlap = self.env['hr.attendance'].create({
            'employee_id': self.emp_night.id,
            'check_in': self._local_dt(2026, 11, 5, 15, 15),
            'check_out': self._local_dt(2026, 11, 5, 23, 45),
        })
        # Total span 8.5h, break 1.0h -> paid 7.5h; night window 22:00-23:45 = 1.75h
        self.assertAlmostEqual(att_overlap.paid_hours, 7.5, places=2)
        self.assertAlmostEqual(att_overlap.night_hours, 1.75, places=2)
        self.assertAlmostEqual(att_overlap.regular_hours, 5.75, places=2)

    # ------------------------------------------------------------------
    # 3. shift_mode = 'split_only'
    # ------------------------------------------------------------------
    def test_05_split_only_two_segments_gap_unpaid(self):
        """Two segments 07:00-11:00 and 15:00-19:00 with split_gap_paid=False -> 8.0 paid hours."""
        att1 = self.env['hr.attendance'].create({
            'employee_id': self.emp_split.id,
            'check_in': self._local_dt(2026, 11, 6, 7, 0),
            'check_out': self._local_dt(2026, 11, 6, 11, 0),
        })
        att2 = self.env['hr.attendance'].create({
            'employee_id': self.emp_split.id,
            'check_in': self._local_dt(2026, 11, 6, 15, 0),
            'check_out': self._local_dt(2026, 11, 6, 19, 0),
        })
        self.assertEqual(att1.work_date, datetime(2026, 11, 6).date())
        self.assertEqual(att2.work_date, datetime(2026, 11, 6).date())
        self.assertAlmostEqual(att1.paid_hours + att2.paid_hours, 8.0, places=2)

    def test_06_split_only_gap_paid_and_multiple_pairs_3_4_5(self):
        """split_gap_paid=True pays the gap; 3, 4, and 5 check-in/out pairs on same day group cleanly."""
        self.emp_split.shift_type_id = self.shift_split_paid
        # 2 pairs with 4h gap (07:00-11:00, 15:00-19:00) -> 8h worked + 4h paid gap = 12h
        p1 = self.env['hr.attendance'].create({
            'employee_id': self.emp_split.id,
            'check_in': self._local_dt(2026, 11, 7, 7, 0),
            'check_out': self._local_dt(2026, 11, 7, 11, 0),
        })
        p2 = self.env['hr.attendance'].create({
            'employee_id': self.emp_split.id,
            'check_in': self._local_dt(2026, 11, 7, 15, 0),
            'check_out': self._local_dt(2026, 11, 7, 19, 0),
        })
        self.assertAlmostEqual(p1.paid_hours + p2.paid_hours, 12.0, places=2)

        # Unpaid gap for 3, 4, 5 pairs test
        self.emp_split.shift_type_id = self.shift_split_unpaid
        for day_offset, pair_count in [(8, 3), (9, 4), (10, 5)]:
            atts = self.env['hr.attendance']
            start_hour = 7
            for idx in range(pair_count):
                ci_h = start_hour + idx * 2
                co_h = ci_h + 1
                atts |= self.env['hr.attendance'].create({
                    'employee_id': self.emp_split.id,
                    'check_in': self._local_dt(2026, 11, day_offset, ci_h, 0),
                    'check_out': self._local_dt(2026, 11, day_offset, co_h, 0),
                })
            self.assertAlmostEqual(sum(atts.mapped('paid_hours')), float(pair_count), places=2)

    def test_07_split_only_overtime_early_in_late_out(self):
        """Early check-in (06:30) and late check-out (19:30) on 07:00-11:00 / 15:00-19:00 detects 1.0h OT."""
        self.emp_split.shift_type_id = self.shift_split_unpaid
        att1 = self.env['hr.attendance'].create({
            'employee_id': self.emp_split.id,
            'check_in': self._local_dt(2026, 11, 11, 6, 30),
            'check_out': self._local_dt(2026, 11, 11, 11, 0),
        })
        att2 = self.env['hr.attendance'].create({
            'employee_id': self.emp_split.id,
            'check_in': self._local_dt(2026, 11, 11, 15, 0),
            'check_out': self._local_dt(2026, 11, 11, 19, 30),
        })
        total_ot = att1.overtime_hours + att2.overtime_hours
        self.assertAlmostEqual(total_ot, 1.0, places=2)

    # ------------------------------------------------------------------
    # 4. Grace & Rounding
    # ------------------------------------------------------------------
    def test_08_grace_in_and_grace_out_minutes(self):
        """Check-in/out within 10m grace snaps to segment bounds; outside grace does not."""
        # Within grace: 08:08 -> 16:52 => snapped to 08:00 -> 17:00 (9.0h)
        att_grace = self.env['hr.attendance'].create({
            'employee_id': self.emp_grace.id,
            'check_in': self._local_dt(2026, 11, 12, 8, 8),
            'check_out': self._local_dt(2026, 11, 12, 16, 52),
        })
        self.assertAlmostEqual(att_grace.paid_hours, 9.0, places=2)

        # Outside grace: 08:15 -> 16:45 => 8.5h (not snapped to 08:00-17:00)
        att_late = self.env['hr.attendance'].create({
            'employee_id': self.emp_grace.id,
            'check_in': self._local_dt(2026, 11, 13, 8, 15),
            'check_out': self._local_dt(2026, 11, 13, 16, 45),
        })
        self.assertAlmostEqual(att_late.paid_hours, 8.5, places=2)

    def test_09_rounding_minutes_and_modes(self):
        """Test rounding_minutes (5, 10, 15) with rounding_mode ('up', 'down', 'nearest')."""
        cases = [
            # (rounding_minutes, rounding_mode, duration_minutes, expected_hours)
            (15, 'down', 8 * 60 + 7, 8.0),
            (15, 'up', 8 * 60 + 7, 8.25),
            (15, 'nearest', 8 * 60 + 7, 8.0),
            (15, 'nearest', 8 * 60 + 8, 8.25),
            (10, 'down', 8 * 60 + 17, 8.0 + 10.0 / 60.0),
            (10, 'up', 8 * 60 + 11, 8.0 + 20.0 / 60.0),
            (5, 'nearest', 8 * 60 + 8, 8.0 + 10.0 / 60.0),
        ]
        for idx, (r_min, r_mode, dur_min, expected_h) in enumerate(cases):
            self.shift_grace_round.write({
                'grace_in_minutes': 0,
                'grace_out_minutes': 0,
                'rounding_minutes': r_min,
                'rounding_mode': r_mode,
            })
            ci = self._local_dt(2026, 11, 14 + idx, 8, 0)
            co = ci + timedelta(minutes=dur_min)
            att = self.env['hr.attendance'].create({
                'employee_id': self.emp_grace.id,
                'check_in': ci,
                'check_out': co,
            })
            self.assertAlmostEqual(
                att.paid_hours,
                expected_h,
                places=2,
                msg=f'Failed rounding case ({r_min}m, {r_mode}, {dur_min}m)',
            )

    # ------------------------------------------------------------------
    # 5. Multi-shift: Night parallel with Office hours
    # ------------------------------------------------------------------
    def test_10_multi_night_parallel_with_office_hours(self):
        """Same company has office employee (08:00-17:00) and multi-shift night employee (22:00-06:00)."""
        # Office employee works standard 08:00-17:00
        att_office = self.env['hr.attendance'].create({
            'employee_id': self.emp_off.id,
            'check_in': self._local_dt(2026, 11, 21, 8, 0),
            'check_out': self._local_dt(2026, 11, 21, 17, 0),
        })
        # Multi employee works night shift 22:00-06:00 next day
        att_night = self.env['hr.attendance'].create({
            'employee_id': self.emp_multi.id,
            'check_in': self._local_dt(2026, 11, 21, 22, 0),
            'check_out': self._local_dt(2026, 11, 22, 6, 0),
        })
        self.assertAlmostEqual(att_office.worked_hours, 8.0, places=2)
        self.assertFalse(att_office.hours_line_ids)

        self.assertEqual(att_night.work_date, date(2026, 11, 21))
        self.assertAlmostEqual(att_night.regular_hours, 0.0, places=2)
        self.assertAlmostEqual(att_night.night_hours, 8.0, places=2)
        self.assertAlmostEqual(att_night.paid_hours, 8.0, places=2)
        self.assertAlmostEqual(att_night.weighted_hours, 10.4, places=2)

    # ------------------------------------------------------------------
    # 6. Split & Multi: 3, 4, 5 shifts in 1 day with office parallel, gaps, OT & anomalies
    # ------------------------------------------------------------------
    def test_11_split_and_multi_3_4_5_shifts_with_office_parallel(self):
        """3, 4, 5 segments/day in split_only and multi alongside office employee; verify hours, paid gaps, OT & anomalies."""
        # Configure 3-segment split_only shift with paid gap up to 2h
        split_3 = self.env['hr.shift.type'].create({
            'name': 'Split 3 Segs',
            'company_id': self.company.id,
            'shift_mode': 'split_only',
            'split_max_gap_hours': 2.0,
            'split_gap_paid': True,
            'grace_in_minutes': 5,
            'grace_out_minutes': 5,
            'segment_ids': [
                (0, 0, {'name': 'S1', 'sequence': 10, 'hour_from': 6.0, 'hour_to': 8.0}),
                (0, 0, {'name': 'S2', 'sequence': 20, 'hour_from': 9.5, 'hour_to': 11.5}),   # 1.5h gap (<=2h -> paid)
                (0, 0, {'name': 'S3', 'sequence': 30, 'hour_from': 15.0, 'hour_to': 17.0}),  # 3.5h gap (>2h -> unpaid)
            ],
        })
        self.emp_split.shift_type_id = split_3

        # Office employee works parallel 08:00-17:00
        att_off_1 = self.env['hr.attendance'].create({
            'employee_id': self.emp_off.id,
            'check_in': self._local_dt(2026, 11, 23, 8, 0),
            'check_out': self._local_dt(2026, 11, 23, 17, 0),
        })
        self.assertAlmostEqual(att_off_1.worked_hours, 8.0, places=2)

        # Split 3 pairs: S1 early in 05:30 (-0.5h OT), S2 normal, S3 late in 15:20 (anomaly=late_in) + late out 17:30 (+0.5h OT)
        s1 = self.env['hr.attendance'].create({
            'employee_id': self.emp_split.id,
            'check_in': self._local_dt(2026, 11, 23, 5, 30),
            'check_out': self._local_dt(2026, 11, 23, 8, 0),
        })
        s2 = self.env['hr.attendance'].create({
            'employee_id': self.emp_split.id,
            'check_in': self._local_dt(2026, 11, 23, 9, 30),
            'check_out': self._local_dt(2026, 11, 23, 11, 30),
        })
        s3 = self.env['hr.attendance'].create({
            'employee_id': self.emp_split.id,
            'check_in': self._local_dt(2026, 11, 23, 15, 20),
            'check_out': self._local_dt(2026, 11, 23, 17, 30),
        })
        self.assertEqual(s1.shift_anomaly, 'none')
        self.assertEqual(s3.shift_anomaly, 'late_in')
        self.assertAlmostEqual(s1.shift_overtime_hours + s3.shift_overtime_hours, 1.0, places=2)
        # Worked: 2.5 + 2.0 + 2.1667 = 6.6667h; Paid gap on s2: 1.5h; Total paid = 8.1667h
        self.assertAlmostEqual(sum((s1 | s2 | s3).mapped('paid_hours')), 2.5 + 2.0 + (2.0 + 10.0 / 60.0) + 1.5, places=2)
        self.assertTrue(any(l.line_type == 'gap_paid' for l in s2.hours_line_ids))
        self.assertFalse(any(l.line_type == 'gap_paid' for l in s3.hours_line_ids))

        # 4 & 5 segments/day in 'multi' mode (5-shift day includes night segment 22:00-23:00)
        multi_5 = self.env['hr.shift.type'].create({
            'name': 'Multi 5 Segs',
            'company_id': self.company.id,
            'shift_mode': 'multi',
            'night_workdate_basis': 'shift_start',
            'night_start_hour': 22.0,
            'night_end_hour': 6.0,
            'mult_night': 1.3,
            'split_max_gap_hours': 1.0,
            'split_gap_paid': True,
            'grace_in_minutes': 5,
            'grace_out_minutes': 5,
            'segment_ids': [
                (0, 0, {'name': 'M1', 'sequence': 10, 'hour_from': 6.0, 'hour_to': 7.0}),
                (0, 0, {'name': 'M2', 'sequence': 20, 'hour_from': 8.0, 'hour_to': 9.0}),     # 1h gap (paid)
                (0, 0, {'name': 'M3', 'sequence': 30, 'hour_from': 11.5, 'hour_to': 12.5}),   # 2.5h gap (unpaid)
                (0, 0, {'name': 'M4', 'sequence': 40, 'hour_from': 14.0, 'hour_to': 15.0}),   # 1.5h gap (unpaid)
                (0, 0, {'name': 'M5', 'sequence': 50, 'hour_from': 22.0, 'hour_to': 23.0}),   # night segment
            ],
        })
        self.emp_multi.shift_type_id = multi_5

        # 4 pairs on day 24
        atts_4 = self.env['hr.attendance']
        for ci_h, co_h in [(6, 7), (8, 9), (11, 12), (14, 15)]:
            atts_4 |= self.env['hr.attendance'].create({
                'employee_id': self.emp_multi.id,
                'check_in': self._local_dt(2026, 11, 24, ci_h, 0),
                'check_out': self._local_dt(2026, 11, 24, co_h, 0),
            })
        # 4h worked + 1h paid gap between M1 and M2 = 5.0h
        self.assertAlmostEqual(sum(atts_4.mapped('paid_hours')), 5.0, places=2)

        # 5 pairs on day 25 (with early_out anomaly on M4: 14:00-14:40) + office parallel
        self.env['hr.attendance'].create({
            'employee_id': self.emp_off.id,
            'check_in': self._local_dt(2026, 11, 25, 8, 0),
            'check_out': self._local_dt(2026, 11, 25, 17, 0),
        })
        m1 = self.env['hr.attendance'].create({
            'employee_id': self.emp_multi.id,
            'check_in': self._local_dt(2026, 11, 25, 6, 0),
            'check_out': self._local_dt(2026, 11, 25, 7, 0),
        })
        m2 = self.env['hr.attendance'].create({
            'employee_id': self.emp_multi.id,
            'check_in': self._local_dt(2026, 11, 25, 8, 0),
            'check_out': self._local_dt(2026, 11, 25, 9, 0),
        })
        m3 = self.env['hr.attendance'].create({
            'employee_id': self.emp_multi.id,
            'check_in': self._local_dt(2026, 11, 25, 11, 30),
            'check_out': self._local_dt(2026, 11, 25, 12, 30),
        })
        m4 = self.env['hr.attendance'].create({
            'employee_id': self.emp_multi.id,
            'check_in': self._local_dt(2026, 11, 25, 14, 0),
            'check_out': self._local_dt(2026, 11, 25, 14, 40),
        })
        m5 = self.env['hr.attendance'].create({
            'employee_id': self.emp_multi.id,
            'check_in': self._local_dt(2026, 11, 25, 22, 0),
            'check_out': self._local_dt(2026, 11, 25, 23, 0),
        })
        self.assertEqual(m4.shift_anomaly, 'early_out')
        self.assertAlmostEqual(m5.night_hours, 1.0, places=2)
        self.assertAlmostEqual(m5.weighted_hours, 1.3, places=2)
        self.assertAlmostEqual(sum((m1 | m2 | m3 | m4 | m5).mapped('paid_hours')), 4.0 + (40.0 / 60.0) + 1.0, places=2)

    # ------------------------------------------------------------------
    # 7. Public Holidays, HR Leave Overlap, Missing Checkout, Calendar Gen, Batch, Security
    # ------------------------------------------------------------------
    def test_12_public_holiday_system_wide(self):
        """Public holiday resource.calendar.leaves (resource_id=False) marks lines as holiday with mult_holiday."""
        self.env['resource.calendar.leaves'].create({
            'name': 'System Public Holiday',
            'resource_id': False,
            'calendar_id': self.calendar.id,
            'date_from': self._local_dt(2026, 11, 26, 0, 0),
            'date_to': self._local_dt(2026, 11, 26, 23, 59),
        })
        self.emp_night.shift_type_id = self.shift_night_cal
        att = self.env['hr.attendance'].create({
            'employee_id': self.emp_night.id,
            'check_in': self._local_dt(2026, 11, 26, 8, 0),
            'check_out': self._local_dt(2026, 11, 26, 12, 0),
        })
        self.assertTrue(att.hours_line_ids)
        self.assertTrue(all(l.is_holiday for l in att.hours_line_ids))
        self.assertTrue(all(l.line_type == 'holiday' for l in att.hours_line_ids))
        self.assertAlmostEqual(att.weighted_hours, 4.0 * self.shift_night_cal.mult_holiday, places=2)

    def test_13_hr_leave_overlap(self):
        """Validated hr.leave overlapping attendance sets has_leave_overlap=True on hours lines."""
        leave_type = self.env['hr.leave.type'].create({
            'name': 'Test Unpaid Leave',
            'requires_allocation': False,
            'leave_validation_type': 'no_validation',
            'company_id': self.company.id,
        })
        leave = self.env['hr.leave'].create({
            'name': 'Overlap Leave',
            'holiday_status_id': leave_type.id,
            'employee_id': self.emp_night.id,
            'request_date_from': date(2026, 11, 27),
            'request_date_to': date(2026, 11, 27),
        })
        if leave.state != 'validate':
            leave.action_approve()
        self.assertEqual(leave.state, 'validate')

        self.emp_night.shift_type_id = self.shift_night_cal
        att = self.env['hr.attendance'].create({
            'employee_id': self.emp_night.id,
            'check_in': self._local_dt(2026, 11, 27, 9, 0),
            'check_out': self._local_dt(2026, 11, 27, 11, 0),
        })
        self.assertTrue(att.hours_line_ids)
        self.assertTrue(any(l.has_leave_overlap for l in att.hours_line_ids))

    def test_14_missing_checkout_and_recompute_on_checkout(self):
        """Open attendance (check_out=False) sets missing_checkout and 0 hours; closing it recomputes."""
        self.emp_night.shift_type_id = self.shift_night_cal
        att = self.env['hr.attendance'].create({
            'employee_id': self.emp_night.id,
            'check_in': self._local_dt(2026, 11, 28, 8, 0),
            'check_out': False,
        })
        self.assertEqual(att.shift_anomaly, 'missing_checkout')
        self.assertEqual(att.work_date, date(2026, 11, 28))
        self.assertAlmostEqual(att.paid_hours, 0.0, places=2)
        self.assertFalse(att.hours_line_ids)

        att.write({'check_out': self._local_dt(2026, 11, 28, 16, 0)})
        self.assertEqual(att.shift_anomaly, 'none')
        self.assertAlmostEqual(att.paid_hours, 8.0, places=2)
        self.assertTrue(att.hours_line_ids)

    def test_15_action_generate_calendar(self):
        """action_generate_calendar splits overnight segments at midnight and reuses calendar on re-run."""
        shift = self.env['hr.shift.type'].create({
            'name': 'Calendar Gen Shift',
            'company_id': self.company.id,
            'shift_mode': 'multi',
            'segment_ids': [
                (0, 0, {'name': 'Day', 'sequence': 10, 'hour_from': 8.0, 'hour_to': 12.0}),
                (0, 0, {'name': 'Night', 'sequence': 20, 'hour_from': 22.0, 'hour_to': 6.0}),
            ],
        })
        shift.action_generate_calendar()
        cal = shift.resource_calendar_id
        self.assertTrue(cal)
        self.assertEqual(len(cal.attendance_ids), 21)
        part1 = cal.attendance_ids.filtered(lambda a: a.name == 'Night (Part 1)' and a.dayofweek == '0')
        part2 = cal.attendance_ids.filtered(lambda a: a.name == 'Night (Part 2)' and a.dayofweek == '1')
        self.assertEqual(len(part1), 1)
        self.assertEqual(len(part2), 1)
        self.assertAlmostEqual(part1.hour_from, 22.0, places=2)
        self.assertAlmostEqual(part1.hour_to, 24.0, places=2)
        self.assertAlmostEqual(part2.hour_from, 0.0, places=2)
        self.assertAlmostEqual(part2.hour_to, 6.0, places=2)

        # Re-run updates existing calendar without duplicating
        shift.action_generate_calendar()
        self.assertEqual(shift.resource_calendar_id, cal)
        self.assertEqual(len(cal.attendance_ids), 21)

    def test_16_batch_compute_multiple_employees(self):
        """Batch creating attendances across off, night, split, and multi employees computes all accurately."""
        self.emp_night.shift_type_id = self.shift_night_start
        self.emp_split.shift_type_id = self.shift_split_unpaid
        self.emp_multi.shift_type_id = self.shift_multi

        atts = self.env['hr.attendance'].create([
            {
                'employee_id': self.emp_off.id,
                'check_in': self._local_dt(2026, 11, 29, 8, 0),
                'check_out': self._local_dt(2026, 11, 29, 17, 0),
            },
            {
                'employee_id': self.emp_night.id,
                'check_in': self._local_dt(2026, 11, 29, 20, 0),
                'check_out': self._local_dt(2026, 11, 30, 5, 0),
            },
            {
                'employee_id': self.emp_split.id,
                'check_in': self._local_dt(2026, 11, 29, 7, 0),
                'check_out': self._local_dt(2026, 11, 29, 11, 0),
            },
            {
                'employee_id': self.emp_multi.id,
                'check_in': self._local_dt(2026, 11, 29, 22, 0),
                'check_out': self._local_dt(2026, 11, 30, 6, 0),
            },
        ])
        self.assertAlmostEqual(atts[0].worked_hours, 8.0, places=2)
        self.assertAlmostEqual(atts[1].weighted_hours, 9.8, places=2)
        self.assertAlmostEqual(atts[2].paid_hours, 4.0, places=2)
        self.assertAlmostEqual(atts[3].night_hours, 8.0, places=2)
        self.assertAlmostEqual(atts[3].weighted_hours, 10.4, places=2)

    def test_17_access_rights_shift_models(self):
        """Own reader can read shift types but cannot create/write/unlink; attendance manager has full access."""
        reader = new_test_user(
            self.env,
            login='shift_reader_test',
            groups='hr_attendance.group_hr_attendance_own_reader',
            company_id=self.company.id,
        )
        manager = new_test_user(
            self.env,
            login='shift_manager_test',
            groups='hr_attendance.group_hr_attendance_manager',
            company_id=self.company.id,
        )
        # Reader can read
        self.assertEqual(self.shift_multi.with_user(reader).name, self.shift_multi.name)
        # Reader cannot create or write
        with self.assertRaises(AccessError):
            self.env['hr.shift.type'].with_user(reader).create({
                'name': 'Unauthorized Shift',
                'company_id': self.company.id,
            })
        with self.assertRaises(AccessError):
            self.shift_multi.with_user(reader).write({'name': 'Hacked'})

        # Manager can create, write, unlink
        created = self.env['hr.shift.type'].with_user(manager).create({
            'name': 'Manager Shift',
            'company_id': self.company.id,
        })
        created.with_user(manager).write({'name': 'Manager Shift Updated'})
        created.with_user(manager).unlink()
