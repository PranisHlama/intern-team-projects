from odoo import fields, models


class CafeLoyaltyTier(models.Model):
    _name = "cafe.loyalty.tier"
    _description = "Cafe Loyalty Tier"
    _order = "minimum_annual_spend desc, sequence, id"

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    minimum_annual_spend = fields.Monetary(
        string="Minimum Annual Spend",
        required=True,
        currency_field="currency_id",
    )
    points_per_100 = fields.Integer(
        string="Points per NPR 100",
        required=True,
        default=1,
    )
    currency_id = fields.Many2one(
        "res.currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    active = fields.Boolean(default=True)
