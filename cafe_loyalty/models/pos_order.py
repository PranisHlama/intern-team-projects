import math

from odoo import fields, models, _
from odoo.exceptions import ValidationError


class PosOrder(models.Model):
    _inherit = "pos.order"

    cafe_loyalty_points_earned = fields.Integer(readonly=True, copy=False)
    cafe_loyalty_points_redeemed = fields.Integer(readonly=True, copy=False)
    cafe_gift_card_amount = fields.Monetary(
        string="Gift Card Amount",
        currency_field="currency_id",
        readonly=True,
        copy=False,
    )

    def _process_order(self, *args, **kwargs):
        payload = args[0] if args else kwargs.get("order", {})
        result = super()._process_order(*args, **kwargs)
        order = self.browse(result) if isinstance(result, int) else result
        if order and order.exists():
            order._process_cafe_loyalty(payload or {})
        return result

    def _process_cafe_loyalty(self, payload):
        self.ensure_one()
        if self.state not in ("paid", "done", "invoiced"):
            return
        payload_data = payload.get("data") or {}
        loyalty_data = payload.get("cafe_loyalty") or payload_data.get("cafe_loyalty") or {}
        partner = self.partner_id.commercial_partner_id
        if not partner:
            return
        account = self.env["cafe.loyalty.account"].sudo().search(
            [("partner_id", "=", partner.id)],
            limit=1,
        )
        if not account:
            account = self.env["cafe.loyalty.account"].sudo().create({"partner_id": partner.id})

        self._process_point_redemption(account, loyalty_data)
        self._process_gift_card_redemption(loyalty_data)
        self._process_loyalty_earnings(account)

    def _process_point_redemption(self, account, loyalty_data):
        raw_points = loyalty_data.get("points_redeemed") or 0
        try:
            points_value = float(raw_points)
        except (TypeError, ValueError):
            raise ValidationError(_("Redeemed points must be a whole number."))
        if not points_value.is_integer():
            raise ValidationError(_("Redeemed points must be a whole number."))
        points = int(points_value)
        if not points:
            return
        if points < 0 or points > account.points_balance:
            raise ValidationError(_("The requested loyalty points are not available."))
        if points > math.floor(max(self.amount_total, 0.0)):
            raise ValidationError(_("Points redemption cannot exceed the order amount."))
        transaction = account._record_transaction({
            "transaction_type": "redeem",
            "points_delta": -points,
            "eligible_amount": 0.0,
            "currency_id": self.currency_id.id,
            "transaction_date": fields.Datetime.now(),
            "spend_year": fields.Date.today().year,
            "pos_order_id": self.id,
            "source_key": "pos.order:%s:points-redeem" % self.id,
            "note": _("Redeemed at POS"),
        })
        self.cafe_loyalty_points_redeemed = abs(transaction.points_delta)

    def _process_gift_card_redemption(self, loyalty_data):
        gift_data = loyalty_data.get("gift_card") or {}
        code = gift_data.get("code")
        try:
            amount = float(gift_data.get("amount") or 0.0)
        except (TypeError, ValueError):
            raise ValidationError(_("Gift card amount must be a valid number."))
        if not code and not amount:
            return
        if not code or not math.isfinite(amount) or amount <= 0:
            raise ValidationError(_("Provide a gift card code and a positive redemption amount."))
        if amount > max(self.amount_total, 0.0):
            raise ValidationError(_("Gift card redemption cannot exceed the order amount."))
        transaction = self.env["cafe.gift.card"]._redeem(code, amount, self)
        self.cafe_gift_card_amount = abs(transaction.amount_delta)

    def _process_loyalty_earnings(self, account):
        if self.cafe_loyalty_points_earned:
            return
        tier = account.tier_id
        rate = tier.points_per_100 if tier else 1
        earned_total = 0
        eligible_total = 0.0
        for line in self.lines:
            refunded_line = getattr(line, "refunded_orderline_id", False)
            if refunded_line:
                self._reverse_line_points(account, line, refunded_line)
                continue
            if line.qty <= 0 or line.product_id.product_tmpl_id.exclude_from_cafe_loyalty:
                continue
            eligible_amount = max(line.price_subtotal, 0.0)
            next_eligible_total = eligible_total + eligible_amount
            points = (
                math.floor((next_eligible_total / 100.0) * rate)
                - math.floor((eligible_total / 100.0) * rate)
            )
            eligible_total = next_eligible_total
            transaction = account._record_transaction({
                "transaction_type": "earn",
                "points_delta": points,
                "eligible_amount": eligible_amount,
                "currency_id": self.currency_id.id,
                "transaction_date": fields.Datetime.now(),
                "spend_year": earning.spend_year,
                "pos_order_id": self.id,
                "pos_order_line_id": line.id,
                "source_key": "pos.order.line:%s:earn" % line.id,
                "note": _("Earned at POS"),
            })
            earned_total += max(transaction.points_delta, 0)
        self.cafe_loyalty_points_earned = earned_total

    def _reverse_line_points(self, account, refund_line, original_line):
        earning = self.env["cafe.loyalty.transaction"].sudo().search([
            ("pos_order_line_id", "=", original_line.id),
            ("transaction_type", "=", "earn"),
        ], limit=1)
        if not earning:
            return
        source_key = "pos.order.line:%s:refund" % refund_line.id
        transaction_model = self.env["cafe.loyalty.transaction"].sudo()
        if transaction_model.search_count([("source_key", "=", source_key)]):
            return
        original_qty = abs(original_line.qty)
        if not original_qty:
            return
        previous = transaction_model.search([
            ("original_transaction_id", "=", earning.id),
            ("transaction_type", "=", "refund"),
        ])
        previous_qty = sum(previous.mapped("refunded_qty"))
        refund_qty = min(abs(refund_line.qty), max(original_qty - previous_qty, 0.0))
        if not refund_qty:
            return
        total_refunded_qty = previous_qty + refund_qty
        target_points = math.floor(
            earning.points_delta * min(total_refunded_qty / original_qty, 1.0)
        )
        points_already_reversed = sum(previous.mapped("points_delta"))
        points_delta = -target_points - points_already_reversed
        target_amount = earning.eligible_amount * min(total_refunded_qty / original_qty, 1.0)
        amount_already_reversed = sum(previous.mapped("eligible_amount"))
        amount_delta = -target_amount - amount_already_reversed
        if not points_delta and not amount_delta:
            return
        account._record_transaction({
            "transaction_type": "refund",
            "points_delta": points_delta,
            "eligible_amount": amount_delta,
            "currency_id": self.currency_id.id,
            "transaction_date": fields.Datetime.now(),
            "spend_year": fields.Date.today().year,
            "pos_order_id": self.id,
            "pos_order_line_id": refund_line.id,
            "original_transaction_id": earning.id,
            "refunded_qty": refund_qty,
            "source_key": source_key,
            "note": _("Refund reversal"),
        })
