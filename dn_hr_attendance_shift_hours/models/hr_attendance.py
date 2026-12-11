from collections import defaultdict
from datetime import datetime, time, timedelta
import math

import pytz

from odoo import api, fields, models


class HrAttendance(models.Model):
    _inherit = 'hr.attendance'

    shift_type_id = fields.Many2one(
        'hr.shift.type',
        string='Shift Type',
        compute='_compute_shift_type_id',
        store=True,
        readonly=False,
        index=True,
    )
    work_date = fields.Date(
        string='Work Date',
        compute='_compute_shift_hours',
        store=True,
        index=True,
    )
    regular_hours = fields.Float(
        string='Shift Regular Hours',
        compute='_compute_shift_hours',
        store=True,
    )
    night_hours = fields.Float(
        string='Night Hours',
        compute='_compute_shift_hours',
        store=True,
    )
    break_hours = fields.Float(
        string='Break Hours',
        compute='_compute_shift_hours',
        store=True,
    )
    paid_hours = fields.Float(
        string='Paid Hours',
        compute='_compute_shift_hours',
        store=True,
    )
    weighted_hours = fields.Float(
        string='Weighted Hours',
        compute='_compute_shift_hours',
        store=True,
    )
    hours_line_ids = fields.One2many(
        'hr.attendance.hours.line',
        'attendance_id',
        string='Hours Breakdown',
        compute='_compute_shift_hours',
        store=True,
    )
    shift_anomaly = fields.Selection(
        [
            ('none', 'None'),
            ('missing_checkout', 'Missing Check-Out'),
            ('late_in', 'Late Check-In'),
            ('early_out', 'Early Check-Out'),
            ('overlap_office', 'Overlap Office'),
        ],
        string='Shift Anomaly',
        compute='_compute_shift_hours',
        store=True,
        default='none',
    )
    shift_overtime_hours = fields.Float(
        string='Shift Overtime Hours',
        compute='_compute_shift_hours',
        store=True,
    )

    @api.depends('employee_id')
    def _compute_shift_type_id(self):
        for att in self:
            if not att.shift_type_id and att.employee_id:
                att.shift_type_id = att.employee_id.shift_type_id

    @api.depends('check_in', 'check_out', 'employee_id', 'shift_type_id', 'paid_hours')
    def _compute_worked_hours(self):
        off_atts = self.filtered(
            lambda a: not a.shift_type_id or a.shift_type_id.shift_mode == 'off'
        )
        if off_atts:
            super(HrAttendance, off_atts)._compute_worked_hours()
        for att in (self - off_atts):
            if att.check_in and att.check_out and att.employee_id:
                att.worked_hours = att.paid_hours
            else:
                att.worked_hours = 0.0

    @api.depends('check_in', 'check_out', 'employee_id', 'shift_type_id', 'shift_overtime_hours')
    def _compute_overtime_hours(self):
        native_atts = self.filtered(
            lambda a: (
                not a.shift_type_id
                or a.shift_type_id.shift_mode == 'off'
                or not (a.employee_id.company_id or self.env.company).override_native_overtime
            )
        )
        if native_atts:
            super(HrAttendance, native_atts)._compute_overtime_hours()
        for att in (self - native_atts):
            att.overtime_hours = att.shift_overtime_hours

    @api.depends('check_in', 'check_out', 'employee_id', 'shift_type_id')
    def _compute_shift_hours(self):
        closed_atts = self.filtered(lambda a: a.check_in and a.check_out and a.employee_id)
        open_atts = self - closed_atts
        for att in open_atts:
            att.work_date = att._get_local_dt(att.check_in).date() if (att.check_in and att.employee_id) else False
            att.regular_hours = 0.0
            att.night_hours = 0.0
            att.break_hours = 0.0
            att.paid_hours = 0.0
            att.weighted_hours = 0.0
            att.shift_overtime_hours = 0.0
            att.shift_anomaly = 'missing_checkout' if (att.check_in and not att.check_out) else 'none'
            att.hours_line_ids = [(5, 0, 0)]

        if not closed_atts:
            return

        # Batch prefetch holidays, leaves, segments, and sibling attendances
        min_dt = min(closed_atts.mapped('check_in')) - timedelta(days=1)
        max_dt = max(closed_atts.mapped('check_out')) + timedelta(days=1)
        emp_ids = closed_atts.mapped('employee_id').ids
        closed_atts.mapped('shift_type_id.segment_ids')

        holidays_by_company = self._prefetch_public_holidays(min_dt, max_dt)
        leaves_by_emp = self._prefetch_employee_leaves(emp_ids, min_dt, max_dt)
        siblings_by_emp = self._prefetch_sibling_attendances(emp_ids, min_dt, max_dt)

        for att in closed_atts:
            shift = att.shift_type_id
            tz = att._get_employee_tz()
            local_ci = att._to_local_naive(att.check_in, tz)
            local_co = att._to_local_naive(att.check_out, tz)

            if not shift or shift.shift_mode == 'off':
                att.work_date = local_ci.date()
                base_worked = att._get_worked_hours_in_range(att.check_in, att.check_out)
                att.regular_hours = base_worked
                att.night_hours = 0.0
                att.break_hours = 0.0
                att.paid_hours = base_worked
                att.weighted_hours = base_worked
                att.shift_overtime_hours = 0.0
                att.shift_anomaly = 'none'
                att.hours_line_ids = [(5, 0, 0)]
                continue

            # 1. Grace & segment matching
            eff_ci, eff_co, anomaly, seg_ot_hours = att._apply_segment_grace_and_ot(
                local_ci, local_co, shift
            )

            # 2. Rounding
            eff_co = att._apply_rounding(eff_ci, eff_co, shift)

            total_span = max(0.0, (eff_co - eff_ci).total_seconds() / 3600.0)
            actual_break = min(shift.break_hours or 0.0, total_span) if shift.break_hours > 0 else 0.0

            # 3. Deduct break from midpoint of interval
            worked_intervals = att._subtract_middle_break(eff_ci, eff_co, actual_break)

            # 4. Split intervals at midnight & night boundaries
            comp_holidays = holidays_by_company.get(att.employee_id.company_id.id, []) + holidays_by_company.get(False, [])
            emp_leaves = leaves_by_emp.get(att.employee_id.id, [])

            grouped_lines = defaultdict(float)
            reg_h = 0.0
            night_h = 0.0
            paid_h = 0.0
            weighted_h = 0.0

            for sub_start, sub_end in worked_intervals:
                for p_start, p_end in att._split_by_boundaries(sub_start, sub_end, shift):
                    p_hours = (p_end - p_start).total_seconds() / 3600.0
                    if p_hours <= 0.0:
                        continue
                    is_night = att._is_night_piece(p_start, p_end, shift)
                    p_work_date = (
                        p_start.date()
                        if shift.night_workdate_basis == 'calendar_day'
                        else eff_ci.date()
                    )
                    p_start_utc = att._to_utc_naive(p_start, tz)
                    p_end_utc = att._to_utc_naive(p_end, tz)
                    is_holiday = any(
                        h_start < p_end_utc and h_end > p_start_utc
                        for h_start, h_end in comp_holidays
                    )
                    has_leave = any(
                        l_start < p_end_utc and l_end > p_start_utc
                        for l_start, l_end in emp_leaves
                    )

                    if is_holiday:
                        line_type = 'holiday'
                        mult = shift.mult_holiday
                    elif is_night:
                        line_type = 'night'
                        mult = shift.mult_night
                    else:
                        line_type = 'regular'
                        mult = shift.mult_regular

                    key = (p_work_date, line_type, mult, is_holiday, has_leave)
                    grouped_lines[key] += p_hours

                    if is_night:
                        night_h += p_hours
                    else:
                        reg_h += p_hours
                    paid_h += p_hours
                    weighted_h += p_hours * mult

            # 5. Split / Multi gap_paid check against previous sibling attendance on same day
            if shift.shift_mode in ('split_only', 'multi') and shift.split_gap_paid and shift.split_max_gap_hours > 0:
                gap_h = att._compute_paid_gap_hours(
                    eff_ci, shift, siblings_by_emp.get(att.employee_id.id, []), tz
                )
                if gap_h > 0.0:
                    key = (eff_ci.date(), 'gap_paid', shift.mult_regular, False, False)
                    grouped_lines[key] += gap_h
                    paid_h += gap_h
                    weighted_h += gap_h * shift.mult_regular

            # 6. Overtime line when worked time extends outside scheduled segments
            if seg_ot_hours > 0.0:
                key = (eff_ci.date(), 'overtime', shift.mult_overtime, False, False)
                grouped_lines[key] += seg_ot_hours
                weighted_h += seg_ot_hours * shift.mult_overtime

            line_vals = [
                (0, 0, {
                    'work_date': w_date,
                    'line_type': l_type,
                    'hours': hrs,
                    'multiplier': mult,
                    'is_holiday': is_hol,
                    'has_leave_overlap': has_lv,
                })
                for (w_date, l_type, mult, is_hol, has_lv), hrs in grouped_lines.items()
                if hrs > 0.0
            ]

            att.work_date = eff_ci.date()
            att.regular_hours = reg_h
            att.night_hours = night_h
            att.break_hours = actual_break
            att.paid_hours = paid_h
            att.weighted_hours = weighted_h
            att.shift_overtime_hours = seg_ot_hours
            att.shift_anomaly = anomaly
            att.hours_line_ids = [(5, 0, 0)] + line_vals

    # ------------------------------------------------------------------
    # Batch prefetch helpers
    # ------------------------------------------------------------------
    def _prefetch_public_holidays(self, min_dt, max_dt):
        leaves = self.env['resource.calendar.leaves'].sudo().search([
            ('resource_id', '=', False),
            ('date_from', '<=', max_dt),
            ('date_to', '>=', min_dt),
        ])
        res = defaultdict(list)
        for lv in leaves:
            res[lv.company_id.id or False].append((lv.date_from, lv.date_to))
        return res

    def _prefetch_employee_leaves(self, emp_ids, min_dt, max_dt):
        leaves = self.env['hr.leave'].sudo().search([
            ('employee_id', 'in', emp_ids),
            ('state', '=', 'validate'),
            ('date_from', '<=', max_dt),
            ('date_to', '>=', min_dt),
        ])
        res = defaultdict(list)
        for lv in leaves:
            res[lv.employee_id.id].append((lv.date_from, lv.date_to))
        return res

    def _prefetch_sibling_attendances(self, emp_ids, min_dt, max_dt):
        atts = self.env['hr.attendance'].search([
            ('employee_id', 'in', emp_ids),
            ('check_out', '!=', False),
            ('check_in', '>=', min_dt),
            ('check_in', '<=', max_dt),
        ], order='check_in asc')
        res = defaultdict(list)
        for a in atts:
            res[a.employee_id.id].append(a)
        return res

    # ------------------------------------------------------------------
    # Timezone & interval math helpers
    # ------------------------------------------------------------------
    def _get_employee_tz(self):
        self.ensure_one()
        tz_name = (
            self.employee_id.tz
            or self.employee_id.resource_calendar_id.tz
            or self.employee_id.company_id.resource_calendar_id.tz
            or 'UTC'
        )
        return pytz.timezone(tz_name)

    def _get_local_dt(self, utc_naive_dt):
        return self._to_local_naive(utc_naive_dt, self._get_employee_tz())

    @staticmethod
    def _to_local_naive(utc_naive_dt, tz):
        return pytz.UTC.localize(utc_naive_dt).astimezone(tz).replace(tzinfo=None)

    @staticmethod
    def _to_utc_naive(local_naive_dt, tz):
        return tz.localize(local_naive_dt).astimezone(pytz.UTC).replace(tzinfo=None)

    @staticmethod
    def _hour_to_dt(base_date, hour_float):
        total_seconds = int(round(hour_float * 3600))
        return datetime.combine(base_date, time.min) + timedelta(seconds=total_seconds)

    def _get_day_segment_windows(self, base_date, shift):
        windows = []
        for seg in shift.segment_ids:
            start_dt = self._hour_to_dt(base_date + timedelta(days=seg.day_offset), seg.hour_from)
            if seg.is_overnight or seg.hour_to <= seg.hour_from:
                end_dt = self._hour_to_dt(base_date + timedelta(days=seg.day_offset + 1), seg.hour_to)
            else:
                end_dt = self._hour_to_dt(base_date + timedelta(days=seg.day_offset), seg.hour_to)
            windows.append((start_dt, end_dt))
        return windows

    def _apply_segment_grace_and_ot(self, local_ci, local_co, shift):
        if not shift.segment_ids:
            return local_ci, local_co, 'none', 0.0

        windows = (
            self._get_day_segment_windows(local_ci.date() - timedelta(days=1), shift)
            + self._get_day_segment_windows(local_ci.date(), shift)
        )
        # Pick the segment window with maximum overlap
        best_win = None
        best_score = 0.0
        for w_start, w_end in windows:
            overlap = min(local_co, w_end) - max(local_ci, w_start)
            ov_sec = max(0.0, overlap.total_seconds())
            if ov_sec > best_score:
                best_score = ov_sec
                best_win = (w_start, w_end)

        eff_ci, eff_co = local_ci, local_co
        anomaly = 'none'
        if best_win:
            w_start, w_end = best_win
            late_min = (local_ci - w_start).total_seconds() / 60.0
            early_out_min = (w_end - local_co).total_seconds() / 60.0

            if shift.grace_in_minutes > 0 and 0.0 < late_min <= shift.grace_in_minutes:
                eff_ci = w_start
            elif late_min > shift.grace_in_minutes:
                anomaly = 'late_in'

            if shift.grace_out_minutes > 0 and 0.0 < early_out_min <= shift.grace_out_minutes:
                eff_co = w_end
            elif early_out_min > shift.grace_out_minutes and anomaly == 'none':
                anomaly = 'early_out'
        else:
            anomaly = 'overlap_office'

        # Compute overtime as worked time outside all scheduled segment windows
        outside_intervals = [(eff_ci, eff_co)]
        for w_start, w_end in windows:
            next_outside = []
            for o_start, o_end in outside_intervals:
                if w_end <= o_start or w_start >= o_end:
                    next_outside.append((o_start, o_end))
                else:
                    if o_start < w_start:
                        next_outside.append((o_start, w_start))
                    if w_end < o_end:
                        next_outside.append((w_end, o_end))
            outside_intervals = next_outside

        ot_hours = sum(
            max(0.0, (o_end - o_start).total_seconds() / 3600.0)
            for o_start, o_end in outside_intervals
        )
        return eff_ci, eff_co, anomaly, ot_hours

    @staticmethod
    def _apply_rounding(eff_ci, eff_co, shift):
        step = shift.rounding_minutes
        if not step or step <= 0 or eff_co <= eff_ci:
            return eff_co
        dur_min = (eff_co - eff_ci).total_seconds() / 60.0
        if shift.rounding_mode == 'down':
            rounded_min = math.floor(dur_min / step) * step
        elif shift.rounding_mode == 'up':
            rounded_min = math.ceil(dur_min / step) * step
        else:
            # Half-up nearest rounding
            rounded_min = int((dur_min + step / 2.0) // step) * step
        return eff_ci + timedelta(minutes=rounded_min)

    @staticmethod
    def _subtract_middle_break(eff_ci, eff_co, break_hours):
        if break_hours <= 0.0:
            return [(eff_ci, eff_co)]
        mid = eff_ci + (eff_co - eff_ci) / 2
        half_break = timedelta(hours=break_hours / 2.0)
        b_start = max(eff_ci, mid - half_break)
        b_end = min(eff_co, mid + half_break)
        intervals = []
        if b_start > eff_ci:
            intervals.append((eff_ci, b_start))
        if eff_co > b_end:
            intervals.append((b_end, eff_co))
        return intervals

    def _split_by_boundaries(self, sub_start, sub_end, shift):
        boundaries = {sub_start, sub_end}
        cur_date = sub_start.date() - timedelta(days=1)
        end_date = sub_end.date() + timedelta(days=1)
        check_night = shift.shift_mode in ('night_only', 'multi')
        while cur_date <= end_date:
            midnight = datetime.combine(cur_date, time.min)
            if sub_start < midnight < sub_end:
                boundaries.add(midnight)
            if check_night:
                for hr in (shift.night_start_hour, shift.night_end_hour):
                    b_dt = self._hour_to_dt(cur_date, hr)
                    if sub_start < b_dt < sub_end:
                        boundaries.add(b_dt)
            cur_date += timedelta(days=1)

        sorted_b = sorted(boundaries)
        return [(sorted_b[i], sorted_b[i + 1]) for i in range(len(sorted_b) - 1)]

    @staticmethod
    def _is_night_piece(p_start, p_end, shift):
        if shift.shift_mode not in ('night_only', 'multi'):
            return False
        mid = p_start + (p_end - p_start) / 2
        h = mid.hour + mid.minute / 60.0 + mid.second / 3600.0
        ns = shift.night_start_hour
        ne = shift.night_end_hour
        if ns > ne:
            return h >= ns or h < ne
        if ns < ne:
            return ns <= h < ne
        return False

    def _compute_paid_gap_hours(self, eff_ci, shift, siblings, tz):
        prev_co = None
        for sib in siblings:
            if sib.id == self.id or not sib.check_out:
                continue
            sib_ci = self._to_local_naive(sib.check_in, tz)
            sib_co = self._to_local_naive(sib.check_out, tz)
            if sib_ci.date() == eff_ci.date() and sib_co <= eff_ci:
                if prev_co is None or sib_co > prev_co:
                    prev_co = sib_co
        if not prev_co:
            return 0.0
        gap_h = (eff_ci - prev_co).total_seconds() / 3600.0
        if 0.0 < gap_h <= shift.split_max_gap_hours:
            return gap_h
        return 0.0
