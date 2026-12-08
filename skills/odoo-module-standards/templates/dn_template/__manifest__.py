{
    "name": "DN Template Module",
    "version": "19.0.1.0",
    "category": "Uncategorized",
    "summary": "Template skeleton for dn_ custom modules (Odoo 19)",
    "description": """
Skeleton module for custom modules matching MODULE_PREFIX=dn_.
Copy this folder to addons/ and rename to your module name (e.g. dn_my_module).
""",
    "author": "Dyan",
    "depends": ["base"],
    "data": [
        "security/ir.model.access.csv",
        "views/template_views.xml",
    ],
    "demo": [],
    "installable": True,
    "application": False,
    "license": "LGPL-3",
}
