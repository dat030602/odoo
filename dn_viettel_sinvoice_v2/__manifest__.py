# -*- coding: utf-8 -*-
{
    'name': "Viettel S-Invoice V2",
    'version': '19.0.1.0.0',
    'category': 'Accounting/Localizations',
    'summary': 'Integrate Viettel S-Invoice v2 with Odoo 19',
    'description': """
Viettel S-Invoice V2 Integration
=================================
This module integrates Odoo 19 with Viettel S-Invoice electronic invoicing system (API v2).

Key Features:
-------------
* Connect directly with Viettel S-Invoice API v2.
* Issue electronic invoices from customer invoices (account.move) and sale orders.
* Support draft invoice creation, official invoice publishing, replacement, and cancellation.
* View and download signed electronic invoice PDF files and exchange files directly inside Odoo.
* Flexible tax code and invoice type configuration per company.
* Synchronize customer information and invoice statuses automatically.
""",
    'author': 'Dyan',
    'license': 'LGPL-3',
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/data.xml',
        'data/item_type_mapping_data.xml',
        'data/cron.xml',
        'wizard/sinvoice_cancel.xml',
        'wizard/sinvoice_edit.xml',
        'views/product_template.xml',
        'views/res_company.xml',
        'views/res_partner_view.xml',
        'views/viettel_sinvoice_view.xml',
        'views/account_invoice_view.xml',
        'views/log_request_sinvoice_view.xml',
        'views/viettel_sinvoice_config_view.xml',
        'views/viettel_sinvoice_item_type_set_view.xml',
        'views/viettel_sinvoice_type_view.xml',
        'views/sale_order_views.xml',
        'views/account_tax_view.xml',
    ],
    'depends': [
        'base',
        'base_setup',
        'account',
        'sale_management',
    ],

    'installable': True,
    'auto_install': False,
    'application': True,
}
