# -*- coding: utf-8 -*-
from . import models
from . import wizard

def pre_init_hook(env):
    columns = [
        ('misa_meinvoice_tax_code', 'VARCHAR'),
        ('misa_meinvoice_username', 'VARCHAR'),
        ('misa_meinvoice_password', 'VARCHAR'),
        ('misa_meinvoice_client_id', 'VARCHAR'),
        ('misa_meinvoice_client_secret', 'VARCHAR'),
        ('misa_meinvoice_device_id', 'VARCHAR'),
        ('misa_meinvoice_otp_code', 'VARCHAR'),
        ('misa_meinvoice_base_url', 'VARCHAR'),
        ('misa_meinvoice_token', 'VARCHAR'),
        ('misa_meinvoice_token_draft', 'VARCHAR'),
        ('misa_meinvoice_token_expiry', 'TIMESTAMP'),
        ('misa_meinvoice_user_id', 'VARCHAR'),
    ]
    for col, col_type in columns:
        env.cr.execute(f'''
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name = 'res_company' AND column_name = '{col}'
                ) THEN
                    ALTER TABLE res_company ADD COLUMN "{col}" {col_type};
                END IF;
            END $$;
        ''')
