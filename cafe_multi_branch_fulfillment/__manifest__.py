{
    'name': 'Cafe Multi-Branch Fulfillment',
    'version': '20.0.1.0.0',
    'category': 'Supply Chain',
    'summary': 'Multi-branch fulfillment for cafe operations',
    'description': 'Branch-aware stock recommendations and fulfillment planning.',
    'author': 'Cafe Team',
    'website': '',
    'depends': [
        'sale_management',
        'stock',
        'mrp',
    ],
    'data': [
        'security/ir.access.csv',
        'views/fulfillment_views.xml',
    ],
    'auto_install': False,
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}