from odoo import fields, models


class VnEinvoiceXmlLine(models.Model):
    _name = 'vn.einvoice.xml.line'
    _description = 'Vietnamese E-Invoice XML Line'
    _order = 'sequence, id'

    einvoice_id = fields.Many2one(
        'vn.einvoice.xml',
        string='E-Invoice',
        required=True,
        ondelete='cascade',
        index=True,
    )
    company_id = fields.Many2one(
        related='einvoice_id.company_id',
        store=True,
        readonly=True,
    )
    sequence = fields.Integer(string='Sequence', default=10)
    product_name = fields.Char(string='Product Name', required=True, readonly=True)
    product_id = fields.Many2one('product.product', string='Matched Product')
    uom_name = fields.Char(string='UoM Name', readonly=True)
    uom_id = fields.Many2one('uom.uom', string='Matched UoM')
    quantity = fields.Float(string='Quantity', digits='Product Unit', readonly=True)
    price_unit = fields.Float(string='Unit Price', digits='Product Price', readonly=True)
    tax_rate_label = fields.Char(string='Tax Rate Label', readonly=True)
    tax_amount = fields.Monetary(string='Tax Amount', currency_field='currency_id', readonly=True)
    price_subtotal = fields.Monetary(string='Subtotal', currency_field='currency_id', readonly=True)
    currency_id = fields.Many2one(
        related='einvoice_id.currency_id',
        store=True,
        readonly=True,
    )
    purchase_line_id = fields.Many2one(
        'purchase.order.line',
        string='Matched PO Line',
        copy=False,
    )
    match_state = fields.Selection(
        [
            ('unmatched', 'Unmatched'),
            ('matched', 'Matched'),
            ('mismatch', 'Mismatch'),
        ],
        string='Match State',
        default='unmatched',
        readonly=True,
    )
    price_variance = fields.Float(
        string='Price Variance',
        digits='Product Price',
        readonly=True,
    )
