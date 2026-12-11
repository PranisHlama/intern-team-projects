from collections import defaultdict

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    cafe_delivery_deadline = fields.Datetime(
        string='Customer Delivery Deadline', copy=False
    )
    cafe_fulfillment_plan_ids = fields.One2many(
        'cafe.fulfillment.plan', 'sale_order_id', string='Fulfillment Plans'
    )
    cafe_recommended_delivery_datetime = fields.Datetime(
        compute='_compute_cafe_recommended_delivery'
    )

    @api.depends(
        'cafe_fulfillment_plan_ids.recommended_delivery_datetime',
        'cafe_fulfillment_plan_ids.create_date',
    )
    def _compute_cafe_recommended_delivery(self):
        for order in self:
            plan = order.cafe_fulfillment_plan_ids[:1]
            order.cafe_recommended_delivery_datetime = (
                plan.recommended_delivery_datetime if plan else False
            )

    def action_create_cafe_fulfillment_plan(self):
        self.ensure_one()
        if not self.warehouse_id:
            raise UserError(_('Select a destination branch on the sales order first.'))
        plan = self.cafe_fulfillment_plan_ids[:1]
        if not plan:
            plan = self.env['cafe.fulfillment.plan'].create(
                {
                    'sale_order_id': self.id,
                    'destination_warehouse_id': self.warehouse_id.id,
                }
            )
            quantities = defaultdict(float)
            for order_line in self.order_line.filtered(
                lambda item: item.product_id and not item.display_type
            ):
                product = order_line.product_id
                quantities[product] += order_line.product_uom._compute_quantity(
                    order_line.product_uom_qty, product.uom_id
                )
            if not quantities:
                raise UserError(_('Add at least one product to the sales order.'))
            self.env['cafe.fulfillment.line'].create(
                [
                    {
                        'plan_id': plan.id,
                        'product_id': product.id,
                        'product_qty': quantity,
                    }
                    for product, quantity in quantities.items()
                ]
            )
        if self.cafe_delivery_deadline:
            plan.action_recommend()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Fulfillment Plan'),
            'res_model': 'cafe.fulfillment.plan',
            'view_mode': 'form',
            'res_id': plan.id,
            'target': 'current',
        }

    def action_confirm(self):
        for order in self:
            if order.cafe_delivery_deadline:
                plan = order.cafe_fulfillment_plan_ids[:1]
                transfers_reserved = bool(plan) and all(
                    allocation.transfer_id
                    and allocation.transfer_id.state == 'assigned'
                    for allocation in plan.allocation_ids.filtered(
                        lambda item: item.transfer_required and item.quantity > 0
                    )
                )
                if not plan or not plan.deadline_met or not transfers_reserved:
                    raise UserError(
                        _(
                            'The requested delivery deadline is not confirmed by a '
                            'feasible, reserved fulfillment plan. Reserve recommended '
                            'transfers or offer a later delivery time before confirming.'
                        )
                    )
        return super().action_confirm()
