from odoo import api, fields, models
from odoo.exceptions import ValidationError


class StockWarehouse(models.Model):
    _inherit = 'stock.warehouse'

    cafe_is_central_bakery = fields.Boolean(string='Central Bakery')
    cafe_fulfillment_priority = fields.Integer(
        string='Fulfillment Priority', default=10,
        help='Lower values are recommended first among branches with similar lead times.',
    )
    cafe_transport_available = fields.Boolean(
        string='Transport Available', default=True
    )
    cafe_next_transport_datetime = fields.Datetime(
        string='Next Transport Departure'
    )
    cafe_transfer_lead_hours = fields.Float(
        string='Inter-branch Transfer Lead Time (Hours)', default=4.0
    )
    cafe_customer_delivery_lead_hours = fields.Float(
        string='Customer Delivery Lead Time (Hours)', default=2.0
    )

    @api.constrains(
        'cafe_transfer_lead_hours', 'cafe_customer_delivery_lead_hours'
    )
    def _check_cafe_lead_times(self):
        for warehouse in self:
            if (
                warehouse.cafe_transfer_lead_hours < 0
                or warehouse.cafe_customer_delivery_lead_hours < 0
            ):
                raise ValidationError('Fulfillment lead times cannot be negative.')


class CafeBranchStockRule(models.Model):
    _name = 'cafe.branch.stock.rule'
    _description = 'Minimum Stock by Branch'
    _rec_name = 'product_id'
    _order = 'warehouse_id, product_id'

    warehouse_id = fields.Many2one(
        'stock.warehouse', required=True, ondelete='cascade', index=True
    )
    product_id = fields.Many2one(
        'product.product', required=True, ondelete='cascade', index=True
    )
    company_id = fields.Many2one(
        related='warehouse_id.company_id', store=True, readonly=True
    )
    minimum_qty = fields.Float(
        string='Minimum Stock', required=True, default=0.0
    )

    _warehouse_product_unique = models.Constraint(
        'unique(warehouse_id, product_id)',
        'A product can only have one minimum stock rule per branch.',
    )
    _minimum_qty_nonnegative = models.Constraint(
        'check (minimum_qty >= 0)',
        'Minimum stock cannot be negative.',
    )
