{
    'name': 'Attendance Shift Hours',
    'version': '19.0.1.0',
    'category': 'Human Resources/Attendances',
    'sequence': 245,
    'summary': 'Calculate attendance hours across night shifts, split shifts, multi-shifts, breaks, grace periods, rounding, and holidays',
    'description': """
Attendance Shift Hours
======================

Extends Odoo Attendances to accurately compute worked, regular, night, break, paid, and weighted hours for complex shift schedules.

Main Features:
--------------
* Shift Types & Segments: Configure shift modes (Off, Night Only, Split Only, Multi-Shift) with custom shift segments and automatic Working Schedule generation (including overnight splitting).
* Night Shift Calculation: Split attendance intervals across midnight and configurable night windows (e.g., 22:00 - 06:00) with shift-start or calendar-day work date basis and night multipliers.
* Split & Multi-Shift Support: Group multiple check-in/check-out pairs on the same day, optionally pay short gaps between segments, and detect early/late overtime against scheduled segments.
* Grace Periods & Rounding: Snap check-in/out times within configurable grace minutes and round durations (up, down, nearest) to configurable minute increments.
* Holiday & Leave Awareness: Detect public holidays from resource calendar leaves and flag overlaps with validated time off requests.
* Seamless Default Fallback: When shift mode is Off, standard Odoo attendance worked_hours and overtime_hours behavior is preserved.
    """,
    'author': 'Dyan',
    'license': 'LGPL-3',
    'depends': ['hr_attendance', 'resource', 'hr_holidays'],
    'data': [
        'security/dn_hr_attendance_shift_hours_security.xml',
        'security/ir.model.access.csv',
        'views/hr_shift_type_views.xml',
        'views/hr_shift_segment_views.xml',
        'views/hr_attendance_hours_line_views.xml',
        'views/hr_employee_views.xml',
        'views/hr_attendance_views.xml',
        'views/res_company_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'installable': True,
    'application': False,
}

