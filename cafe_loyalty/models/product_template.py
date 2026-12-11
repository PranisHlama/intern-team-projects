from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    exclude_from_cafe_loyalty = fields.Boolean(
        string="Exclude from Cafe Loyalty",
        help="Sales of this product do not earn cafe loyalty points.",
    )
