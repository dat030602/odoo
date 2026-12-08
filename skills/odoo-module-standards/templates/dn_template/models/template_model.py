from odoo import models, fields, api


class DnTemplateModel(models.Model):
    _name = "dn.template.model"
    _description = "DN Template Model"

    name = fields.Char(string="Name", required=True)
    active = fields.Boolean(string="Active", default=True)

    @api.model
    def _example_helper(self):
        """Example single-purpose helper. Comment why, not what."""
        return True
