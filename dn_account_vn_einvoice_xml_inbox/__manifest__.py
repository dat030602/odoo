{
    'name': 'VN E-Invoice XML Inbox & 3-Way Matching',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Localizations',
    'summary': 'Vietnamese E-Invoice XML Inbox, X.509/XMLDSig validation, and 3-Way Matching',
    'description': """
Vietnamese E-Invoice (Circular 78/2021/TT-BTC & Decree 123/2020/ND-CP) XML Inbox & 3-Way Matching.
- Ingests vendor e-invoice XMLs
- Validates X.509 certificates and XMLDSig signatures (with signxml graceful fallback)
- Performs 3-Way Matching against Purchase Orders and Stock Pickings with UoM price conversion
- Handles KCT/KKKNT tax labels and mixed-sign adjustment invoices
- Creates draft vendor bills (account.move)
    """,
    'author': 'Majorbird',
    'license': 'LGPL-3',
    'images': ['static/description/banner.png'],
    'depends': ['account', 'purchase', 'stock', 'uom', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'security/vn_einvoice_security.xml',
        'views/vn_einvoice_xml_views.xml',
        'views/account_move_views.xml',
    ],
    'installable': True,
    'application': False,
}
