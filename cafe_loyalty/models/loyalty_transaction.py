from odoo import fields, models


class CafeLoyaltyTransaction(models.Model):
    _name = "cafe.loyalty.transaction"
    _description = "Cafe Loyalty Transaction"
    _order = "transaction_date desc, id desc"

    account_id = fields.Many2one(
        "cafe.loyalty.account",
        required=True,
        ondelete="cascade",
        index=True,
    )
    transaction_type = fields.Selection(
        [
            ("earn", "Earned"),
            ("redeem", "Redeemed"),
            ("refund", "Refund Reversal"),
            ("adjustment", "Adjustment"),
        ],
        required=True,
        index=True,
    )
    points_delta = fields.Integer(required=True)
    eligible_amount = fields.Monetary(
        currency_field="currency_id",
        help="Signed eligible sales amount used for annual tier calculations.",
    )
    currency_id = fields.Many2one(
        "res.currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    transaction_date = fields.Datetime(required=True, default=fields.Datetime.now, index=True)
    spend_year = fields.Integer(
        required=True,
        default=lambda self: fields.Date.today().year,
        index=True,
    )
    pos_order_id = fields.Many2one("pos.order", index=True, ondelete="set null")
    pos_order_line_id = fields.Many2one("pos.order.line", index=True, ondelete="set null")
    original_transaction_id = fields.Many2one(
        "cafe.loyalty.transaction",
        index=True,
        ondelete="set null",
    )
    refunded_qty = fields.Float(default=0.0)
    source_key = fields.Char(required=True, index=True)
    note = fields.Char()

    _sql_constraints = [
        ("source_key_unique", "unique(source_key)", "This loyalty transaction has already been processed."),
    ]
