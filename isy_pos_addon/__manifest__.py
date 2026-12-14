# -*- coding: utf-8 -*-

{
    'name': "ISY POS",
    'version': '19.0.1.0.24',
    'summary': """
        ISY card barcode payments, vendor commission, and POS reports
    """,
    'description': """
        Support POS card barcode payments, order-line notes, vendor
        commission entries, and card usage/recharge XLSX reports.
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'category': 'Point of sale',
    'depends': ['point_of_sale', 'report_xlsx'], # 'user_product_restriction'],
    'external_dependencies': {
        'python': ['jwt'],
    },
    'data': [
        'security/ir.model.access.csv',
        'views/menu_view.xml',
        'views/res_partner_view.xml',
        'views/pos_view.xml',
        'views/res_config_settings_views.xml',
        'views/set_barcode_log_view.xml',
        'views/recharge_history_view.xml',
        'views/isy_card_usage_history_view.xml',
        'views/isy_card_topup_deduction_view.xml',
        'report/report.xml',
        'wizard/partner_card_balance_view.xml',
        'wizard/card_usage_report_wizard_view.xml',
        'wizard/card_recharge_report_wizard_view.xml',
        'wizard/pos_payment_summary_wizard_view.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'isy_pos_addon/static/src/css/pos_receipt.css',
            'isy_pos_addon/static/src/js/pos_order.js',
            'isy_pos_addon/static/src/js/orderline_receipt.js',
            'isy_pos_addon/static/src/app/screens/receipt_screen/orderline_receipt.xml',
            'isy_pos_addon/static/src/js/payment_screen.js',
            'isy_pos_addon/static/src/js/action_pad.js',
            'isy_pos_addon/static/src/js/product_card.js',
            'isy_pos_addon/static/src/js/closing_popup.js',
            'isy_pos_addon/static/src/xml/control_buttons.xml',
            'isy_pos_addon/static/src/xml/action_pad.xml',
            'isy_pos_addon/static/src/xml/product_card.xml',
            'isy_pos_addon/static/src/xml/closing_popup.xml',
            'isy_pos_addon/static/src/app/screens/receipt_screen/receipt_header.xml',
            'isy_pos_addon/static/src/app/screens/receipt_screen/order_receipt.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
    'pre_init_hook': 'pre_init_hook',
}
