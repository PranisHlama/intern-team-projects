from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    cafe_loyalty_account_ids = fields.One2many(
        "cafe.loyalty.account",
        "partner_id",
        string="Cafe Loyalty Accounts",
        readonly=True,
    )
    cafe_loyalty_points = fields.Integer(
        string="Cafe Loyalty Points",
        compute="_compute_cafe_loyalty_summary",
        compute_sudo=True,
        store=True,
    )
    cafe_loyalty_tier_id = fields.Many2one(
        "cafe.loyalty.tier",
        string="Cafe Membership Tier",
        compute="_compute_cafe_loyalty_summary",
        compute_sudo=True,
        store=True,
    )
    cafe_loyalty_annual_spend = fields.Monetary(
        string="Eligible Spend This Year",
        currency_field="cafe_loyalty_currency_id",
        compute="_compute_cafe_loyalty_summary",
        compute_sudo=True,
        store=True,
    )
    cafe_loyalty_currency_id = fields.Many2one(
        "res.currency",
        compute="_compute_cafe_loyalty_summary",
        compute_sudo=True,
        store=True,
    )

    @api.depends(
        "commercial_partner_id",
        "commercial_partner_id.cafe_loyalty_account_ids.points_balance",
        "commercial_partner_id.cafe_loyalty_account_ids.tier_id",
        "commercial_partner_id.cafe_loyalty_account_ids.annual_eligible_spend",
        "commercial_partner_id.cafe_loyalty_account_ids.currency_id",
    )
    def _compute_cafe_loyalty_summary(self):
        for partner in self:
            account = self.env["cafe.loyalty.account"].sudo().search(
                [("partner_id", "=", partner.commercial_partner_id.id)],
                limit=1,
            )
            partner.cafe_loyalty_points = account.points_balance
            partner.cafe_loyalty_tier_id = account.tier_id
            partner.cafe_loyalty_annual_spend = account.annual_eligible_spend
            partner.cafe_loyalty_currency_id = account.currency_id or self.env.company.currency_id

    @api.model_create_multi
    def create(self, vals_list):
        partners = super().create(vals_list)
        account_model = self.env["cafe.loyalty.account"].sudo()
        for partner in partners:
            commercial_partner = partner.commercial_partner_id
            if not account_model.search_count([("partner_id", "=", commercial_partner.id)]):
                account_model.create({"partner_id": commercial_partner.id})
        return partners
