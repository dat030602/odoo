# -*- coding: utf-8 -*-
{
    'name': 'MISA Connector Base',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Localizations',
    'summary': 'Core MISA API connector, sequential queue jobs, and API logging',
    'description': """
MISA Connector Base
===================
Core infrastructure module for the MISA connector ecosystem:
* Standardized HTTP MISA API request framework (_misa_request) with automatic logging.
* MISA API request/response log management (misa.api.log).
* Sequential queue job system (misa.queue.job) to prevent invoice numbering conflicts.
    """,
    'author': 'Dyan',
    'license': 'LGPL-3',
    'depends': ['base', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_cron_data.xml',
        'views/res_company_views.xml',
        'views/misa_api_log_views.xml',
        'views/misa_queue_job_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
