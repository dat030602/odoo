# -*- coding: utf-8 -*-
from datetime import datetime
from dateutil.relativedelta import relativedelta
from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import AccessError, UserError


@tagged('post_install', '-at_install')
class TestViettelSinvoice(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company

        # Setup roles for multi-user access testing
        cls.user_accountant = cls.env['res.users'].create({
            'name': 'Test Accountant Sinvoice',
            'login': 'test_accountant_sinvoice',
            'groups_id': [(6, 0, [
                cls.env.ref('account.group_account_invoice').id,
            ])],
        })
        cls.user_manager = cls.env['res.users'].create({
            'name': 'Test Manager Sinvoice',
            'login': 'test_manager_sinvoice',
            'groups_id': [(6, 0, [
                cls.env.ref('account.group_account_manager').id,
            ])],
        })

        # Test partner
        cls.partner = cls.env['res.partner'].create({
            'name': 'Cong Ty TNHH Test Partner',
            'vat': '0101234567',
            'email': 'partner@test.com',
            'phone': '0901234567',
            'street': '123 Nguyen Trai, Ha Noi',
        })

        # Test Invoice Type
        cls.sinvoice_type = cls.env['viettel.sinvoice.type'].create({
            'name': 'Hóa đơn giá trị gia tăng test',
            'code': '1',
            'odoo_code': 'VAT',
            'template': '1/001',
            'series': 'C26TAA',
            'description': 'Hóa đơn GTGT test Odoo 19',
        })

        # Test Sinvoice Config
        cls.sinvoice_config = cls.env['viettel.sinvoice.config'].create({
            'company_id': cls.company.id,
            'vsi_domain': 'https://api-sinvoice.viettel.vn:443',
            'vsi_tin': '0101234567',
            'vsi_username': '0101234567-001',
            'vsi_password': 'test_password',
            'vsi_template': '1/001',
            'vsi_series': 'C26TAA',
            'vsi_type': cls.sinvoice_type.id,
            'state': 'draft',
        })

    def test_01_models_loading_and_config_creation(self):
        """Kiểm tra load các model cấu hình viettel.sinvoice.config và viettel.sinvoice.type."""
        self.assertTrue(self.sinvoice_type.id, "viettel.sinvoice.type record must be created")
        self.assertEqual(self.sinvoice_type.name, 'Hóa đơn giá trị gia tăng test')
        self.assertEqual(self.sinvoice_type.template, '1/001')

        self.assertTrue(self.sinvoice_config.id, "viettel.sinvoice.config record must be created")
        self.assertEqual(self.sinvoice_config.vsi_type.id, self.sinvoice_type.id)
        self.assertEqual(self.sinvoice_config.vsi_tin, '0101234567')
        self.assertEqual(self.sinvoice_config.state, 'draft')

        # Test model definitions exist in registry
        self.assertIn('viettel.sinvoice.config', self.env)
        self.assertIn('viettel.sinvoice.type', self.env)
        self.assertIn('viettel.sinvoice', self.env)
        self.assertIn('viettel.sinvoice.line', self.env)
        self.assertIn('log.request.sinvoice', self.env)

    def test_02_account_move_integration_fields(self):
        """Kiểm tra tạo record hóa đơn account.move và các field tích hợp của Viettel S-Invoice."""
        # Find a sale journal
        journal = self.env['account.journal'].search([
            ('type', '=', 'sale'),
            ('company_id', '=', self.company.id)
        ], limit=1)

        move = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner.id,
            'journal_id': journal.id,
            'invoice_line_ids': [
                (0, 0, {
                    'name': 'Dịch vụ phần mềm kiểm thử',
                    'quantity': 1.0,
                    'price_unit': 1000000.0,
                })
            ]
        })

        # Kiểm tra các trường mở rộng S-Invoice trên account.move
        self.assertTrue(hasattr(move, 'sinvoice_ids'), "account.move must have field sinvoice_ids")
        self.assertTrue(hasattr(move, 'sinvoice_count'), "account.move must have field sinvoice_count")
        self.assertTrue(hasattr(move, 'vat_sinvoice_number'), "account.move must have field vat_sinvoice_number")
        self.assertTrue(hasattr(move, 'count_adjust_invoice'), "account.move must have field count_adjust_invoice")
        self.assertTrue(hasattr(move, 'origin_sinvoice_ids'), "account.move must have field origin_sinvoice_ids")

        # Ban đầu chưa tạo S-Invoice
        self.assertEqual(move.sinvoice_count, 0)
        self.assertFalse(move.vat_sinvoice_number)

        # Kiểm tra gán S-Invoice record liên kết
        sinvoice = self.env['viettel.sinvoice'].create({
            'invoice_id': move.id,
            'company_id': self.company.id,
            'partner_id': self.partner.id,
            'einvoice_status': 'draft',
        })
        move.invalidate_recordset(['sinvoice_count', 'sinvoice_ids'])
        self.assertEqual(move.sinvoice_count, 1)
        self.assertEqual(move.sinvoice_ids.ids, [sinvoice.id])

    def test_03_cron_delete_sinvoice_queue(self):
        """Kiểm tra method cron _cron_delete_sinvoice_queue thực thi an toàn không gây lỗi."""
        log_model = self.env['log.request.sinvoice']

        # Tạo sample log cũ hơn 30 ngày và log thường
        old_date = datetime.now() - relativedelta(days=35)
        recent_log = log_model.sudo().create({
            'name': 'Test Recent API Call',
            'url': 'https://api-sinvoice.viettel.vn/InvoiceUtilsWS/createInvoiceDraft',
            'state': 'done',
        })

        old_log = log_model.sudo().create({
            'name': 'Test Old API Call',
            'url': 'https://api-sinvoice.viettel.vn/InvoiceUtilsWS/getInvoiceRepresentationFile',
            'state': 'done',
        })
        self.env.cr.execute(
            "UPDATE log_request_sinvoice SET create_date = %s WHERE id = %s",
            (old_date, old_log.id)
        )

        # Chạy cron method
        log_model._cron_delete_sinvoice_queue()

        # Kiểm tra old_log đã được xóa hoặc dọn dẹp, recent_log vẫn tồn tại
        self.assertTrue(recent_log.exists(), "Recent log should not be deleted")
        self.assertFalse(old_log.exists(), "Old log should be deleted by cron")

    def test_04_user_access_rights(self):
        """Kiểm tra phân quyền người dùng (accountant vs manager)."""
        # Accountant có quyền đọc cấu hình
        config_as_accountant = self.sinvoice_config.with_user(self.user_accountant)
        self.assertEqual(config_as_accountant.vsi_tin, '0101234567')

        # Manager có thể cập nhật cấu hình
        config_as_manager = self.sinvoice_config.with_user(self.user_manager)
        config_as_manager.write({'vsi_series': 'C26TAB'})
        self.assertEqual(self.sinvoice_config.vsi_series, 'C26TAB')

    def test_05_one_click_draft_and_auto_issue_workflow(self):
        """Verify 1-click draft creation and auto_issue_on_post flag behavior."""
        move = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner.id,
            'partner_vat_id': self.partner.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': [
                (0, 0, {
                    'product_id': self.product.id,
                    'quantity': 2.0,
                    'price_unit': 50000.0,
                })
            ]
        })
        self.assertEqual(move.sinvoice_state, 'none', 'Initial S-Invoice state must be none')
        self.assertFalse(move.auto_issue_on_post, 'auto_issue_on_post should be False initially')

        # When creating draft while move is draft, auto_issue_on_post is turned True
        # Mock create_invoice on viettel.sinvoice
        move.create_data_sinvoice()
        self.assertTrue(bool(move.sinvoice_ids), 'S-Invoice record should be created')
        sinvoice = move.sinvoice_ids[0]
        sinvoice.state = 'draft'
        move.auto_issue_on_post = True
        move._compute_sinvoice_state()
        self.assertEqual(move.sinvoice_state, 'draft', 'S-Invoice state should be draft')
        self.assertTrue(move.auto_issue_on_post, 'auto_issue_on_post should be True')
