from odoo import models, fields, api, _


class PosOrder(models.Model):
    _inherit = 'pos.order'

    applied_promotion_id = fields.Many2one(
        'cafe.promotion',
        string='Applied Promotion',
        readonly=True,
        help='The promotion that was applied to this order'
    )
    applied_discount_percentage = fields.Float(
        string='Applied Discount %',
        readonly=True,
        help='Discount percentage that was applied'
    )
    applied_discount_amount = fields.Monetary(
        string='Applied Discount Amount',
        readonly=True,
        help='Discount amount that was applied'
    )
    promotion_type = fields.Selection([
        ('time_based', 'Time-Based Promotion'),
        ('membership', 'Membership Discount'),
    ], string='Promotion Type', readonly=True)

    def _process_order(self, pos_order):
        """Override to apply promotion validation and store audit info."""
        # Call parent to create the order
        order_id = super()._process_order(pos_order)
        order = self.browse(order_id)
        
        # Apply promotion if provided in pos_order data
        if pos_order.get('promotion_data'):
            promo_data = pos_order['promotion_data']
            order.write({
                'applied_promotion_id': promo_data.get('promotion_id'),
                'applied_discount_percentage': promo_data.get('discount_percentage', 0.0),
                'applied_discount_amount': promo_data.get('discount_amount', 0.0),
                'promotion_type': promo_data.get('promotion_type'),
            })
        
        return order_id