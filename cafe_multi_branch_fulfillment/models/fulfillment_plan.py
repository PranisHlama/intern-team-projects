from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class CafeFulfillmentPlan(models.Model):
    _name = 'cafe.fulfillment.plan'
    _description = 'Cafe Fulfillment Plan'
    _order = 'create_date desc, id desc'

    name = fields.Char(required=True, copy=False, default='New')
    sale_order_id = fields.Many2one(
        'sale.order', required=True, ondelete='cascade', index=True
    )
    company_id = fields.Many2one(
        related='sale_order_id.company_id', store=True, readonly=True
    )
    destination_warehouse_id = fields.Many2one(
        'stock.warehouse', required=True, ondelete='restrict'
    )
    requested_delivery_datetime = fields.Datetime(
        related='sale_order_id.cafe_delivery_deadline',
        string='Requested Delivery Deadline',
        readonly=False,
    )
    line_ids = fields.One2many(
        'cafe.fulfillment.line', 'plan_id', string='Products'
    )
    allocation_ids = fields.One2many(
        'cafe.fulfillment.allocation', 'plan_id', string='Recommendations'
    )
    manufacturing_order_ids = fields.One2many(
        'mrp.production', 'cafe_fulfillment_plan_id', string='Manufacturing Orders'
    )
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('ready', 'Ready'),
            ('delayed', 'Later Delivery Needed'),
            ('partial', 'Partially Available'),
            ('transfers_created', 'Transfers Reserved'),
        ],
        default='draft',
        required=True,
        copy=False,
    )
    deadline_met = fields.Boolean(compute='_compute_delivery_status')
    recommended_delivery_datetime = fields.Datetime(
        compute='_compute_delivery_status'
    )

    @api.depends(
        'requested_delivery_datetime',
        'line_ids.unallocated_qty',
        'allocation_ids.estimated_arrival',
    )
    def _compute_delivery_status(self):
        for plan in self:
            allocations = plan.allocation_ids.filtered(
                lambda allocation: allocation.quantity > 0
            )
            arrivals = allocations.mapped('estimated_arrival')
            complete = bool(plan.line_ids) and all(
                line.product_id.uom_id.is_zero(line.unallocated_qty)
                for line in plan.line_ids
            )
            has_all_arrivals = complete and all(
                allocation.estimated_arrival for allocation in allocations
            )
            plan.recommended_delivery_datetime = (
                max(arrivals) if has_all_arrivals and arrivals else False
            )
            plan.deadline_met = bool(
                plan.requested_delivery_datetime
                and complete
                and has_all_arrivals
                and plan.recommended_delivery_datetime
                <= plan.requested_delivery_datetime
            )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New' and vals.get('sale_order_id'):
                order = self.env['sale.order'].browse(vals['sale_order_id'])
                vals['name'] = _('Fulfillment: %s') % order.name
        return super().create(vals_list)

    def action_recommend(self):
        self.ensure_one()
        if any(self.allocation_ids.mapped('transfer_id')):
            raise UserError(
                _('Recommendations cannot be recalculated after transfers are created.')
            )
        if not self.requested_delivery_datetime:
            raise UserError(
                _('Set a requested delivery deadline on the sales order first.')
            )

        self.allocation_ids.unlink()
        warehouses = self.env['stock.warehouse'].search(
            [('company_id', '=', self.company_id.id)]
        )
        now = fields.Datetime.to_datetime(fields.Datetime.now())
        for line in self.line_ids:
            remaining = line.product_qty
            candidates = []
            total_available = 0.0
            for warehouse in warehouses:
                physical, reserved, available = self._get_branch_stock(
                    warehouse, line.product_id
                )
                total_available += available
                rule = self.env['cafe.branch.stock.rule'].search(
                    [
                        ('warehouse_id', '=', warehouse.id),
                        ('product_id', '=', line.product_id.id),
                    ],
                    limit=1,
                )
                minimum_qty = rule.minimum_qty if rule else 0.0
                is_destination = warehouse == self.destination_warehouse_id
                transferable = (
                    available
                    if is_destination
                    else max(0.0, available - minimum_qty)
                )
                candidates.append(
                    {
                        'warehouse': warehouse,
                        'physical': physical,
                        'reserved': reserved,
                        'available': available,
                        'minimum': minimum_qty,
                        'transferable': transferable,
                        'is_destination': is_destination,
                    }
                )

            candidates.sort(
                key=lambda candidate: (
                    not candidate['is_destination'],
                    candidate['warehouse'].cafe_is_central_bakery,
                    not candidate['warehouse'].cafe_transport_available,
                    candidate['warehouse'].cafe_fulfillment_priority,
                    candidate['warehouse'].cafe_transfer_lead_hours,
                    candidate['warehouse'].name,
                )
            )
            for candidate in candidates:
                quantity = 0.0
                if (
                    not line.product_id.uom_id.is_zero(remaining)
                    and candidate['transferable']
                ):
                    quantity = line.product_id.uom_id.round(
                        min(remaining, candidate['transferable'])
                    )
                warehouse = candidate['warehouse']
                transfer_required = not candidate['is_destination']
                arrival = self._estimate_arrival(
                    warehouse, transfer_required, now
                ) if quantity else False
                self.env['cafe.fulfillment.allocation'].create(
                    {
                        'plan_id': self.id,
                        'line_id': line.id,
                        'source_warehouse_id': warehouse.id,
                        'physical_qty': candidate['physical'],
                        'reserved_qty': candidate['reserved'],
                        'available_qty': candidate['available'],
                        'minimum_qty': candidate['minimum'],
                        'quantity': quantity,
                        'transfer_required': transfer_required,
                        'transport_available': warehouse.cafe_transport_available,
                        'estimated_arrival': arrival,
                    }
                )
                remaining -= quantity

            line.manufacturing_shortage_qty = max(
                0.0, line.product_qty - total_available
            )

        if any(
            not line.product_id.uom_id.is_zero(line.unallocated_qty)
            for line in self.line_ids
        ):
            self.state = 'partial'
        elif self.deadline_met:
            self.state = 'ready'
        else:
            self.state = 'delayed'
        return True

    def _estimate_arrival(self, warehouse, transfer_required, now):
        destination = self.destination_warehouse_id
        hours = destination.cafe_customer_delivery_lead_hours
        if transfer_required:
            if warehouse.cafe_transport_available:
                departure = now
            else:
                departure = warehouse.cafe_next_transport_datetime
                if not departure or departure < now:
                    return False
            hours += warehouse.cafe_transfer_lead_hours
            return departure + timedelta(hours=hours)
        return now + timedelta(hours=hours)

    def _get_branch_stock(self, warehouse, product):
        quants = self.env['stock.quant'].search(
            [
                ('product_id', '=', product.id),
                ('location_id', 'child_of', warehouse.view_location_id.id),
                ('location_id.usage', '=', 'internal'),
                ('company_id', '=', warehouse.company_id.id),
            ]
        )
        physical = sum(quants.mapped('quantity'))
        reserved = sum(quants.mapped('reserved_quantity'))
        return physical, reserved, max(0.0, physical - reserved)

    def action_create_transfers(self):
        self.ensure_one()
        if not self.deadline_met:
            raise UserError(
                _(
                    'The requested delivery deadline is not feasible. '
                    'Offer the recommended later time or revise the plan.'
                )
            )
        if any(allocation.transfer_id for allocation in self.allocation_ids):
            raise UserError(_('Transfers have already been created for this plan.'))

        for allocation in self.allocation_ids.filtered(
            lambda item: item.transfer_required and item.quantity > 0
        ):
            source = allocation.source_warehouse_id
            picking_type = source.int_type_id
            if not picking_type:
                raise UserError(
                    _('Branch %s has no internal transfer operation type.')
                    % source.display_name
                )
            physical_qty, reserved_qty, available = self._get_branch_stock(
                source, allocation.line_id.product_id
            )
            rule = self.env['cafe.branch.stock.rule'].search(
                [
                    ('warehouse_id', '=', source.id),
                    ('product_id', '=', allocation.line_id.product_id.id),
                ],
                limit=1,
            )
            minimum_qty = rule.minimum_qty if rule else 0.0
            if available - minimum_qty < allocation.quantity:
                raise UserError(
                    _(
                        'Stock at %(branch)s changed since the recommendation. '
                        'Recalculate the plan before creating transfers.'
                    )
                    % {'branch': source.display_name}
                )

            picking = self.env['stock.picking'].create(
                {
                    'picking_type_id': picking_type.id,
                    'location_id': source.lot_stock_id.id,
                    'location_dest_id': self.destination_warehouse_id.lot_stock_id.id,
                    'origin': self.sale_order_id.name,
                    'company_id': self.company_id.id,
                }
            )
            self.env['stock.move'].create(
                {
                    'product_id': allocation.line_id.product_id.id,
                    'product_uom_qty': allocation.quantity,
                    'uom_id': allocation.line_id.product_id.uom_id.id,
                    'picking_id': picking.id,
                    'location_id': source.lot_stock_id.id,
                    'location_dest_id': self.destination_warehouse_id.lot_stock_id.id,
                    'company_id': self.company_id.id,
                }
            )
            picking.action_confirm()
            picking.action_assign()
            if picking.state != 'assigned':
                raise UserError(
                    _(
                        'Odoo could not reserve the full transfer from %(branch)s. '
                        'No transfer was completed; recalculate the plan.'
                    )
                    % {'branch': source.display_name}
                )
            allocation.transfer_id = picking

        self.state = 'transfers_created'
        return True

    def action_create_manufacturing_orders(self):
        self.ensure_one()
        shortages = self.line_ids.filtered(
            lambda line: not line.product_id.uom_id.is_zero(
                line.manufacturing_shortage_qty
            )
        )
        if not shortages:
            raise UserError(_('There is no net stock shortage to manufacture.'))

        for line in shortages:
            product = line.product_id
            bom = self.env['mrp.bom'].search(
                [
                    ('product_tmpl_id', '=', product.product_tmpl_id.id),
                    ('type', '=', 'normal'),
                    '|',
                    ('company_id', '=', self.company_id.id),
                    ('company_id', '=', False),
                ],
                limit=1,
            )
            if not bom:
                raise UserError(
                    _('No manufacturing bill of materials is configured for %s.')
                    % product.display_name
                )
            warehouse = self.destination_warehouse_id
            picking_type = bom.picking_type_id or warehouse.manu_type_id
            if not picking_type:
                raise UserError(
                    _('No manufacturing operation type is configured for %s.')
                    % warehouse.display_name
                )
            production = self.env['mrp.production'].create(
                {
                    'product_id': product.id,
                    'product_qty': line.manufacturing_shortage_qty,
                    'product_uom_id': product.uom_id.id,
                    'bom_id': bom.id,
                    'picking_type_id': picking_type.id,
                    'location_src_id': (
                        bom.location_src_id.id or warehouse.lot_stock_id.id
                    ),
                    'location_dest_id': warehouse.lot_stock_id.id,
                    'company_id': self.company_id.id,
                    'origin': self.sale_order_id.name,
                    'cafe_fulfillment_plan_id': self.id,
                }
            )
            production.action_confirm()
        return True


class CafeFulfillmentLine(models.Model):
    _name = 'cafe.fulfillment.line'
    _description = 'Fulfillment Product Demand'
    _rec_name = 'product_id'
    _order = 'product_id'

    plan_id = fields.Many2one(
        'cafe.fulfillment.plan', required=True, ondelete='cascade', index=True
    )
    company_id = fields.Many2one(
        related='plan_id.company_id', store=True, readonly=True
    )
    product_id = fields.Many2one('product.product', required=True, readonly=True)
    product_qty = fields.Float(string='Requested Quantity', required=True, readonly=True)
    allocation_ids = fields.One2many(
        'cafe.fulfillment.allocation', 'line_id', string='Source Recommendations'
    )
    allocated_qty = fields.Float(
        compute='_compute_allocation_quantities', store=True, compute_sudo=True
    )
    unallocated_qty = fields.Float(
        compute='_compute_allocation_quantities', store=True, compute_sudo=True
    )
    fulfilled_qty = fields.Float(
        compute='_compute_delivery_quantities', compute_sudo=True
    )
    pending_qty = fields.Float(
        compute='_compute_delivery_quantities', compute_sudo=True
    )
    manufacturing_shortage_qty = fields.Float(
        string='Manufacturing Shortage', readonly=True
    )

    @api.depends('product_qty', 'allocation_ids.quantity')
    def _compute_allocation_quantities(self):
        for line in self:
            allocated = sum(line.allocation_ids.mapped('quantity'))
            line.allocated_qty = allocated
            line.unallocated_qty = max(0.0, line.product_qty - allocated)

    @api.depends(
        'product_qty',
        'plan_id.sale_order_id.order_line.qty_delivered',
    )
    def _compute_delivery_quantities(self):
        for line in self:
            delivered = 0.0
            for sale_line in line.plan_id.sale_order_id.order_line.filtered(
                lambda item: item.product_id == line.product_id
            ):
                delivered += sale_line.product_uom._compute_quantity(
                    sale_line.qty_delivered, line.product_id.uom_id
                )
            line.fulfilled_qty = delivered
            line.pending_qty = max(0.0, line.product_qty - delivered)


class CafeFulfillmentAllocation(models.Model):
    _name = 'cafe.fulfillment.allocation'
    _description = 'Fulfillment Source Recommendation'
    _order = 'estimated_arrival, id'

    plan_id = fields.Many2one(
        'cafe.fulfillment.plan', required=True, ondelete='cascade', index=True
    )
    company_id = fields.Many2one(
        related='plan_id.company_id', store=True, readonly=True
    )
    line_id = fields.Many2one(
        'cafe.fulfillment.line', required=True, ondelete='cascade', index=True
    )
    source_warehouse_id = fields.Many2one(
        'stock.warehouse', required=True, ondelete='restrict'
    )
    physical_qty = fields.Float(readonly=True)
    reserved_qty = fields.Float(readonly=True)
    available_qty = fields.Float(readonly=True)
    minimum_qty = fields.Float(readonly=True)
    quantity = fields.Float(string='Recommended Quantity', readonly=True)
    transfer_required = fields.Boolean(readonly=True)
    transport_available = fields.Boolean(readonly=True)
    estimated_arrival = fields.Datetime(readonly=True)
    transfer_id = fields.Many2one('stock.picking', readonly=True, copy=False)


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    cafe_fulfillment_plan_id = fields.Many2one(
        'cafe.fulfillment.plan', readonly=True, copy=False, index=True
    )
