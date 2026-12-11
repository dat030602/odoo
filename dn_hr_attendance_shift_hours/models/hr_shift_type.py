from odoo import fields, models


class HrShiftType(models.Model):
    _name = 'hr.shift.type'
    _description = 'Attendance Shift Type'
    _order = 'name, id'

    name = fields.Char(string='Shift Name', required=True)
    code = fields.Char(string='Code')
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        index=True,
    )
    shift_mode = fields.Selection(
        [
            ('off', 'Off (Odoo Default)'),
            ('night_only', 'Night Shift'),
            ('split_only', 'Split Shift'),
            ('multi', 'Multi-Shift'),
        ],
        string='Shift Mode',
        default='night_only',
        required=True,
    )
    night_workdate_basis = fields.Selection(
        [
            ('shift_start', 'Shift Start Date'),
            ('calendar_day', 'Calendar Day'),
        ],
        string='Night Work Date Basis',
        default='shift_start',
        required=True,
    )
    night_start_hour = fields.Float(string='Night Start Hour', default=22.0)
    night_end_hour = fields.Float(string='Night End Hour', default=6.0)
    mult_night = fields.Float(string='Night Multiplier', default=1.3)
    break_hours = fields.Float(string='Break Hours', default=0.0)

    split_max_gap_hours = fields.Float(string='Max Paid Gap Hours', default=4.0)
    split_gap_paid = fields.Boolean(string='Pay Gap Between Segments', default=False)

    grace_in_minutes = fields.Integer(string='Grace In (Minutes)', default=0)
    grace_out_minutes = fields.Integer(string='Grace Out (Minutes)', default=0)
    rounding_minutes = fields.Integer(string='Rounding Increment (Minutes)', default=0)
    rounding_mode = fields.Selection(
        [
            ('nearest', 'Nearest'),
            ('up', 'Up'),
            ('down', 'Down'),
        ],
        string='Rounding Mode',
        default='nearest',
        required=True,
    )

    mult_regular = fields.Float(string='Regular Multiplier', default=1.0)
    mult_overtime = fields.Float(string='Overtime Multiplier', default=1.5)
    mult_holiday = fields.Float(string='Holiday Multiplier', default=2.0)

    segment_ids = fields.One2many(
        'hr.shift.segment',
        'shift_type_id',
        string='Shift Segments',
    )
    resource_calendar_id = fields.Many2one(
        'resource.calendar',
        string='Working Schedule',
        copy=False,
    )

    _check_night_hours = models.Constraint(
        'CHECK(night_start_hour >= 0 AND night_start_hour <= 24 AND night_end_hour >= 0 AND night_end_hour <= 24)',
        'Night start and end hours must be between 0 and 24.',
    )
    _check_multipliers = models.Constraint(
        'CHECK(mult_regular >= 0 AND mult_night >= 0 AND mult_overtime >= 0 AND mult_holiday >= 0)',
        'Shift multipliers must be non-negative.',
    )

    def action_generate_calendar(self):
        """Generate or update a resource.calendar from segments, splitting overnight segments at midnight."""
        ResourceCalendar = self.env['resource.calendar']
        for shift in self:
            tz = self.env.user.tz or shift.company_id.resource_calendar_id.tz or 'UTC'
            if not shift.resource_calendar_id:
                shift.resource_calendar_id = ResourceCalendar.create({
                    'name': shift.name,
                    'company_id': shift.company_id.id,
                    'tz': tz,
                    'flexible_hours': False,
                })
            calendar = shift.resource_calendar_id
            attendance_vals = []
            for dow in range(7):
                next_dow = (dow + 1) % 7
                for seg in shift.segment_ids:
                    if seg.is_overnight or seg.hour_to <= seg.hour_from:
                        if seg.hour_from < 24.0:
                            attendance_vals.append({
                                'name': f'{seg.name} (Part 1)',
                                'dayofweek': str(dow),
                                'hour_from': seg.hour_from,
                                'hour_to': 24.0,
                                'day_period': 'afternoon',
                            })
                        if seg.hour_to > 0.0:
                            attendance_vals.append({
                                'name': f'{seg.name} (Part 2)',
                                'dayofweek': str(next_dow),
                                'hour_from': 0.0,
                                'hour_to': seg.hour_to,
                                'day_period': 'morning',
                            })
                    else:
                        attendance_vals.append({
                            'name': seg.name,
                            'dayofweek': str(dow),
                            'hour_from': seg.hour_from,
                            'hour_to': seg.hour_to,
                            'day_period': 'morning' if seg.hour_from < 12.0 else 'afternoon',
                        })
            calendar.write({
                'name': shift.name,
                'attendance_ids': [(5, 0, 0)] + [(0, 0, vals) for vals in attendance_vals],
            })
        return True

