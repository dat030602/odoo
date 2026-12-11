from odoo import api, fields, models


class HrShiftSegment(models.Model):
    _name = 'hr.shift.segment'
    _description = 'Attendance Shift Segment'
    _order = 'sequence, hour_from, id'

    shift_type_id = fields.Many2one(
        'hr.shift.type',
        string='Shift Type',
        required=True,
        ondelete='cascade',
        index=True,
    )
    name = fields.Char(string='Segment Name', required=True)
    sequence = fields.Integer(default=10)
    hour_from = fields.Float(string='From Hour', required=True, default=8.0)
    hour_to = fields.Float(string='To Hour', required=True, default=17.0)
    is_overnight = fields.Boolean(
        string='Overnight',
        compute='_compute_is_overnight',
        store=True,
    )
    day_offset = fields.Integer(
        string='Day Offset',
        default=0,
        help='Day offset relative to the shift start date (0 for same day, 1 for next day).',
    )

    _check_segment_hours = models.Constraint(
        'CHECK(hour_from >= 0 AND hour_from <= 24 AND hour_to >= 0 AND hour_to <= 24)',
        'Segment hours must be between 0 and 24.',
    )

    @api.depends('hour_from', 'hour_to')
    def _compute_is_overnight(self):
        for seg in self:
            seg.is_overnight = seg.hour_to <= seg.hour_from

