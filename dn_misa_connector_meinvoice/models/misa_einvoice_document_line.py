# -*- coding: utf-8 -*-
from odoo import api, fields, models


class MisaEinvoiceDocumentLine(models.Model):
    _name = 'misa.einvoice.document.line'
    _description = 'MISA e-Invoice Detail Line (OriginalInvoiceDetail)'
    _order = 'line_number asc, id asc'

    document_id = fields.Many2one(
        'misa.einvoice.document',
        string='e-Invoice Document',
        required=True,
        ondelete='cascade',
        index=True
    )
    line_number = fields.Integer(string='STT', default=1)
    sort_order = fields.Integer(string='Sort Order', default=1)

    item_type = fields.Selection([
        ('1', 'Standard Goods / Service (Hang hoa/dich vu)'),
        ('2', 'Promotional Item (Khuyen mai)'),
        ('3', 'Commercial Discount (Chiet khau thuong mai)'),
        ('4', 'Note / Description (Ghi chu/dien giai)'),
        ('5', 'Vehicle / Transportation (Van tai/kinh doanh xe)'),
    ], string='Item Type', required=True, default='1')

    item_code = fields.Char(string='Item Code')
    item_name = fields.Char(string='Item Name', required=True)
    unit_name = fields.Char(string='Unit of Measure')
    quantity = fields.Float(string='Quantity', digits='Product Unit of Measure', default=1.0)
    unit_price = fields.Float(string='Unit Price', digits='Product Price', default=0.0)

    amount_oc = fields.Monetary(string='Amount', currency_field='currency_id', compute='_compute_line_amounts', store=True, readonly=False, help='Amount in Original Currency')
    amount = fields.Monetary(string='Amount (CC)', currency_field='company_currency_id', compute='_compute_line_amounts', store=True, readonly=False, help='Amount in Company Currency')

    discount_rate = fields.Float(string='Discount Rate', digits='Discount', default=0.0, help='Discount percentage (0-100)')
    discount_amount_oc = fields.Monetary(string='Discount Amount', currency_field='currency_id', compute='_compute_line_amounts', store=True, readonly=False, help='Discount Amount in Original Currency')
    discount_amount = fields.Monetary(string='Discount Amount (CC)', currency_field='company_currency_id', compute='_compute_line_amounts', store=True, readonly=False, help='Discount Amount in Company Currency')

    amount_without_vat_oc = fields.Monetary(string='Amount Before VAT', currency_field='currency_id', compute='_compute_line_amounts', store=True, readonly=False, help='Subtotal before VAT in Original Currency')
    amount_without_vat = fields.Monetary(string='Amount Before VAT (CC)', currency_field='company_currency_id', compute='_compute_line_amounts', store=True, readonly=False, help='Subtotal before VAT in Company Currency')

    vat_rate_name = fields.Char(string='VAT Rate', default='10%', help='VAT rate name according to MISA standard (e.g. 0%, 5%, 8%, 10%, KCT, KHONGTHUE)')
    vat_amount_oc = fields.Monetary(string='VAT Amount', currency_field='currency_id', compute='_compute_line_amounts', store=True, readonly=False, help='VAT Amount in Original Currency')
    vat_amount = fields.Monetary(string='VAT Amount (CC)', currency_field='company_currency_id', compute='_compute_line_amounts', store=True, readonly=False, help='VAT Amount in Company Currency')

    # Automobile / Vehicle Tracking (ItemType = 5)
    chassis_number = fields.Char(string='Chassis Number')
    engine_number = fields.Char(string='Engine Number')
    license_plate = fields.Char(string='License Plate')

    # Lot & Expiry tracking
    lot_no = fields.Char(string='Lot Number')
    expiry_date = fields.Date(string='Expiry Date')

    currency_id = fields.Many2one(related='document_id.currency_id', string='Currency', readonly=True)
    company_currency_id = fields.Many2one(related='document_id.company_id.currency_id', string='Company Currency', readonly=True)

    @api.depends('quantity', 'unit_price', 'discount_rate', 'vat_rate_name', 'document_id.exchange_rate', 'document_id.currency_id')
    def _compute_line_amounts(self):
        for line in self:
            cur = line.currency_id or line.env.company.currency_id
            comp_cur = line.company_currency_id or line.env.company.currency_id
            rate = line.document_id.exchange_rate or 1.0

            # Calculate amount_oc
            raw_amount_oc = line.quantity * line.unit_price
            line.amount_oc = cur.round(raw_amount_oc)
            line.amount = comp_cur.round(line.amount_oc * rate)

            # Discount
            if line.discount_rate:
                raw_disc_oc = line.amount_oc * (line.discount_rate / 100.0)
                line.discount_amount_oc = cur.round(raw_disc_oc)
                line.discount_amount = comp_cur.round(line.discount_amount_oc * rate)
            else:
                line.discount_amount_oc = 0.0
                line.discount_amount = 0.0

            # Amount without VAT
            line.amount_without_vat_oc = line.amount_oc - line.discount_amount_oc
            line.amount_without_vat = comp_cur.round(line.amount_without_vat_oc * rate)

            # VAT rate parsing
            vat_pct = 0.0
            if line.vat_rate_name:
                cleaned = line.vat_rate_name.replace('%', '').strip()
                try:
                    vat_pct = float(cleaned)
                except ValueError:
                    vat_pct = 0.0

            raw_vat_oc = line.amount_without_vat_oc * (vat_pct / 100.0)
            line.vat_amount_oc = cur.round(raw_vat_oc)
            line.vat_amount = comp_cur.round(line.vat_amount_oc * rate)
