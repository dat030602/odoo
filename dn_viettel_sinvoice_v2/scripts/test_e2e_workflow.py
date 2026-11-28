#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive End-to-End & Volume Test Script (100+ records) for dn_viettel_sinvoice_v2 on 'odoo19'.
Spins up a local mock Viettel S-Invoice HTTP server and tests:
  1. Setup Config & Type
  2. 1-Click Draft -> Post Auto-Issue
  3. Post First -> 1-Click Draft -> 1-Click Official Issue
  4. Credit Note / Refund (out_refund) linked to original invoice
  5. Multi-line Invoice (Discount, Section, Note)
  6. Partner Onchange & Address Fallback (contact_address_complete)
  7. Preview Draft PDF & Download XML (ZIP)
  8. Batch Volume Test: 100+ invoices created & issued
  9. Cron Queue Cleanup
"""
import base64
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ODOO_ROOT = '/opt/odoo19'
if ODOO_ROOT not in sys.path:
    sys.path.insert(0, ODOO_ROOT)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.tools import config

DUMMY_PDF_B64 = base64.b64encode(b'%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF').decode('ascii')
DUMMY_ZIP_B64 = base64.b64encode(b'PK\x03\x04mock_xml_zip_content').decode('ascii')

_COUNTER_LOCK = threading.Lock()
_INVOICE_SEQ = 0


def _next_invoice_no():
    global _INVOICE_SEQ
    with _COUNTER_LOCK:
        _INVOICE_SEQ += 1
        return f"C26TLL-{_INVOICE_SEQ:06d}", f"TX_ODOO19_{_INVOICE_SEQ:06d}", f"RES_ODOO19_{_INVOICE_SEQ:06d}"


class MockViettelHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Quiet during 100+ batch to keep output readable
        pass

    def _send_json(self, payload, status=200):
        body = json.dumps(payload).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        _ = self.rfile.read(length) if length else b''

        if '/auth/login' in self.path:
            self._send_json({
                'access_token': 'mock_viettel_token_odoo19',
                'token_type': 'bearer',
                'expires_in': 3600,
            })
        elif 'createOrUpdateInvoiceDraft' in self.path:
            self._send_json({'errorCode': None, 'description': None, 'result': None})
        elif 'createInvoiceDraftPreview' in self.path:
            self._send_json({'errorCode': None, 'fileToBytes': DUMMY_PDF_B64})
        elif 'createInvoice' in self.path:
            inv_no, tx_id, res_code = _next_invoice_no()
            self._send_json({
                'errorCode': None,
                'description': None,
                'result': {
                    'supplierTaxCode': '0100109106',
                    'invoiceNo': inv_no,
                    'transactionID': tx_id,
                    'reservationCode': res_code,
                },
            })
        elif 'getInvoiceRepresentationFile' in self.path:
            self._send_json({
                'errorCode': None,
                'fileName': 'invoice.pdf',
                'fileToBytes': DUMMY_PDF_B64,
            })
        elif 'getInvoiceFile' in self.path:
            self._send_json({'errorCode': None, 'fileToBytes': DUMMY_ZIP_B64})
        elif 'searchInvoiceByTransactionUuid' in self.path or 'getInvoices' in self.path:
            self._send_json({
                'errorCode': None,
                'result': [{
                    'invoiceNo': 'C26TLL-000001',
                    'supplierTaxCode': '0100109106',
                    'transactionID': 'TX_ODOO19_000001',
                    'reservationCode': 'RES_ODOO19_000001',
                    'total': 1100000,
                    'totalBeforeTax': 1000000,
                    'taxAmount': 100000,
                }],
            })
        else:
            self._send_json({'errorCode': None, 'result': {}})


def start_mock_server():
    server = ThreadingHTTPServer(('127.0.0.1', 0), MockViettelHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def run_e2e(batch_count=100):
    t0 = time.time()
    server, port = start_mock_server()
    mock_domain = f"http://127.0.0.1:{port}"
    print(f"Started Mock Viettel API Server at {mock_domain}")

    conf_path = '/opt/odoo19/odoo.conf'
    if not os.path.exists(conf_path):
        conf_path = '/opt/odoo19/debian/odoo.conf'

    config.parse_config(['-c', conf_path, '-d', 'odoo19'])
    registry = odoo.modules.registry.Registry('odoo19')

    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})

        # 1. Setup Type & Config
        vsi_type = env['viettel.sinvoice.type'].search([('code', '=', '01GTKT')], limit=1)
        if not vsi_type:
            vsi_type = env['viettel.sinvoice.type'].create({
                'name': 'Value Added Tax Invoice (01GTKT)',
                'code': '01GTKT',
                'odoo_code': '01GTKT',
            })

        vsi_config = env['viettel.sinvoice.config'].search([('vsi_tin', '=', '0100109106')], limit=1)
        vals_config = {
            'vsi_domain': mock_domain,
            'vsi_tin': '0100109106',
            'vsi_username': '0100109106-509',
            'vsi_password': '123456a@A',
            'vsi_template': '1/001',
            'vsi_series': 'C26TLL',
            'vsi_type': vsi_type.id,
            'vsi_access_token': 'mock_viettel_token_odoo19',
        }
        if vsi_config:
            vsi_config.write(vals_config)
        else:
            vsi_config = env['viettel.sinvoice.config'].create(vals_config)

        # 2. Setup Partners & Product
        partner_std = env['res.partner'].search([('vat', '=', '0312345678')], limit=1)
        if not partner_std:
            partner_std = env['res.partner'].create({
                'name': 'Cong Ty TNHH Demo Viettel E2E',
                'vat': '0312345678',
                'street': '123 Nguyen Hue, District 1',
                'email': 'demo@example.com',
                'phone': '0909123456',
            })

        partner_custom = env['res.partner'].search([('vat', '=', '0399999999')], limit=1)
        if not partner_custom:
            partner_custom = env['res.partner'].create({
                'name': 'Cong Ty Custom VAT Name',
                'name_vat': 'CONG TY TNHH CUSTOM VAT',
                'address_invoice_vat': '999 Le Loi, District 1, HCMC',
                'vat': '0399999999',
                'street': '111 Old Street',
            })

        product = env['product.product'].search([('default_code', '=', 'VSI_TEST_01')], limit=1)
        if not product:
            product = env['product.product'].create({
                'name': 'Software Implementation Service',
                'default_code': 'VSI_TEST_01',
                'type': 'service',
                'list_price': 1000000.0,
            })

        print("\n[CASE 1] 1-Click Draft -> Post Auto-Issue")
        m1 = env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': partner_std.id,
            'partner_vat_id': partner_std.id,
            'invoice_line_ids': [(0, 0, {'product_id': product.id, 'quantity': 1.0, 'price_unit': 1000000.0})],
        })
        m1.create_data_sinvoice()
        m1.sinvoice_ids[0].config_id = vsi_config.id
        m1.action_create_sinvoice_draft()
        assert m1.sinvoice_state == 'draft' and m1.auto_issue_on_post is True
        m1.action_post()
        assert m1.state == 'posted' and m1.sinvoice_state == 'created' and m1.vat_sinvoice_number
        print(f"  PASS: move={m1.id}, invNo={m1.vat_sinvoice_number}")

        print("\n[CASE 2] Post First -> 1-Click Draft -> 1-Click Official Issue")
        m2 = env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': partner_custom.id,
            'partner_vat_id': partner_custom.id,
            'invoice_line_ids': [(0, 0, {'product_id': product.id, 'quantity': 2.0, 'price_unit': 500000.0})],
        })
        m2.action_post()
        m2.create_data_sinvoice()
        m2.sinvoice_ids[0].config_id = vsi_config.id
        m2.action_create_sinvoice_draft()
        assert m2.sinvoice_state == 'draft'
        m2.action_create_sinvoice_official()
        assert m2.sinvoice_state == 'created' and m2.vat_sinvoice_number
        print(f"  PASS: move={m2.id}, invNo={m2.vat_sinvoice_number}")

        print("\n[CASE 3] Credit Note / Refund (out_refund) linked to original invoice")
        m_refund = env['account.move'].create({
            'move_type': 'out_refund',
            'reversed_entry_id': m1.id,
            'partner_id': partner_std.id,
            'partner_vat_id': partner_std.id,
            'invoice_line_ids': [(0, 0, {'product_id': product.id, 'quantity': 1.0, 'price_unit': 200000.0})],
        })
        m_refund._compute_origin_sinvoice_ids()
        assert m_refund.origin_sinvoice_count >= 1, "Refund must detect original issued sinvoice"
        m_refund.action_post()
        m_refund.create_data_sinvoice()
        m_refund.sinvoice_ids[0].config_id = vsi_config.id
        m_refund.action_create_sinvoice_official()
        assert m_refund.sinvoice_state == 'created'
        print(f"  PASS: refund={m_refund.id}, origin_count={m_refund.origin_sinvoice_count}, invNo={m_refund.vat_sinvoice_number}")

        print("\n[CASE 4] Multi-line Invoice (Discount, Section, Note)")
        m4 = env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': partner_std.id,
            'partner_vat_id': partner_std.id,
            'invoice_line_ids': [
                (0, 0, {'display_type': 'line_section', 'name': 'Services Section'}),
                (0, 0, {'product_id': product.id, 'quantity': 3.0, 'price_unit': 500000.0, 'discount': 10.0}),
                (0, 0, {'display_type': 'line_note', 'name': 'Note: Thank you for your business'}),
            ],
        })
        m4.action_post()
        m4.create_data_sinvoice()
        m4.sinvoice_ids[0].config_id = vsi_config.id
        m4.action_create_sinvoice_official()
        assert m4.sinvoice_state == 'created'
        print(f"  PASS: multi-line move={m4.id}, invNo={m4.vat_sinvoice_number}")

        print("\n[CASE 5] Partner Onchange & Address Fallback (contact_address_complete)")
        sinv_test = env['viettel.sinvoice'].new({'partner_vat_id': partner_std.id})
        sinv_test.change_id_partner_vat()
        assert sinv_test.partner_vat == '0312345678'
        assert '123 Nguyen Hue' in (sinv_test.partner_vat_address or '')
        print(f"  PASS: address='{sinv_test.partner_vat_address.strip()}'")

        print("\n[CASE 6] Preview Draft PDF & Download XML (ZIP)")
        res_preview = m1.sinvoice_ids[0].action_get_preview_pdf()
        assert res_preview and res_preview.get('type') == 'ir.actions.act_url'
        line1 = m1.sinvoice_ids[0].sinvoice_line_ids.filtered(lambda l: l.state == 'created')[:1]
        res_xml = line1.action_download_invoice_xml_file()
        assert res_xml and res_xml.get('type') == 'ir.actions.act_url'
        print("  PASS: Preview PDF & Download XML actions returned successfully")

        print(f"\n[CASE 7] Batch Volume Test: Creating & Issuing {batch_count} invoices...")
        batch_vals = [{
            'move_type': 'out_invoice',
            'partner_id': partner_std.id,
            'partner_vat_id': partner_std.id,
            'invoice_line_ids': [(0, 0, {'product_id': product.id, 'quantity': 1.0, 'price_unit': 100000.0 + i})],
        } for i in range(batch_count)]
        batch_moves = env['account.move'].create(batch_vals)
        batch_moves.action_post()
        for mv in batch_moves:
            mv.create_data_sinvoice()
            mv.sinvoice_ids[0].config_id = vsi_config.id
            mv.action_create_sinvoice_official()
        issued_count = len(batch_moves.filtered(lambda m: m.sinvoice_state == 'created'))
        assert issued_count == batch_count, f"Expected {batch_count}, got {issued_count}"
        print(f"  PASS: {issued_count}/{batch_count} invoices created, posted & issued!")

        print("\n[CASE 8] Cron Queue Cleanup")
        env['viettel.sinvoice.queue']._cron_delete_sinvoice_queue()
        print("  PASS: _cron_delete_sinvoice_queue() executed cleanly")

        cr.commit()
        elapsed = time.time() - t0
        print(f"\nALL 8 SCENARIOS (104+ INVOICES) PASSED IN {elapsed:.2f}s AND COMMITTED TO 'odoo19'!")

    server.shutdown()


if __name__ == '__main__':
    run_e2e(batch_count=100)
