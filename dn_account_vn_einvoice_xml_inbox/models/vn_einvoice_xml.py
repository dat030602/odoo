import base64
from datetime import datetime, time, timezone
import logging

from cryptography import x509
from lxml import etree

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

try:
    from signxml import XMLVerifier
    HAS_SIGNXML = True
except ImportError:
    HAS_SIGNXML = False


class VnEinvoiceXml(models.Model):
    _name = 'vn.einvoice.xml'
    _description = 'Vietnamese E-Invoice XML'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'invoice_date desc, id desc'

    name = fields.Char(
        string='Reference',
        compute='_compute_name',
        store=True,
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('parsed', 'Parsed'),
            ('matched', 'Matched'),
            ('billed', 'Billed'),
            ('error', 'Error'),
        ],
        string='State',
        default='draft',
        required=True,
        tracking=True,
    )
    xml_file = fields.Binary(string='XML File', attachment=True)
    xml_filename = fields.Char(string='XML Filename')

    seller_tax_code = fields.Char(string='Seller Tax Code', index=True, tracking=True, readonly=True)
    seller_name = fields.Char(string='Seller Name', readonly=True)
    invoice_series = fields.Char(string='Invoice Series', index=True, readonly=True)
    invoice_number = fields.Char(string='Invoice Number', index=True, readonly=True)
    invoice_date = fields.Date(string='Invoice Date', index=True, readonly=True)

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        required=True,
        default=lambda self: self.env.company.currency_id,
        readonly=True,
    )
    amount_untaxed = fields.Monetary(string='Untaxed Amount', currency_field='currency_id', readonly=True)
    amount_tax = fields.Monetary(string='Tax Amount', currency_field='currency_id', readonly=True)
    amount_total = fields.Monetary(string='Total Amount', currency_field='currency_id', readonly=True)

    partner_id = fields.Many2one('res.partner', string='Vendor', tracking=True)
    move_id = fields.Many2one('account.move', string='Vendor Bill', copy=False, readonly=True)

    signature_valid = fields.Boolean(string='Signature Valid', readonly=True)
    signature_info = fields.Text(string='Signature Info', readonly=True)

    match_status = fields.Selection(
        [
            ('unmatched', 'Unmatched'),
            ('partial', 'Partial Match'),
            ('matched', 'Matched'),
            ('mismatch', 'Mismatch'),
        ],
        string='3-Way Match Status',
        default='unmatched',
        readonly=True,
        tracking=True,
    )
    line_ids = fields.One2many(
        'vn.einvoice.xml.line',
        'einvoice_id',
        string='Invoice Lines',
    )

    _unique_vn_einvoice = models.Constraint(
        'UNIQUE(company_id, seller_tax_code, invoice_series, invoice_number)',
        'Duplicate Vietnamese E-Invoice!',
    )

    @api.depends('invoice_series', 'invoice_number', 'seller_tax_code')
    def _compute_name(self):
        for rec in self:
            if rec.invoice_series or rec.invoice_number:
                series = rec.invoice_series or ''
                number = rec.invoice_number or ''
                rec.name = f"{series}-{number}".strip('-')
            else:
                rec.name = rec.xml_filename or _('New VN E-Invoice')

    def action_create_vendor(self):
        """Find existing vendor by tax code (MST) or create a new vendor."""
        for rec in self:
            if rec.partner_id:
                continue
            tax_code = (rec.seller_tax_code or '').strip()
            seller_name = (rec.seller_name or '').strip()
            if not tax_code and not seller_name:
                raise UserError(_('Seller Tax Code or Seller Name is required to create a vendor.'))
            partner = False
            if tax_code:
                partner = self.env['res.partner'].search([
                    ('vat', '=', tax_code),
                    '|', ('company_id', '=', False), ('company_id', '=', rec.company_id.id),
                ], limit=1)
            if not partner:
                partner = self.env['res.partner'].create({
                    'name': seller_name or tax_code,
                    'vat': tax_code or False,
                    'is_company': True,
                    'supplier_rank': 1,
                })
            rec.partner_id = partner

    def _get_xml_text(self, node, xpath_expr, default=''):
        if node is None:
            return default
        res = node.xpath(xpath_expr)
        if not res:
            return default
        val = res[0]
        if isinstance(val, str):
            return val.strip()
        return (val.text or '').strip()

    def _get_xml_float(self, node, xpath_expr, default=0.0):
        txt = self._get_xml_text(node, xpath_expr, '')
        if not txt:
            return default
        try:
            return float(txt.replace(',', ''))
        except ValueError:
            return default

    def _validate_signature(self, xml_root):
        """Validate X.509 certificate and XMLDSig structure (with signxml fallback)."""
        self.ensure_one()
        sig_nodes = xml_root.xpath('//*[local-name()="Signature"]')
        if not sig_nodes:
            self.signature_valid = False
            self.signature_info = _('No <Signature> element found in XML.')
            return False

        sig_node = sig_nodes[0]
        signed_info = sig_node.xpath('.//*[local-name()="SignedInfo"]')
        sig_value = sig_node.xpath('.//*[local-name()="SignatureValue"]')
        cert_nodes = sig_node.xpath('.//*[local-name()="X509Certificate"]')

        if not cert_nodes or not (cert_nodes[0].text or '').strip():
            self.signature_valid = False
            self.signature_info = _('Missing <X509Certificate> in <Signature>.')
            return False

        cert_b64 = ''.join((cert_nodes[0].text or '').split())
        try:
            cert_der = base64.b64decode(cert_b64)
            cert = x509.load_der_x509_certificate(cert_der)
        except Exception as exc:
            self.signature_valid = False
            self.signature_info = _('Failed to parse X.509 certificate: %s', exc)
            return False

        check_dt = (
            datetime.combine(self.invoice_date, time(12, 0), tzinfo=timezone.utc)
            if self.invoice_date
            else datetime.now(timezone.utc)
        )
        cert_in_validity = cert.not_valid_before_utc <= check_dt <= cert.not_valid_after_utc

        subject_cn = cert.subject.rfc4514_string()
        issuer_cn = cert.issuer.rfc4514_string()
        info_lines = [
            f"Subject: {subject_cn}",
            f"Issuer: {issuer_cn}",
            f"Valid: {cert.not_valid_before_utc.date()} to {cert.not_valid_after_utc.date()}",
        ]

        if not cert_in_validity:
            info_lines.append(_('Certificate is expired or not yet valid for invoice date.'))
            self.signature_valid = False
            self.signature_info = '\n'.join(info_lines)
            return False

        if HAS_SIGNXML:
            try:
                XMLVerifier().verify(xml_root, x509_cert=cert)
                info_lines.append(_('XMLDSig cryptographic verification passed (signxml).'))
                self.signature_valid = True
                self.signature_info = '\n'.join(info_lines)
                return True
            except Exception as exc:
                info_lines.append(_('XMLDSig verification failed: %s', exc))
                self.signature_valid = False
                self.signature_info = '\n'.join(info_lines)
                return False

        # Graceful fallback when signxml is not installed
        has_structure = bool(signed_info and sig_value and (sig_value[0].text or '').strip())
        if has_structure:
            info_lines.append(
                _('signxml not installed; X.509 validity and XMLDSig structure verified (fallback).')
            )
            self.signature_valid = True
        else:
            info_lines.append(
                _('signxml not installed; missing <SignedInfo> or <SignatureValue>.')
            )
            self.signature_valid = False
        self.signature_info = '\n'.join(info_lines)
        return self.signature_valid

    def action_parse_xml(self):
        for rec in self:
            if not rec.xml_file:
                raise UserError(_('Please upload an XML file first.'))
            try:
                raw_xml = base64.b64decode(rec.xml_file)
                xml_root = etree.fromstring(raw_xml)
            except Exception as exc:
                rec.state = 'error'
                raise UserError(_('Invalid XML file: %s', exc)) from exc

            dlhdon = xml_root.xpath('//*[local-name()="DLHDon"]')
            root_node = dlhdon[0] if dlhdon else xml_root

            ttchung = root_node.xpath('./*[local-name()="TTChung"]')
            tt_node = ttchung[0] if ttchung else root_node

            series = rec._get_xml_text(tt_node, './/*[local-name()="KHHDon"]')
            number = rec._get_xml_text(tt_node, './/*[local-name()="SHDon"]')
            date_str = rec._get_xml_text(tt_node, './/*[local-name()="NLap"]')
            currency_code = rec._get_xml_text(tt_node, './/*[local-name()="DVTTe"]', 'VND')

            nban = root_node.xpath('.//*[local-name()="NBan"]')
            nban_node = nban[0] if nban else None
            seller_tax = rec._get_xml_text(nban_node, './/*[local-name()="MST"]')
            seller_name = rec._get_xml_text(nban_node, './/*[local-name()="Ten"]')

            ttoan = root_node.xpath('.//*[local-name()="TToan"]')
            tt_amt_node = ttoan[0] if ttoan else None
            amount_untaxed = rec._get_xml_float(tt_amt_node, './/*[local-name()="TgTCThue"]')
            amount_tax = rec._get_xml_float(tt_amt_node, './/*[local-name()="TgTThue"]')
            amount_total = rec._get_xml_float(tt_amt_node, './/*[local-name()="TgTTTBSo"]')

            currency = self.env['res.currency'].search([('name', '=', currency_code)], limit=1)
            partner = False
            if seller_tax:
                partner = self.env['res.partner'].search([('vat', '=', seller_tax)], limit=1)
            if not partner and seller_name:
                partner = self.env['res.partner'].search([('name', 'ilike', seller_name)], limit=1)

            vals = {
                'invoice_series': series,
                'invoice_number': number,
                'seller_tax_code': seller_tax,
                'seller_name': seller_name,
                'amount_untaxed': amount_untaxed,
                'amount_tax': amount_tax,
                'amount_total': amount_total,
                'partner_id': partner.id if partner else False,
                'currency_id': currency.id if currency else rec.currency_id.id,
            }
            if date_str:
                try:
                    vals['invoice_date'] = fields.Date.to_date(date_str[:10])
                except Exception:
                    pass

            rec.write(vals)
            rec._validate_signature(xml_root)

            # Parse lines
            rec.line_ids.unlink()
            line_vals_list = []
            hh_nodes = root_node.xpath('.//*[local-name()="HHDVu"]')
            for idx, hh in enumerate(hh_nodes, start=1):
                prod_name = rec._get_xml_text(hh, './/*[local-name()="THHDVu"]', f'Line {idx}')
                uom_name = rec._get_xml_text(hh, './/*[local-name()="DVTinh"]')
                qty = rec._get_xml_float(hh, './/*[local-name()="SLuong"]', 0.0)
                price_unit = rec._get_xml_float(hh, './/*[local-name()="DGia"]', 0.0)
                subtotal = rec._get_xml_float(hh, './/*[local-name()="ThTien"]', 0.0)
                tax_label = rec._get_xml_text(hh, './/*[local-name()="TSuat"]')
                tax_amt = rec._get_xml_float(hh, './/*[local-name()="TThue"]', 0.0)

                product = self.env['product.product'].search(
                    ['|', ('name', '=', prod_name), ('default_code', '=', prod_name)],
                    limit=1,
                )
                uom = (
                    self.env['uom.uom'].search([('name', 'ilike', uom_name)], limit=1)
                    if uom_name
                    else self.env['uom.uom']
                )

                line_vals_list.append({
                    'einvoice_id': rec.id,
                    'sequence': idx * 10,
                    'product_name': prod_name,
                    'product_id': product.id if product else False,
                    'uom_name': uom_name,
                    'uom_id': uom.id if uom else (product.uom_id.id if product else False),
                    'quantity': qty,
                    'price_unit': price_unit,
                    'tax_rate_label': tax_label,
                    'tax_amount': tax_amt,
                    'price_subtotal': subtotal,
                })
            if line_vals_list:
                self.env['vn.einvoice.xml.line'].create(line_vals_list)
            rec.state = 'parsed'
        return True

    def action_match_po(self):
        for rec in self:
            if not rec.partner_id:
                raise UserError(_('Please select a Vendor before matching Purchase Orders.'))

            open_pols = self.env['purchase.order.line'].search([
                ('partner_id', '=', rec.partner_id.id),
                ('order_id.state', 'in', ['purchase', 'done']),
                ('qty_to_invoice', '>', 0),
                ('company_id', '=', rec.company_id.id),
            ], order='order_id asc, sequence asc, id asc')

            remaining_qty_by_pol = {pol.id: pol.qty_to_invoice for pol in open_pols}

            matched_count = 0
            mismatch_count = 0
            for line in rec.line_ids:
                chosen_pol = False
                for pol in open_pols:
                    if remaining_qty_by_pol.get(pol.id, 0.0) <= 0:
                        continue
                    if line.product_id and pol.product_id != line.product_id:
                        continue
                    chosen_pol = pol
                    break

                if not chosen_pol:
                    line.write({
                        'purchase_line_id': False,
                        'match_state': 'unmatched',
                        'price_variance': 0.0,
                    })
                    continue

                # Deduct matched quantity (converted to PO line UoM) from remaining qty_to_invoice
                alloc_qty = abs(line.quantity)
                alloc_qty_po_uom = alloc_qty
                if line.uom_id and chosen_pol.product_uom_id and line.uom_id != chosen_pol.product_uom_id:
                    alloc_qty_po_uom = line.uom_id._compute_quantity(
                        alloc_qty, chosen_pol.product_uom_id
                    )
                remaining_qty_by_pol[chosen_pol.id] = max(
                    0.0, remaining_qty_by_pol[chosen_pol.id] - alloc_qty_po_uom
                )

                # UoM price conversion
                po_price = chosen_pol.price_unit
                if line.uom_id and chosen_pol.product_uom_id and chosen_pol.product_uom_id != line.uom_id:
                    po_price = chosen_pol.product_uom_id._compute_price(
                        chosen_pol.price_unit, line.uom_id
                    )

                price_variance = line.price_unit - po_price

                # Check 3-way receipt quantity via StockMove
                done_moves = chosen_pol.move_ids.filtered(lambda m: m.state == 'done')
                received_qty = sum(done_moves.mapped('quantity'))
                if abs(price_variance) > 0.01 or (done_moves and received_qty < alloc_qty_po_uom):
                    line_state = 'mismatch'
                    mismatch_count += 1
                else:
                    line_state = 'matched'
                    matched_count += 1

                line.write({
                    'purchase_line_id': chosen_pol.id,
                    'match_state': line_state,
                    'price_variance': price_variance,
                })

            total_lines = len(rec.line_ids)
            if total_lines == 0 or matched_count == 0 and mismatch_count == 0:
                rec.match_status = 'unmatched'
            elif mismatch_count > 0:
                rec.match_status = 'mismatch'
            elif matched_count == total_lines:
                rec.match_status = 'matched'
            else:
                rec.match_status = 'partial'

            if rec.state == 'parsed':
                rec.state = 'matched'
        return True

    def _find_purchase_tax(self, tax_label):
        self.ensure_one()
        if not tax_label:
            return self.env['account.tax']
        label_upper = tax_label.strip().upper()
        if label_upper in ('KCT', 'KKKNT'):
            # Non-taxable / no declaration: search 0% or exempt purchase tax if configured
            tax = self.env['account.tax'].search([
                ('type_tax_use', '=', 'purchase'),
                ('company_id', '=', self.company_id.id),
                ('amount', '=', 0.0),
                '|', ('name', 'ilike', label_upper), ('description', 'ilike', label_upper),
            ], limit=1)
            return tax

        # Numeric percentage like '10%', '8%', '5%', '0%'
        clean_num = label_upper.rstrip('%').strip()
        try:
            rate = float(clean_num)
        except ValueError:
            return self.env['account.tax']

        return self.env['account.tax'].search([
            ('type_tax_use', '=', 'purchase'),
            ('company_id', '=', self.company_id.id),
            ('amount', '=', rate),
        ], limit=1)

    def action_create_bill(self):
        for rec in self:
            if rec.move_id:
                raise UserError(_('A Vendor Bill already exists for this E-Invoice.'))
            if not rec.partner_id:
                raise UserError(_('Please select a Vendor before creating a Vendor Bill.'))

            net_total = rec.amount_total or sum(rec.line_ids.mapped('price_subtotal'))
            move_type = 'in_refund' if net_total < 0 else 'in_invoice'
            sign = -1.0 if move_type == 'in_refund' else 1.0

            invoice_lines = []
            for line in rec.line_ids:
                tax = rec._find_purchase_tax(line.tax_rate_label)
                qty = line.quantity * sign
                line_vals = {
                    'name': line.product_name,
                    'product_id': line.product_id.id if line.product_id else False,
                    'product_uom_id': line.uom_id.id if line.uom_id else False,
                    'quantity': qty,
                    'price_unit': line.price_unit,
                    'tax_ids': [(6, 0, tax.ids)] if tax else [(5, 0, 0)],
                }
                if line.purchase_line_id:
                    line_vals['purchase_line_id'] = line.purchase_line_id.id
                invoice_lines.append((0, 0, line_vals))

            move = self.env['account.move'].create({
                'move_type': move_type,
                'partner_id': rec.partner_id.id,
                'company_id': rec.company_id.id,
                'currency_id': rec.currency_id.id,
                'invoice_date': rec.invoice_date or fields.Date.context_today(rec),
                'ref': rec.name,
                'vn_einvoice_xml_id': rec.id,
                'invoice_line_ids': invoice_lines,
            })
            rec.write({
                'move_id': move.id,
                'state': 'billed',
            })
        return True
