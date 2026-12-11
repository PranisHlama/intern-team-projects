from datetime import timedelta
from uuid import uuid4

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestCafeFulfillment(TransactionCase):
    def test_reserved_stock_and_delivery_deadline(self):
        warehouses = {}
        warehouse_values = [
            ('Thamel', 'CFTH', 5, 0, 0, True, False),
            ('Jhamsikhel', 'CFJH', 8, 0, 10, True, False),
            ('Boudha', 'CFBO', 3, 0, 20, True, False),
            ('Durbar Marg', 'CFDM', 4, 0, 30, True, False),
            ('Baneshwor', 'CFBA', 12, 10, 90, True, False),
            ('Central Bakery', 'CFCB', 35, 0, 10, False, True),
        ]
        Warehouse = self.env['stock.warehouse']
        suffix = uuid4().hex[:3].upper()
        while Warehouse.search_count(
            [
                '|',
                ('name', 'in', ['%s %s' % (name, suffix) for name, *_ in warehouse_values]),
                ('code', 'in', ['%s%s' % (code[-2:], suffix) for _, code, *_ in warehouse_values]),
            ]
        ):
            suffix = uuid4().hex[:3].upper()
        for name, code, physical, reserved, priority, transport, central in warehouse_values:
            warehouse = Warehouse.sudo().create(
                {'name': '%s %s' % (name, suffix), 'code': '%s%s' % (code[-2:], suffix)}
            )
            warehouse.write(
                {
                    'cafe_fulfillment_priority': priority,
                    'cafe_transport_available': transport,
                    'cafe_is_central_bakery': central,
                    'cafe_transfer_lead_hours': 1.0,
                    'cafe_customer_delivery_lead_hours': 1.0,
                }
            )
            if not transport:
                warehouse.cafe_next_transport_datetime = (
                    fields.Datetime.now() + timedelta(days=1)
                )
            warehouses[name] = warehouse

        product = self.env['product.product'].create(
            {'name': 'Chocolate Cake', 'is_storable': True}
        )
        quant_model = self.env['stock.quant']
        for name, _, physical, reserved, *_ in warehouse_values:
            location = warehouses[name].lot_stock_id
            quant_model._update_available_quantity(product, location, physical)
            if reserved:
                quant_model._update_available_quantity(
                    product, location, reserved_quantity=reserved
                )

        deadline = fields.Datetime.now() + timedelta(hours=6)
        partner = self.env['res.partner'].create(
            {'name': 'Cafe fulfillment test customer %s' % suffix}
        )
        order20 = self._create_order(partner, product, warehouses['Thamel'], 20, deadline)
        plan20 = self._create_plan(order20, warehouses['Thamel'], product, 20)
        plan20.action_recommend()

        allocation_by_branch = {
            name: plan20.allocation_ids.filtered(
                lambda allocation: allocation.source_warehouse_id == warehouse
            )
            for name, warehouse in warehouses.items()
        }
        self.assertEqual(
            {
                name: allocation_by_branch[name].quantity
                for name in ('Thamel', 'Jhamsikhel', 'Boudha', 'Durbar Marg')
            },
            {'Thamel': 5, 'Jhamsikhel': 8, 'Boudha': 3, 'Durbar Marg': 4},
        )
        self.assertEqual(allocation_by_branch['Baneshwor'].available_qty, 2)
        self.assertEqual(allocation_by_branch['Baneshwor'].quantity, 0)
        self.assertEqual(allocation_by_branch['Central Bakery'].available_qty, 35)
        self.assertTrue(plan20.deadline_met)

        order25 = self._create_order(
            partner, product, warehouses['Thamel'], 25, deadline
        )
        plan25 = self._create_plan(order25, warehouses['Thamel'], product, 25)
        plan25.action_recommend()
        self.assertFalse(plan25.deadline_met)
        self.assertEqual(
            allocation_by_branch.get('Central Bakery').quantity,
            0,
        )
        late_bakery_allocation = plan25.allocation_ids.filtered(
            lambda allocation: allocation.source_warehouse_id == warehouses['Central Bakery']
            and allocation.quantity > 0
        )
        self.assertEqual(sum(late_bakery_allocation.mapped('quantity')), 3)
        with self.assertRaises(UserError):
            plan25.action_create_transfers()
        with self.assertRaises(UserError):
            order20.action_confirm()

        plan20.action_create_transfers()
        self.assertEqual(
            set(
                plan20.allocation_ids.filtered('quantity')
                .filtered('transfer_required')
                .mapped('transfer_id.state')
            ),
            {'assigned'},
        )
        order20.action_confirm()

    def _create_order(self, partner, product, warehouse, quantity, deadline):
        order = self.env['sale.order'].create(
            {
                'partner_id': partner.id,
                'warehouse_id': warehouse.id,
                'cafe_delivery_deadline': deadline,
            }
        )
        self.env['sale.order.line'].create(
            {
                'order_id': order.id,
                'product_id': product.id,
                'product_uom_qty': quantity,
                'price_unit': 10.0,
            }
        )
        return order

    def _create_plan(self, order, warehouse, product, quantity):
        plan = self.env['cafe.fulfillment.plan'].create(
            {
                'sale_order_id': order.id,
                'destination_warehouse_id': warehouse.id,
            }
        )
        self.env['cafe.fulfillment.line'].create(
            {
                'plan_id': plan.id,
                'product_id': product.id,
                'product_qty': quantity,
            }
        )
        return plan
