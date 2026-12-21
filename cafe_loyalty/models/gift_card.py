import secrets

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class CafeGiftCard(models.Model):
    _name = "cafe.gift.card"
    _description = "Cafe Gift Card"
    _order = "create_date desc, id desc"

    name = fields.Char(string="Gift Card", readonly=True, copy=False)
    code = fields.Char(required=True, readonly=True, copy=False, index=True, default=lambda self: self._new_code())
    partner_id = fields.Many2one("res.partner", string="Customer", ondelete="set null", index=True)
    currency_id = fields.Many2one(
        "res.currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    issued_amount = fields.Monetary(required=True, currency_field="currency_id")
    remaining_amount = fields.Monetary(
        required=True,
        currency_field="currency_id",
        readonly=True,
    )
    active = fields.Boolean(default=True)
    transaction_ids = fields.One2many(
        "cafe.gift.card.transaction",
        "gift_card_id",
        string="Transactions",
    )

    _sql_constraints = [
        ("gift_card_code_unique", "unique(code)", "Gift card codes must be unique."),
        ("gift_card_amount_positive", "check(issued_amount > 0)", "Gift card amount must be greater than zero."),
    ]

    @api.model
    def _new_code(self):
        return "CAFE-" + secrets.token_hex(6).upper()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals["remaining_amount"] = vals["issued_amount"]
        cards = super().create(vals_list)
        for card in cards:
            card.name = card.code
            self.env["cafe.gift.card.transaction"].sudo().create({
                "gift_card_id": card.id,
                "transaction_type": "issue",
                "amount_delta": card.issued_amount,
                "source_key": "issue:%s" % card.id,
            })
        return cards

    @api.model
    def _redeem(self, code, amount, order):
        card = self.sudo().search([("code", "=", code), ("active", "=", True)], limit=1)
        if not card:
            raise ValidationError(_("Gift card code is invalid or inactive."))
        amount = card.currency_id.round(amount)
        if amount <= 0:
            raise ValidationError(_("Gift card redemption must be greater than zero."))
        self.env.cr.execute(
            "SELECT id FROM cafe_gift_card WHERE id = %s FOR UPDATE",
            [card.id],
        )
        source_key = "pos.order:%s:gift:%s" % (order.id, card.id)
        existing = self.env["cafe.gift.card.transaction"].sudo().search(
            [("source_key", "=", source_key)],
            limit=1,
        )
        if existing:
            return existing
        card.invalidate_recordset(["remaining_amount"])
        if amount > card.remaining_amount:
            raise ValidationError(_("Gift card balance is insufficient."))
        transaction = self.env["cafe.gift.card.transaction"].sudo().create({
            "gift_card_id": card.id,
            "transaction_type": "redeem",
            "amount_delta": -amount,
            "pos_order_id": order.id,
            "source_key": source_key,
        })
        card.remaining_amount -= amount
        return transaction


class CafeGiftCardTransaction(models.Model):
    _name = "cafe.gift.card.transaction"
    _description = "Cafe Gift Card Transaction"
    _order = "transaction_date desc, id desc"

    gift_card_id = fields.Many2one(
        "cafe.gift.card",
        required=True,
        ondelete="cascade",
        index=True,
    )
    transaction_type = fields.Selection(
        [("issue", "Issued"), ("redeem", "Redeemed"), ("refund", "Refunded")],
        required=True,
    )
    amount_delta = fields.Monetary(
        required=True,
        currency_field="currency_id",
    )
    currency_id = fields.Many2one(
        related="gift_card_id.currency_id",
        store=True,
    )
    transaction_date = fields.Datetime(required=True, default=fields.Datetime.now, index=True)
    pos_order_id = fields.Many2one("pos.order", ondelete="set null", index=True)
    source_key = fields.Char(required=True, index=True)

    _sql_constraints = [
        ("gift_transaction_source_unique", "unique(source_key)", "This gift card transaction has already been processed."),
    ]
