{
    'name': 'EOS One',
    'version': '20.0.1.0.0',
    'category': 'Services/Management',
    'summary': 'EOS Business Operating System',
    'description': 'EOS management and accountability system',
    'author': 'Custom Development',
    'icon': '/EOS_ONE/static/description/icon.svg',

    'depends': [
        'base',
        'mail',
        'hr',
        'calendar',
    ],

    'data': [
        'security/eosone_groups.xml',
        'security/ir.model.access.csv',
        'security/ir.access.csv',

        'data/eosone_sequence.xml',

        'views/eos_team_views.xml',
        'views/eos_meeting_views.xml',
        'views/eos_scorecard_views.xml',
        'views/eos_rock_views.xml',
        'views/eos_issue_views.xml',
        'views/eos_todo_views.xml',
        'views/eos_headline_views.xml',

        # Must load before menus
        'views/eos_accountability_views.xml',

        # Load menus LAST
        'views/eosone_menus.xml',
    ],

    'application': True,
    'installable': True,
    'license': 'LGPL-3',
}
