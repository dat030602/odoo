import base64
from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from psycopg2 import IntegrityError

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestVnEinvoiceXml(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({
            'name': 'VN Test Vendor',
            'vat': '0101234567',
        })
        cls.uom_unit = cls.env.ref('uom.product_uom_unit')
        cls.uom_pack10 = cls.env['uom.uom'].create({
            'name': 'Pack of 10',
            'relative_uom_id': cls.uom_unit.id,
            'relative_factor': 10.0,
        })
        cls.product = cls.env['product.product'].create({
            'name': 'Test Widget',
            'type': 'consu',
            'is_storable': True,
            'uom_id': cls.uom_unit.id,
            'purchase_method': 'purchase',
        })
        cls.tax_kct = cls.env['account.tax'].create({
            'name': 'KCT Purchase',
            'description': 'KCT',
            'type_tax_use': 'purchase',
            'amount_type': 'percent',
            'amount': 0.0,
        })
        cls.tax_10 = cls.env['account.tax'].create({
            'name': 'VAT 10% Purchase',
            'type_tax_use': 'purchase',
            'amount_type': 'percent',
            'amount': 10.0,
        })

    def _generate_self_signed_cert_b64(self, days_offset_start=-10, days_offset_end=365):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, 'VN Test Vendor CA'),
        ])
        now = datetime.now(timezone.utc)
        cert = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(issuer)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now + timedelta(days=days_offset_start))
            .not_valid_after(now + timedelta(days=days_offset_end))
            .sign(key, hashes.SHA256())
        )
        return base64.b64encode(cert.public_bytes(serialization.Encoding.DER)).decode('ascii')

    def _build_xml(self, series='1C26TAA', number='0000001', cert_b64=None, lines_xml=''):
        sig_block = ''
        if cert_b64:
            sig_block = f"""
            <Signature xmlns="http://www.w3.org/2000/09/xmldsig#">
                <SignedInfo><CanonicalizationMethod Algorithm="http://www.w3.org/TR/2001/REC-xml-c14n-20010315"/></SignedInfo>
                <SignatureValue>DUMMY_SIG_VALUE</SignatureValue>
                <KeyInfo><X509Data><X509Certificate>{cert_b64}</X509Certificate></X509Data></KeyInfo>
            </Signature>
            """
        xml_str = f"""<?xml version="1.0" encoding="UTF-8"?>
        <HDon>
            <DLHDon>
                <TTChung>
                    <KHHDon>{series}</KHHDon>
                    <SHDon>{number}</SHDon>
                    <NLap>2026-11-27</NLap>
                    <DVTTe>VND</DVTTe>
                </TTChung>
                <NDHDon>
                    <NBan>
                        <Ten>VN Test Vendor</Ten>
                        <MST>0101234567</MST>
                    </NBan>
                    <DSHHDVu>
                        {lines_xml}
                    </DSHHDVu>
                    <TToan>
                        <TgTCThue>1000</TgTCThue>
                        <TgTThue>100</TgTThue>
                        <TgTTTBSo>1100</TgTTTBSo>
                    </TToan>
                </NDHDon>
            </DLHDon>
            {sig_block}
        </HDon>
        """
        return base64.b64encode(xml_str.encode('utf-8'))

    def test_01_parse_xml_and_duplicate_constraint(self):
        cert_b64 = self._generate_self_signed_cert_b64()
        lines_xml = """
        <HHDVu>
            <THHDVu>Test Widget</THHDVu>
            <DVTinh>Units</DVTinh>
            <SLuong>5</SLuong>
            <DGia>200</DGia>
            <ThTien>1000</ThTien>
            <TSuat>10%</TSuat>
            <TThue>100</TThue>
        </HHDVu>
        """
        xml_b64 = self._build_xml(series='1C26TAA', number='0000101', cert_b64=cert_b64, lines_xml=lines_xml)
        inv = self.env['vn.einvoice.xml'].create({
            'xml_file': xml_b64,
            'xml_filename': 'inv101.xml',
        })
        inv.action_parse_xml()
        self.assertEqual(inv.state, 'parsed')
        self.assertEqual(inv.partner_id, self.partner)
        self.assertTrue(inv.signature_valid)
        self.assertEqual(len(inv.line_ids), 1)

        # Duplicate constraint
        inv2 = self.env['vn.einvoice.xml'].create({
            'xml_file': xml_b64,
            'xml_filename': 'inv101_dup.xml',
        })
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            inv2.action_parse_xml()

    def test_02_expired_certificate_rejected(self):
        expired_cert = self._generate_self_signed_cert_b64(days_offset_start=-30, days_offset_end=-5)
        xml_b64 = self._build_xml(series='1C26TAA', number='0000102', cert_b64=expired_cert)
        inv = self.env['vn.einvoice.xml'].create({
            'xml_file': xml_b64,
            'xml_filename': 'inv102.xml',
        })
        inv.action_parse_xml()
        self.assertFalse(inv.signature_valid)
        self.assertIn('expired', inv.signature_info.lower())

    def test_03_multi_po_qty_invoiced_deduction_and_uom_conversion(self):
        # PO1: 5 Units @ 100
        po1 = self.env['purchase.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': self.product.id,
                'product_qty': 5.0,
                'product_uom_id': self.uom_unit.id,
                'price_unit': 100.0,
            })],
        })
        po1.button_confirm()
        po1.picking_ids.move_ids.write({'quantity': 5.0, 'picked': True})
        po1.picking_ids.button_validate()

        # PO2: 1 Pack of 10 @ 1000 (= 100 per Unit)
        po2 = self.env['purchase.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': self.product.id,
                'product_qty': 1.0,
                'product_uom_id': self.uom_pack10.id,
                'price_unit': 1000.0,
            })],
        })
        po2.button_confirm()
        po2.picking_ids.move_ids.write({'quantity': 1.0, 'picked': True})
        po2.picking_ids.button_validate()

        lines_xml = """
        <HHDVu>
            <THHDVu>Test Widget</THHDVu>
            <DVTinh>Units</DVTinh>
            <SLuong>5</SLuong>
            <DGia>100</DGia>
            <ThTien>500</ThTien>
            <TSuat>10%</TSuat>
            <TThue>50</TThue>
        </HHDVu>
        <HHDVu>
            <THHDVu>Test Widget</THHDVu>
            <DVTinh>Units</DVTinh>
            <SLuong>5</SLuong>
            <DGia>100</DGia>
            <ThTien>500</ThTien>
            <TSuat>10%</TSuat>
            <TThue>50</TThue>
        </HHDVu>
        """
        xml_b64 = self._build_xml(series='1C26TAA', number='0000103', lines_xml=lines_xml)
        inv = self.env['vn.einvoice.xml'].create({
            'xml_file': xml_b64,
            'xml_filename': 'inv103.xml',
        })
        inv.action_parse_xml()
        inv.action_match_po()

        self.assertEqual(inv.match_status, 'matched')
        self.assertTrue(inv.line_ids[0].purchase_line_id)
        self.assertTrue(inv.line_ids[1].purchase_line_id)
        self.assertAlmostEqual(inv.line_ids[0].price_variance, 0.0, places=2)
        self.assertAlmostEqual(inv.line_ids[1].price_variance, 0.0, places=2)

    def test_04_kct_tax_and_mixed_sign_adjustment_bill(self):
        lines_xml = """
        <HHDVu>
            <THHDVu>Test Widget</THHDVu>
            <DVTinh>Units</DVTinh>
            <SLuong>-2</SLuong>
            <DGia>100</DGia>
            <ThTien>-200</ThTien>
            <TSuat>KCT</TSuat>
            <TThue>0</TThue>
        </HHDVu>
        <HHDVu>
            <THHDVu>Test Widget</THHDVu>
            <DVTinh>Units</DVTinh>
            <SLuong>1</SLuong>
            <DGia>50</DGia>
            <ThTien>50</ThTien>
            <TSuat>KKKNT</TSuat>
            <TThue>0</TThue>
        </HHDVu>
        """
        xml_b64 = self._build_xml(series='1C26TAA', number='0000104', lines_xml=lines_xml)
        inv = self.env['vn.einvoice.xml'].create({
            'xml_file': xml_b64,
            'xml_filename': 'inv104.xml',
        })
        inv.action_parse_xml()
        inv.amount_total = -150.0
        inv.action_create_bill()

        self.assertEqual(inv.state, 'billed')
        self.assertTrue(inv.move_id)
        self.assertEqual(inv.move_id.move_type, 'in_refund')
        self.assertEqual(inv.move_id.vn_einvoice_xml_id, inv)
        self.assertIn(self.tax_kct, inv.move_id.invoice_line_ids[0].tax_ids)
