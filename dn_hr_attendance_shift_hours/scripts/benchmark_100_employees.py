#!/usr/bin/env python3
"""Benchmark & realistic data generator for dn_hr_attendance_shift_hours.

Generates 2 full-month scenarios with 100 employees each:
1. Factory (March 2026): Day shift (08:00-17:00) + Night shift (22:00-06:00 overnight),
   including late_in, early_out, early/late OT, daytime overlap, missing check-out,
   month boundary (31/03 -> 01/04), and a system-wide public holiday.
2. Store (April 2026): Split shift (3-5 segments/day) + Office shift (08:00-17:00),
   including opening/closing OT, late_in, early_out, and office-hour punches.

Usage in Odoo shell:
    odoo-bin shell -d odoo19_test_19_0 < dev/dn_hr_attendance_shift_hours/scripts/benchmark_100_employees.py
Or inside odoo-bin shell:
    from odoo.addons.dn_hr_attendance_shift_hours.scripts.benchmark_100_employees import run_benchmark
    run_benchmark(env)
"""

from collections import Counter
from datetime import date, datetime, time as dt_time, timedelta
import random
import sys
import time

import pytz

from odoo.fields import Command


TZ_NAME = 'Asia/Ho_Chi_Minh'
LOCAL_TZ = pytz.timezone(TZ_NAME)
HOLIDAY_NAME = 'Benchmark Public Holiday 2026-03-10'
BENCHMARK_SEED = 202603


def _to_utc_naive(local_naive_dt, tz=LOCAL_TZ):
    """Convert a local naive datetime to UTC naive datetime for Odoo storage."""
    return tz.localize(local_naive_dt).astimezone(pytz.UTC).replace(tzinfo=None)


def _local_dt(day_date, hour_float):
    """Build a local naive datetime from a date and float hour (supports >= 24.0)."""
    total_seconds = int(round(hour_float * 3600))
    return datetime.combine(day_date, dt_time.min) + timedelta(seconds=total_seconds)


def _jitter_local_dt(rng, base_dt, min_dt=None, max_dt=None, max_minutes=25):
    """Apply deterministic minute (+/-1..max_minutes) and second (1..59) jitter."""
    sign = rng.choice((-1, 1))
    delta_min = rng.randint(1, max_minutes)
    delta_sec = rng.randint(1, 59)
    offset = timedelta(seconds=sign * (delta_min * 60 + delta_sec))
    dt = base_dt + offset

    if min_dt is not None and dt < min_dt:
        dt = min_dt
    if max_dt is not None and dt > max_dt:
        dt = max_dt

    # Ensure seconds are never :00 (and avoid landing on exact :00 minute if possible)
    if dt.second == 0:
        sec_nudge = rng.randint(1, 59)
        cand = dt + timedelta(seconds=sec_nudge)
        if max_dt is not None and cand > max_dt:
            cand = dt - timedelta(seconds=sec_nudge)
        if (min_dt is None or cand >= min_dt) and (max_dt is None or cand <= max_dt):
            dt = cand
    return dt


def _jitter_day_segments(rng, day_date, segs, prev_co_local=None):
    """Apply non-overlapping minute+second jitter to an employee's day segments.

    :param segs: list of (ci_hr, co_hr) tuples in chronological order; co_hr may be None.
    :return: (list of (ci_local, co_local), last_co_local)
    """
    jittered = []
    for idx, (ci_hr, co_hr) in enumerate(segs):
        base_ci = _local_dt(day_date, ci_hr)
        base_co = _local_dt(day_date, co_hr) if co_hr is not None else None

        ci_min = base_ci - timedelta(minutes=25)
        if prev_co_local is not None:
            ci_min = max(ci_min, prev_co_local + timedelta(seconds=90))
        ci_max = base_ci + timedelta(minutes=25)
        if base_co is not None:
            ci_max = min(ci_max, base_co - timedelta(minutes=20))
        if ci_min > ci_max:
            ci_max = ci_min

        ci_local = _jitter_local_dt(rng, base_ci, min_dt=ci_min, max_dt=ci_max)

        if base_co is None:
            co_local = None
        else:
            co_min = max(base_co - timedelta(minutes=25), ci_local + timedelta(minutes=15))
            co_max = base_co + timedelta(minutes=25)
            if idx + 1 < len(segs):
                next_base_ci = _local_dt(day_date, segs[idx + 1][0])
                co_max = min(co_max, next_base_ci - timedelta(minutes=5))
            if co_min > co_max:
                co_min = min(co_max, ci_local + timedelta(minutes=5))
            co_local = _jitter_local_dt(rng, base_co, min_dt=co_min, max_dt=co_max)
            prev_co_local = co_local

        jittered.append((ci_local, co_local))
    return jittered, prev_co_local


def _reset_company_benchmark_data(env, company_name, payroll_prefix=None):
    """Find or create a benchmark company and clear any previous benchmark records."""
    Company = env['res.company'].sudo()
    company = Company.search([('name', '=', company_name)], limit=1)
    if company:
        emps = env['hr.employee'].sudo().with_context(active_test=False).search([
            ('company_id', '=', company.id),
        ])
        if 'hr.payslip' in env:
            slip_domain = [('company_id', '=', company.id)]
            if emps:
                slip_domain = ['|', ('company_id', '=', company.id), ('employee_id', 'in', emps.ids)]
            slips = env['hr.payslip'].sudo().search(slip_domain)
            if slips:
                non_draft = slips.filtered(lambda s: s.state not in ('draft', 'cancel'))
                if non_draft:
                    non_draft.write({'state': 'cancel'})
                slips.unlink()
        if emps:
            if 'hr.work.entry' in env:
                work_entries = env['hr.work.entry'].sudo().search([('employee_id', 'in', emps.ids)])
                if work_entries:
                    work_entries.unlink()
            atts = env['hr.attendance'].sudo().search([('employee_id', 'in', emps.ids)])
            if atts:
                atts.unlink()
            emps.unlink()
        if payroll_prefix and 'hr.payroll.structure' in env:
            old_structs = env['hr.payroll.structure'].sudo().with_context(active_test=False).search([
                ('name', '=', f'{payroll_prefix} Benchmark Salary Structure'),
            ])
            if old_structs:
                old_structs.unlink()
            old_types = env['hr.payroll.structure.type'].sudo().search([
                ('name', '=', f'{payroll_prefix} Benchmark Structure Type'),
            ])
            if old_types:
                old_types.unlink()
        shifts = env['hr.shift.type'].sudo().with_context(active_test=False).search([
            ('company_id', '=', company.id),
        ])
        if shifts:
            calendars = shifts.mapped('resource_calendar_id')
            shifts.unlink()
            if calendars:
                calendars.unlink()
        company.write({
            'shift_mode': 'multi',
            'override_native_overtime': True,
        })
    else:
        company = Company.create({
            'name': company_name,
            'shift_mode': 'multi',
            'override_native_overtime': True,
        })
    if company.resource_calendar_id:
        company.resource_calendar_id.tz = TZ_NAME
    return company


def _create_shift_type(env, vals, segments_vals):
    """Create an hr.shift.type with segments and generate its resource.calendar."""
    shift = env['hr.shift.type'].sudo().create({
        **vals,
        'segment_ids': [(0, 0, seg) for seg in segments_vals],
    })
    shift.action_generate_calendar()
    return shift


def _ensure_public_holiday(env, company):
    """Create a company-wide public holiday (resource_id=False) on 2026-03-10."""
    Leaves = env['resource.calendar.leaves'].sudo()
    existing = Leaves.search([
        ('name', '=', HOLIDAY_NAME),
        ('resource_id', '=', False),
    ])
    if existing:
        existing.unlink()
    hol_date = date(2026, 3, 10)
    vals = {
        'name': HOLIDAY_NAME,
        'resource_id': False,
        'date_from': _to_utc_naive(_local_dt(hol_date, 0.0)),
        'date_to': _to_utc_naive(_local_dt(hol_date, 23.999)),
        'time_type': 'leave',
    }
    if company.resource_calendar_id:
        vals['calendar_id'] = company.resource_calendar_id.id
    return Leaves.with_company(company).create(vals)


def _append_attendance(att_vals_list, emp_id, ci_local, co_local=None):
    """Append an attendance dict with UTC-naive timestamps."""
    vals = {
        'employee_id': emp_id,
        'check_in': _to_utc_naive(ci_local),
    }
    if co_local is not None:
        vals['check_out'] = _to_utc_naive(co_local)
    att_vals_list.append(vals)


def _run_factory_scenario(env):
    """Scenario 1: Factory (100 employees x March 2026, Day + Overnight Night shift)."""
    company = _reset_company_benchmark_data(env, 'Factory Benchmark Co', payroll_prefix='Factory')
    _ensure_public_holiday(env, company)
    rng = random.Random(BENCHMARK_SEED)

    day_shift = _create_shift_type(
        env,
        {
            'name': 'Factory Day Shift (08:00-17:00)',
            'code': 'FAC_DAY',
            'company_id': company.id,
            'shift_mode': 'multi',
            'night_workdate_basis': 'shift_start',
            'night_start_hour': 22.0,
            'night_end_hour': 6.0,
            'break_hours': 1.0,
            'grace_in_minutes': 10,
            'grace_out_minutes': 10,
            'rounding_minutes': 15,
            'rounding_mode': 'nearest',
            'mult_regular': 1.0,
            'mult_night': 1.3,
            'mult_overtime': 1.5,
            'mult_holiday': 2.0,
        },
        [{'name': 'Day Shift', 'sequence': 10, 'hour_from': 8.0, 'hour_to': 17.0}],
    )

    night_shift = _create_shift_type(
        env,
        {
            'name': 'Factory Night Shift (22:00-06:00)',
            'code': 'FAC_NIGHT',
            'company_id': company.id,
            'shift_mode': 'multi',
            'night_workdate_basis': 'shift_start',
            'night_start_hour': 22.0,
            'night_end_hour': 6.0,
            'break_hours': 0.5,
            'grace_in_minutes': 10,
            'grace_out_minutes': 10,
            'rounding_minutes': 15,
            'rounding_mode': 'nearest',
            'mult_regular': 1.0,
            'mult_night': 1.3,
            'mult_overtime': 1.5,
            'mult_holiday': 2.0,
        },
        [{'name': 'Night Shift', 'sequence': 10, 'hour_from': 22.0, 'hour_to': 6.0}],
    )

    # 2 factories x 50 employees = 100 employees (50 Day + 50 Night)
    emp_vals = []
    for fac_idx in (1, 2):
        for i in range(50):
            is_night = i >= 25
            shift = night_shift if is_night else day_shift
            emp_vals.append({
                'name': f'Factory {fac_idx} Worker {i + 1:02d}',
                'company_id': company.id,
                'tz': TZ_NAME,
                'shift_type_id': shift.id,
            })
    employees = env['hr.employee'].sudo().create(emp_vals)

    start_date = date(2026, 3, 1)
    end_date = date(2026, 3, 31)
    att_vals = []

    for idx, emp in enumerate(employees):
        is_night = emp.shift_type_id.id == night_shift.id
        prev_co_local = None
        cur_date = start_date
        while cur_date <= end_date:
            # Rest on Sundays except keep month start/end/holiday active
            if cur_date.weekday() == 6 and cur_date not in (start_date, end_date):
                cur_date += timedelta(days=1)
                continue

            day_num = cur_date.day
            is_last_day = cur_date == end_date
            day_segs = []

            if not is_night:
                # Day shift (08:00-17:00)
                if is_last_day and idx % 20 == 0:
                    # Missing check-out at end of month
                    day_segs.append((8.0, None))
                else:
                    ci_hr, co_hr = 8.0, 17.0
                    selector = (idx + day_num) % 12
                    if selector == 1:
                        ci_hr = 8.4  # late_in (08:24)
                    elif selector == 2:
                        ci_hr = 7.25  # early_in OT (07:15)
                    elif selector == 3:
                        co_hr = 16.3  # early_out (16:18)
                    elif selector == 4:
                        co_hr = 19.0  # late_out OT (19:00)
                    day_segs.append((ci_hr, co_hr))
            else:
                # Night shift (22:00 - 06:00 next day; 31/03 -> 01/04 crosses month boundary)
                # Occasional daytime punch (10:00-13:00) that does not overlap 22:00-06:00
                if cur_date.weekday() == 2 and idx % 5 == 0:
                    day_segs.append((10.0, 13.0))

                if is_last_day and idx % 20 == 1:
                    # Missing check-out on 31/03 night shift
                    day_segs.append((22.0, None))
                else:
                    ci_hr, co_hr = 22.0, 30.0  # 30.0 = 06:00 next day
                    selector = (idx + day_num) % 12
                    if selector == 1:
                        ci_hr = 22.5  # late_in (22:30)
                    elif selector == 2:
                        ci_hr = 21.0  # early_in OT (21:00)
                    elif selector == 3:
                        co_hr = 29.25  # early_out (05:15 next day)
                    elif selector == 4:
                        co_hr = 31.5  # late_out OT (07:30 next day)
                    day_segs.append((ci_hr, co_hr))

            jittered_pairs, prev_co_local = _jitter_day_segments(
                rng, cur_date, day_segs, prev_co_local=prev_co_local,
            )
            for ci_local, co_local in jittered_pairs:
                _append_attendance(att_vals, emp.id, ci_local, co_local)

            cur_date += timedelta(days=1)

    env.flush_all()
    t0 = time.perf_counter()
    attendances = env['hr.attendance'].sudo().create(att_vals)
    env.flush_all()
    elapsed = time.perf_counter() - t0

    stats = _collect_and_print_stats(
        env,
        'SCENARIO 1: FACTORY (100 employees x March 2026, Day + Overnight Night)',
        company,
        employees,
        attendances,
        elapsed,
    )
    stats['payroll'] = _run_payroll_scenario(
        env, company, employees, start_date, end_date, prefix='Factory',
    )
    return stats


def _run_store_scenario(env):
    """Scenario 2: Store (100 employees x April 2026, Split 3-5 segments + Office)."""
    company = _reset_company_benchmark_data(env, 'Store Benchmark Co', payroll_prefix='Store')
    rng = random.Random(BENCHMARK_SEED + 1)

    split_shift = _create_shift_type(
        env,
        {
            'name': 'Store Split Shift (4 Segments)',
            'code': 'STR_SPLIT',
            'company_id': company.id,
            'shift_mode': 'split_only',
            'split_gap_paid': True,
            'split_max_gap_hours': 3.0,
            'grace_in_minutes': 5,
            'grace_out_minutes': 5,
            'rounding_minutes': 15,
            'rounding_mode': 'nearest',
            'mult_regular': 1.0,
            'mult_night': 1.3,
            'mult_overtime': 1.5,
            'mult_holiday': 2.0,
        },
        [
            {'name': 'Morning Open', 'sequence': 10, 'hour_from': 7.0, 'hour_to': 9.5},
            {'name': 'Noon Peak', 'sequence': 20, 'hour_from': 11.0, 'hour_to': 13.5},
            {'name': 'Afternoon', 'sequence': 30, 'hour_from': 15.0, 'hour_to': 17.5},
            {'name': 'Evening Close', 'sequence': 40, 'hour_from': 19.0, 'hour_to': 21.5},
        ],
    )

    office_shift = _create_shift_type(
        env,
        {
            'name': 'Store Office Shift (08:00-17:00)',
            'code': 'STR_OFFICE',
            'company_id': company.id,
            'shift_mode': 'multi',
            'break_hours': 1.0,
            'grace_in_minutes': 10,
            'grace_out_minutes': 10,
            'rounding_minutes': 15,
            'rounding_mode': 'nearest',
            'mult_regular': 1.0,
            'mult_night': 1.3,
            'mult_overtime': 1.5,
            'mult_holiday': 2.0,
        },
        [{'name': 'Office Hours', 'sequence': 10, 'hour_from': 8.0, 'hour_to': 17.0}],
    )

    # 2 stores x 10 part-time split-shift + 80 store/office staff = 100 employees
    emp_vals = []
    for store_idx in (1, 2):
        for i in range(10):
            emp_vals.append({
                'name': f'Store {store_idx} Part-Time {i + 1:02d}',
                'company_id': company.id,
                'tz': TZ_NAME,
                'shift_type_id': split_shift.id,
            })
    for i in range(80):
        # 30 full-time store split-shift + 50 office staff
        shift = split_shift if i < 30 else office_shift
        role = 'Floor' if i < 30 else 'Office'
        emp_vals.append({
            'name': f'Store {role} Staff {i + 1:02d}',
            'company_id': company.id,
            'tz': TZ_NAME,
            'shift_type_id': shift.id,
        })
    employees = env['hr.employee'].sudo().create(emp_vals)

    start_date = date(2026, 4, 1)
    end_date = date(2026, 4, 30)
    att_vals = []

    for idx, emp in enumerate(employees):
        is_split = emp.shift_type_id.id == split_shift.id
        prev_co_local = None
        cur_date = start_date
        while cur_date <= end_date:
            day_num = cur_date.day
            if is_split:
                # 6 days/week (rest on Sunday except 1st/last day)
                if cur_date.weekday() == 6 and cur_date not in (start_date, end_date):
                    cur_date += timedelta(days=1)
                    continue

                pattern = (idx + day_num) % 3
                if pattern == 0:
                    # 3 segments/day with late_in & early_out variations
                    segs = [
                        (7.35 if (idx + day_num) % 6 == 0 else 7.0, 9.5),
                        (11.0, 13.1 if (idx + day_num) % 9 == 0 else 13.5),
                        (19.0, 21.5),
                    ]
                elif pattern == 1:
                    # 4 segments/day with opening OT & closing OT
                    segs = [
                        (6.25, 9.5),   # early OT cleaning/opening
                        (11.0, 13.5),
                        (15.0, 17.5),
                        (19.0, 22.25), # late OT closing
                    ]
                else:
                    # 5 pairs/day (including extra office-hour / admin punch 09:45-10:45)
                    segs = [
                        (7.0, 9.5),
                        (9.75, 10.75),  # office-hour overlap slot
                        (11.0, 13.5),
                        (15.0, 17.5),
                        (19.0, 22.0),
                    ]
            else:
                # Office staff (Mon-Fri)
                if cur_date.weekday() >= 5:
                    cur_date += timedelta(days=1)
                    continue
                ci_hr, co_hr = 8.0, 17.0
                selector = (idx + day_num) % 10
                if selector == 1:
                    ci_hr = 8.3  # late_in
                elif selector == 2:
                    ci_hr = 7.5  # early OT
                elif selector == 3:
                    co_hr = 16.4  # early_out
                elif selector == 4:
                    co_hr = 18.5  # late OT
                segs = [(ci_hr, co_hr)]

            jittered_pairs, prev_co_local = _jitter_day_segments(
                rng, cur_date, segs, prev_co_local=prev_co_local,
            )
            for ci_local, co_local in jittered_pairs:
                _append_attendance(att_vals, emp.id, ci_local, co_local)

            cur_date += timedelta(days=1)

    env.flush_all()
    t0 = time.perf_counter()
    attendances = env['hr.attendance'].sudo().create(att_vals)
    env.flush_all()
    elapsed = time.perf_counter() - t0

    stats = _collect_and_print_stats(
        env,
        'SCENARIO 2: STORE (100 employees x April 2026, Split 3-5 segments + Office)',
        company,
        employees,
        attendances,
        elapsed,
    )
    stats['payroll'] = _run_payroll_scenario(
        env, company, employees, start_date, end_date, prefix='Store',
    )
    return stats


def _collect_and_print_stats(env, title, company, employees, attendances, elapsed_sec):
    """Aggregate and print benchmark metrics for a scenario."""
    HoursLine = env['hr.attendance.hours.line'].sudo()
    grouped_lines = HoursLine._read_group(
        domain=[('attendance_id', 'in', attendances.ids)],
        groupby=['line_type'],
        aggregates=['__count', 'hours:sum', 'weighted_hours:sum'],
    )

    line_hours = Counter()
    line_count = 0
    total_weighted_lines = 0.0
    for line_type, count, sum_hours, sum_weighted in grouped_lines:
        line_hours[line_type] = sum_hours
        line_count += count
        total_weighted_lines += sum_weighted

    anomaly_counts = Counter(attendances.mapped('shift_anomaly'))
    total_ot_hours = sum(attendances.mapped('shift_overtime_hours'))
    total_weighted_att = sum(attendances.mapped('weighted_hours'))

    print('=' * 76)
    print(title)
    print(f'Company             : {company.name} (id={company.id})')
    print(f'Employees           : {len(employees)}')
    print(f'hr.attendance       : {len(attendances)}')
    print(f'hours.line records  : {line_count}')
    print(f'Elapsed time (sec)  : {elapsed_sec:.3f}s ({len(attendances) / max(elapsed_sec, 1e-6):.1f} att/s)')
    print('-' * 76)
    print('Hours Breakdown:')
    for l_type in ('regular', 'night', 'gap_paid', 'overtime', 'holiday'):
        print(f'  {l_type:<12}: {line_hours[l_type]:10.2f} h')
    print(f'  {"shift_ot":<12}: {total_ot_hours:10.2f} h (attendance.shift_overtime_hours)')
    print(f'  {"weighted":<12}: {total_weighted_att:10.2f} h (lines sum: {total_weighted_lines:.2f} h)')
    print('-' * 76)
    print('Shift Anomalies:')
    for anom in ('none', 'late_in', 'early_out', 'missing_checkout', 'overlap_office'):
        print(f'  {anom:<18}: {anomaly_counts[anom]}')
    print('=' * 76)

    return {
        'company_id': company.id,
        'employees': len(employees),
        'attendances': len(attendances),
        'hours_lines': line_count,
        'elapsed_sec': elapsed_sec,
        'hours': dict(line_hours),
        'shift_overtime_hours': total_ot_hours,
        'weighted_hours': total_weighted_att,
        'anomalies': dict(anomaly_counts),
    }


def _ensure_payroll_structure(payroll_env, prefix):
    """Create minimal Odoo 19 payroll structure type & salary structure with rules."""
    StructType = payroll_env['hr.payroll.structure.type'].sudo()
    Struct = payroll_env['hr.payroll.structure'].sudo()

    work_entry_att = payroll_env.ref(
        'hr_work_entry.work_entry_type_attendance', raise_if_not_found=False,
    )
    struct_type_vals = {
        'name': f'{prefix} Benchmark Structure Type',
        'default_schedule_pay': 'monthly',
        'wage_type': 'monthly',
    }
    if work_entry_att:
        struct_type_vals['default_work_entry_type_id'] = work_entry_att.id
    struct_type = StructType.create(struct_type_vals)

    struct = Struct.create({
        'name': f'{prefix} Benchmark Salary Structure',
        'type_id': struct_type.id,
        'country_id': False,
        'use_worked_day_lines': True,
    })

    if not struct.rule_ids:
        basic_cat = payroll_env.ref('hr_payroll.BASIC', raise_if_not_found=False)
        gross_cat = payroll_env.ref('hr_payroll.GROSS', raise_if_not_found=False)
        net_cat = payroll_env.ref('hr_payroll.NET', raise_if_not_found=False)
        if not (basic_cat and gross_cat and net_cat):
            raise RuntimeError(
                'Missing hr_payroll rule categories (hr_payroll.BASIC / GROSS / NET).'
            )
        payroll_env['hr.salary.rule'].sudo().create([
            {
                'name': 'Basic Salary',
                'code': 'BASIC',
                'sequence': 1,
                'category_id': basic_cat.id,
                'struct_id': struct.id,
                'condition_select': 'none',
                'amount_select': 'code',
                'amount_python_compute': 'result = payslip.paid_amount',
            },
            {
                'name': 'Gross Salary',
                'code': 'GROSS',
                'sequence': 100,
                'category_id': gross_cat.id,
                'struct_id': struct.id,
                'condition_select': 'none',
                'amount_select': 'code',
                'amount_python_compute': "result = categories['BASIC'] + categories['ALW']",
            },
            {
                'name': 'Net Salary',
                'code': 'NET',
                'sequence': 200,
                'category_id': net_cat.id,
                'struct_id': struct.id,
                'condition_select': 'none',
                'amount_select': 'code',
                'amount_python_compute': "result = categories['BASIC'] + categories['ALW'] + categories['DED']",
            },
        ])

    struct_type.default_struct_id = struct.id
    return struct_type, struct


def _setup_employee_versions_for_payroll(payroll_env, employees, struct_type, base_wage=5000.0):
    """Configure hr.version on each employee for Odoo 19 payroll computation."""
    Version = payroll_env['hr.version'].sudo()
    work_entry_selections = dict(Version._fields['work_entry_source'].selection)
    work_entry_source = 'attendance' if 'attendance' in work_entry_selections else 'calendar'
    contract_start = date(2026, 1, 1)

    for idx, emp in enumerate(employees):
        calendar = emp.shift_type_id.resource_calendar_id or emp.company_id.resource_calendar_id
        version_vals = {
            'date_version': contract_start,
            'contract_date_start': contract_start,
            'contract_date_end': False,
            'wage': base_wage + (idx % 10) * 250.0,
            'structure_type_id': struct_type.id,
            'resource_calendar_id': calendar.id if calendar else False,
            'work_entry_source': work_entry_source,
        }
        if emp.version_id:
            emp.version_id.sudo().write(version_vals)
        else:
            Version.create({**version_vals, 'employee_id': emp.id})


def _run_payroll_scenario(env, company, employees, date_from, date_to, prefix, base_wage=5000.0):
    """Create and compute 100 hr.payslip records for a scenario company."""
    if 'hr.payslip' not in env:
        print(f'[Payroll:{prefix}] SKIPPED - hr_payroll module is not installed.')
        return {'installed': False}

    payroll_env = env(
        context=dict(env.context, allowed_company_ids=[company.id]),
    )

    try:
        struct_type, struct = _ensure_payroll_structure(payroll_env, prefix)
        _setup_employee_versions_for_payroll(
            payroll_env, employees, struct_type, base_wage=base_wage,
        )

        payslip_vals = []
        for emp in employees:
            version = emp.version_id
            if not version or not version.structure_type_id:
                raise RuntimeError(f'Employee {emp.name} is missing hr.version or structure_type_id.')
            payslip_vals.append({
                'name': f'{prefix} Payslip - {emp.name} ({date_from:%Y-%m})',
                'employee_id': emp.id,
                'version_id': version.id,
                'struct_id': struct.id,
                'date_from': date_from,
                'date_to': date_to,
            })

        payroll_env.flush_all()
        t0 = time.perf_counter()
        payslips = payroll_env['hr.payslip'].sudo().create(payslip_vals)
        payslips.compute_sheet()
        payroll_env.flush_all()
        payroll_elapsed = time.perf_counter() - t0
    except Exception as exc:
        raise RuntimeError(
            f'Payroll computation failed for {prefix} ({company.name}): {exc}'
        ) from exc

    if not payslips.mapped('line_ids'):
        raise RuntimeError(
            f'Payroll computation produced 0 payslip lines for {prefix} ({company.name}); '
            'check salary rules configuration.'
        )

    worked_days_groups = payroll_env['hr.payslip.worked_days'].sudo()._read_group(
        domain=[('payslip_id', 'in', payslips.ids)],
        groupby=['work_entry_type_id'],
        aggregates=['number_of_hours:sum', 'number_of_days:sum', 'amount:sum'],
    )
    worked_by_type = {}
    for we_type, sum_hours, sum_days, sum_amount in worked_days_groups:
        label = f'{we_type.code or "N/A"} ({we_type.name})' if we_type else 'Undefined'
        worked_by_type[label] = {
            'hours': sum_hours,
            'days': sum_days,
            'amount': sum_amount,
        }

    total_basic_wage = sum(payslips.mapped('basic_wage'))
    total_net_wage = sum(payslips.mapped('net_wage'))

    print('-' * 76)
    print(f'Payroll Summary ({prefix}: {date_from} -> {date_to}):')
    print(f'  Payslips created    : {len(payslips)}')
    print(f'  Compute time (sec)  : {payroll_elapsed:.3f}s ({len(payslips) / max(payroll_elapsed, 1e-6):.1f} slip/s)')
    print(f'  Total Basic Wage    : {total_basic_wage:,.2f}')
    print(f'  Total Net Wage      : {total_net_wage:,.2f}')
    print('  Worked Days by Work Entry Type:')
    if worked_by_type:
        for label, metrics in sorted(worked_by_type.items()):
            print(
                f'    {label:<32}: {metrics["hours"]:10.2f} h | '
                f'{metrics["days"]:8.2f} d | amt={metrics["amount"]:12,.2f}'
            )
    else:
        print('    (no worked_days lines generated)')
    print('=' * 76)

    return {
        'installed': True,
        'payslips': len(payslips),
        'elapsed_sec': payroll_elapsed,
        'total_basic_wage': total_basic_wage,
        'total_net_wage': total_net_wage,
        'worked_days_by_type': worked_by_type,
    }


def _grant_admin_multi_company(env, company_ids):
    """Ensure base.user_admin has base.group_multi_company and access to benchmark companies."""
    admin = env.ref('base.user_admin', raise_if_not_found=False)
    if not admin:
        return
    admin = admin.sudo()
    multi_company_group = env.ref('base.group_multi_company', raise_if_not_found=False)
    vals = {'company_ids': [Command.link(cid) for cid in company_ids]}
    if multi_company_group and multi_company_group not in admin.all_group_ids:
        vals['group_ids'] = [Command.link(multi_company_group.id)]
    admin.write(vals)


def run_benchmark(env, commit=True):
    """Run both 100-employee full-month benchmark scenarios."""
    print('Starting dn_hr_attendance_shift_hours benchmark (2 x 100 employees x 1 month)...')
    t_start = time.perf_counter()
    res_factory = _run_factory_scenario(env)
    res_store = _run_store_scenario(env)
    _grant_admin_multi_company(env, [res_factory['company_id'], res_store['company_id']])
    total_elapsed = time.perf_counter() - t_start

    print(f'Total benchmark wall time: {total_elapsed:.3f}s')
    if commit:
        env.cr.commit()
        print('Database transaction committed.')
    else:
        print('Database transaction NOT committed (commit=False).')

    return {'factory': res_factory, 'store': res_store, 'total_elapsed_sec': total_elapsed}


if __name__ in ('__main__', '__console__') and 'env' in globals():
    run_benchmark(env, commit='--no-commit' not in sys.argv)
