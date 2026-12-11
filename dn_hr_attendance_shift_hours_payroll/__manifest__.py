{
    'name': 'Attendance Shift Hours Payroll',
    'version': '19.0.1.0',
    'category': 'Human Resources/Payroll',
    'sequence': 246,
    'summary': 'Integrate shift attendance hour lines into Odoo Payroll worked days',
    'description': """
Attendance Shift Hours Payroll
==============================

Bridges Attendance Shift Hours with Odoo Payroll so payslips automatically compute worked days from shift-calculated attendance hour lines.

Main Features:
--------------
* Automatic Worked Days Aggregation: Aggregates hr.attendance.hours.line records within the payslip period by line type (Regular, Night, Paid Gap, Overtime, Holiday).
* Configurable Work Entry Type Mapping: Maps each shift hour line type to an hr.work.entry.type on each Shift Type, with preconfigured default work entry types.
* Per-Shift Opt-In/Out: Enable or disable shift-based payroll worked days per Shift Type via the Use Shift Hours in Payroll option.
* Seamless Standard Fallback: When the employee has no Shift Type, shift mode is Off, or Use Shift Hours in Payroll is disabled, standard Odoo Payroll worked days calculation is preserved without duplication.
    """,
    'author': 'Dyan',
    'license': 'LGPL-3',
    'depends': ['dn_hr_attendance_shift_hours', 'hr_payroll'],
    'data': [
        'data/hr_work_entry_type_data.xml',
        'views/hr_shift_type_views.xml',
    ],
    'installable': True,
    'auto_install': True,
    'application': False,
}
