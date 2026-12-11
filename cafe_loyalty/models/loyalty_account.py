from odoo import api, fields, models


class CafeLoyaltyAccount(models.Model):
    _name = "cafe.loyalty.account"
    _description = "Cafe Loyalty Account"
    _order = "partner_id"

    partner_id = fields.Many2one(
        "res.partner",
        required=True,
        ondelete="cascade",
        index=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    points_balance = fields.Integer(readonly=True, default=0)
    annual_eligible_spend = fields.Monetary(
        readonly=True,
        currency_field="currency_id",
    )
    spend_year = fields.Integer(readonly=True, default=lambda self: fields.Date.today().year)
    tier_id = fields.Many2one("cafe.loyalty.tier", readonly=True)
    transaction_ids = fields.One2many(
        "cafe.loyalty.transaction",
        "account_id",
        string="Transactions",
    )

    _sql_constraints = [
        ("partner_unique", "unique(partner_id)", "A customer can have only one loyalty account."),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        accounts = super().create(vals_list)
        accounts._refresh_annual_tier()
        return accounts

    def _lock_account(self):
        self.ensure_one()
        self.env.cr.execute(
            "SELECT id FROM cafe_loyalty_account WHERE id = %s FOR UPDATE",
            [self.id],
        )

    def _record_transaction(self, vals):
        self.ensure_one()
        account = self.sudo()
        source_key = vals["source_key"]
        existing = self.env["cafe.loyalty.transaction"].sudo().search(
            [("source_key", "=", source_key)],
            limit=1,
        )
        if existing:
            return existing

        account._lock_account()
        transaction_model = self.env["cafe.loyalty.transaction"].sudo()
        transaction = transaction_model.search(
            [("source_key", "=", source_key)],
            limit=1,
        )
        if transaction:
            return transaction
        vals["account_id"] = account.id
        transaction = transaction_model.create(vals)
        account.points_balance += transaction.points_delta
        account._refresh_annual_tier()
        return transaction

    def _refresh_annual_tier(self):
        self.ensure_one()
        account = self.sudo()
        today = fields.Date.today()
        year = today.year
        if account.spend_year != year:
            account.spend_year = year
        transactions = self.env["cafe.loyalty.transaction"].sudo().search([
            ("account_id", "=", account.id),
            ("spend_year", "=", year),
        ])
        spend = sum(transactions.mapped("eligible_amount"))
        tier = self.env["cafe.loyalty.tier"].sudo().search([
            ("active", "=", True),
            ("minimum_annual_spend", "<=", spend),
        ], order="minimum_annual_spend desc, sequence, id", limit=1)
        account.write({
            "annual_eligible_spend": max(spend, 0.0),
            "tier_id": tier.id,
        })

