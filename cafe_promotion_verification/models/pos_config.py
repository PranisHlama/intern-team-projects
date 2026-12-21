from odoo import models, fields


class PosConfig(models.Model):
    _inherit = 'pos.config'

    # Promotion linkage is via inverse of cafe.promotion.pos_config_ids
    # This field is added for convenience in views
    promotion_ids = fields.One2many(
        'cafe.promotion',
        'pos_config_ids',
        string='Available Promotions',
        help='Promotions applicable to this POS configuration'
    )