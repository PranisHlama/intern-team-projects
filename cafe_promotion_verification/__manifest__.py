{
    'name': 'Cafe Promotion Verification',
    'version': '20.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Time-based promotions and customer membership verification for cafe POS',
    'description': """
        This module adds configurable time-based promotions and customer membership verification
        for multi-branch cafe POS systems.
        
        Features:
        - Time-based promotions (Morning Coffee Deal, Happy Hour)
        - Customer membership types (Regular, Student, Corporate)
        - Verification workflow with audit history
        - Automatic promotion eligibility at POS
        - Server-side discount validation
        - Multi-branch isolation
    """,
    'author': 'Cafe Promotion Team',
    'website': '',
    'depends': [
        'base',
        'point_of_sale',
        'mail',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/cafe_security.xml',
        'views/cafe_promotion_views.xml',
        'views/res_partner_views.xml',
        'views/customer_verification_log_views.xml',
        'views/pos_config_views.xml',
        'data/demo_data.xml',
    ],
    'assets': {
        'pos': [
            'cafe_promotion_verification/static/src/js/pos_promotion_service.js',
            'cafe_promotion_verification/static/src/js/customer_verification_widget.js',
            'cafe_promotion_verification/static/src/js/promotion_display_widget.js',
            'cafe_promotion_verification/static/src/xml/pos_promotion_templates.xml',
            'cafe_promotion_verification/static/src/scss/pos_promotion.scss',
        ],
        'pos_mobile': [
            'cafe_promotion_verification/static/src/js/pos_promotion_service.js',
            'cafe_promotion_verification/static/src/js/customer_verification_widget.js',
            'cafe_promotion_verification/static/src/js/promotion_display_widget.js',
            'cafe_promotion_verification/static/src/xml/pos_promotion_templates.xml',
            'cafe_promotion_verification/static/src/scss/pos_promotion.scss',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}