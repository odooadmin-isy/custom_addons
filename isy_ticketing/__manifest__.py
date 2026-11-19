# -*- coding: utf-8 -*-
{
    'name': "ISY Ticketing System",
    'summary': """
        Operations requests from the ISY ticketing system.
    """,
    'description': """
        1. Facility Request
        2. Technology Request
        3. Transportation Request
        4. Schedule Request
        5. Stationary Request
        6. Audio/Visual Request
        7. Clinic Request
        8. Communication Request
        9. Transportation Logbook
        10. Vehicle/Generator Fuel Logbook
        11. Generator Usage Logbook
    """,
    'author': 'ISY',
    'company': 'The International School Yangon',
    'website': 'https://www.isyedu.org',
    'category': 'ISY Modules',
    'version': '19.0.1.0.12',
    'depends': ['base', 'mail', 'stock', 'portal', 'fleet', 'purchase', 'hr'],
    'data': [
        'security/security.xml',
        'security/ir_rules.xml',
        'security/ir.model.access.csv',
        'views/views.xml',
        'views/res_config_settings_views.xml',
        'views/technology_request_view.xml',
        'views/maintenance_portal_template.xml',
        'views/tech_portal_template.xml',
        'views/transportation_portal_template.xml',
        'views/schedule_portal_template.xml',
        'views/stationary_request_portal_template.xml',
        'views/audio_visual_request_view.xml',
        'views/audio_portal_template.xml',
        'views/ticketing_assign_view.xml',
        'views/clinic_portal_template.xml',
        'views/clinic_request_view.xml',
        'views/communication_portal_template.xml',
        'views/communication_request_view.xml',
        'views/vehicle_generator_logbook_view.xml',
        'views/vehicle_generator_logbook_portal_template.xml',
        'views/generator_usage_logbook_view.xml',
        'views/generator_usage_logbook_portal_template.xml',
        'views/transportation_logbook_view.xml',
        'views/transportation_logbook_portal_template.xml',
        'data/ir_sequence_data.xml',
        'data/ticketing_config_data.xml',
        'wizard/isy_ticketing_resolve_view.xml',
        'data/ir_ui_view.xml',
        'data/mail_template/blank_template.xml',
        'data/mail_template/facility_request.xml',
        'data/mail_template/technology_request.xml',
        'data/mail_template/schedule_request.xml',
        'data/mail_template/transportation_request.xml',
        'data/mail_template/audio_visual_request.xml',
        'data/mail_template/clinic_request.xml',
        'data/mail_template/communication_request.xml',
        'data/ir_cron.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
