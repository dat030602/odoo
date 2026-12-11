{
    'name': 'Attendance Shift Hours Report',
    'version': '19.0.1.0',
    'category': 'Human Resources/Attendances',
    'sequence': 246,
    'summary': 'Analyze attendance shift hours across regular, night, paid gap, overtime, and holiday breakdowns',
    'description': """
Attendance Shift Hours Report
=============================

Provides analytical reporting on employee attendance shift hours broken down by hour type, shift schedule, department, and date.

Main Features:
--------------
* SQL View Reporting: Aggregates attendance hour lines with employee, department, shift type, and attendance summary metrics (worked, break, paid, and overtime hours).
* Pivot & Graph Analysis: Built-in pivot table grouped by employee, line type, and month, plus stacked bar charts comparing hours and weighted hours.
* List & Search Filtering: Drill down into individual shift hour lines with filters for employee, department, shift type, line type, shift anomalies, public holidays, leave overlaps, and work date.
* Multi-Company & Role Security: Reuses Odoo Attendance access groups (Own Reader, Officer, User, Manager) with multi-company and manager/employee record rules.
* Requirements: Built for Odoo 19.0 and depends on dn_hr_attendance_shift_hours.
    """,
    'author': 'Dyan',
    'license': 'LGPL-3',
    'depends': ['dn_hr_attendance_shift_hours'],
    'data': [
        'security/dn_hr_attendance_shift_hours_report_security.xml',
        'security/ir.model.access.csv',
        'views/hr_attendance_shift_report_views.xml',
    ],
    'installable': True,
    'application': False,
}
