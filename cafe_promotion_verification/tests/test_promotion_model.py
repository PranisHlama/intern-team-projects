from odoo.tests import TransactionCase, tagged
from odoo.exceptions import ValidationError
from datetime import date, timedelta


@tagged('post_install', '-at_install')
class TestCafePromotionModel(TransactionCase):
    def setUp(self):
        super().setUp()
        self.Promotion = self.env['cafe.promotion']
        self.PosConfig = self.env['pos.config']
        
        # Create test POS configs
        self.branch_a = self.PosConfig.create({
            'name': 'Test Branch A',
            'module_pos_restaurant': True,
        })
        self.branch_b = self.PosConfig.create({
            'name': 'Test Branch B',
            'module_pos_restaurant': True,
        })
        
        self.today = date.today()
        self.tomorrow = self.today + timedelta(days=1)
        self.next_week = self.today + timedelta(weeks=1)
        self.last_week = self.today - timedelta(weeks=1)

    def test_create_promotion_basic(self):
        """Test basic promotion creation with all required fields."""
        promo = self.Promotion.create({
            'name': 'Test Promotion',
            'discount_percentage': 10.0,
            'start_date': self.today,
            'end_date': self.next_week,
            'start_time': 6.0,
            'end_time': 10.0,
            'pos_config_ids': [(6, 0, [self.branch_a.id])],
            'minimum_amount': 5.0,
            'priority': 10,
        })
        self.assertEqual(promo.name, 'Test Promotion')
        self.assertEqual(promo.discount_percentage, 10.0)
        self.assertTrue(promo.active)

    def test_discount_percentage_constraint(self):
        """Test discount percentage must be 0-100."""
        with self.assertRaises(ValidationError):
            self.Promotion.create({
                'name': 'Invalid Promo',
                'discount_percentage': -5.0,
                'start_time': 6.0,
                'end_time': 10.0,
            })
        
        with self.assertRaises(ValidationError):
            self.Promotion.create({
                'name': 'Invalid Promo',
                'discount_percentage': 150.0,
                'start_time': 6.0,
                'end_time': 10.0,
            })

    def test_time_range_constraint(self):
        """Test start_time must be before end_time."""
        with self.assertRaises(ValidationError):
            self.Promotion.create({
                'name': 'Invalid Time Promo',
                'discount_percentage': 10.0,
                'start_time': 10.0,
                'end_time': 6.0,
            })
        
        with self.assertRaises(ValidationError):
            self.Promotion.create({
                'name': 'Invalid Time Promo',
                'discount_percentage': 10.0,
                'start_time': 10.0,
                'end_time': 10.0,
            })

    def test_date_range_constraint(self):
        """Test start_date must be before or equal to end_date."""
        with self.assertRaises(ValidationError):
            self.Promotion.create({
                'name': 'Invalid Date Promo',
                'discount_percentage': 10.0,
                'start_time': 6.0,
                'end_time': 10.0,
                'start_date': self.next_week,
                'end_date': self.today,
            })

    def test_is_active_on_date(self):
        """Test promotion date activation logic."""
        promo = self.Promotion.create({
            'name': 'Date Test Promo',
            'discount_percentage': 10.0,
            'start_time': 6.0,
            'end_time': 10.0,
            'start_date': self.today,
            'end_date': self.next_week,
        })
        
        self.assertTrue(promo.is_active_on_date(self.today))
        self.assertTrue(promo.is_active_on_date(self.today + timedelta(days=3)))
        self.assertTrue(promo.is_active_on_date(self.next_week))
        self.assertFalse(promo.is_active_on_date(self.last_week))
        self.assertFalse(promo.is_active_on_date(self.next_week + timedelta(days=1)))
        
        # Test inactive promotion
        promo.active = False
        self.assertFalse(promo.is_active_on_date(self.today))

    def test_is_time_valid(self):
        """Test promotion time window validation."""
        promo = self.Promotion.create({
            'name': 'Time Test Promo',
            'discount_percentage': 10.0,
            'start_time': 6.0,
            'end_time': 10.0,
        })
        
        self.assertTrue(promo.is_time_valid(6.0))   # Exactly at start
        self.assertTrue(promo.is_time_valid(8.5))   # In middle
        self.assertTrue(promo.is_time_valid(9.99))  # Just before end
        self.assertFalse(promo.is_time_valid(5.99)) # Before start
        self.assertFalse(promo.is_time_valid(10.0)) # Exactly at end
        self.assertFalse(promo.is_time_valid(12.0)) # After end

    def test_is_branch_applicable(self):
        """Test branch applicability."""
        promo = self.Promotion.create({
            'name': 'Branch Test Promo',
            'discount_percentage': 10.0,
            'start_time': 6.0,
            'end_time': 10.0,
            'pos_config_ids': [(6, 0, [self.branch_a.id])],
        })
        
        self.assertTrue(promo.is_branch_applicable(self.branch_a.id))
        self.assertFalse(promo.is_branch_applicable(self.branch_b.id))
        
        # Test promotion with no branch restriction (applies to all)
        promo_no_branch = self.Promotion.create({
            'name': 'No Branch Promo',
            'discount_percentage': 10.0,
            'start_time': 6.0,
            'end_time': 10.0,
        })
        self.assertTrue(promo_no_branch.is_branch_applicable(self.branch_a.id))
        self.assertTrue(promo_no_branch.is_branch_applicable(self.branch_b.id))

    def test_is_amount_eligible(self):
        """Test minimum amount eligibility."""
        promo = self.Promotion.create({
            'name': 'Amount Test Promo',
            'discount_percentage': 10.0,
            'start_time': 6.0,
            'end_time': 10.0,
            'minimum_amount': 15.0,
        })
        
        self.assertTrue(promo.is_amount_eligible(20.0))
        self.assertTrue(promo.is_amount_eligible(15.0))
        self.assertFalse(promo.is_amount_eligible(10.0))
        self.assertFalse(promo.is_amount_eligible(0.0))


@tagged('post_install', '-at_install')
class TestPosOrderPromotionFields(TransactionCase):
    def setUp(self):
        super().setUp()
        self.PosOrder = self.env['pos.order']
        self.Partner = self.env['res.partner']
        self.Promotion = self.env['cafe.promotion']
        self.PosConfig = self.env['pos.config']
        
        self.config = self.PosConfig.create({
            'name': 'Test Config',
            'module_pos_restaurant': True,
        })
        self.partner = self.Partner.create({'name': 'Test Customer'})
        self.promo = self.Promotion.create({
            'name': 'Test Promo',
            'discount_percentage': 15.0,
            'start_time': 6.0,
            'end_time': 10.0,
        })

    def test_pos_order_promotion_fields(self):
        """Test pos.order promotion audit fields."""
        order = self.PosOrder.create({
            'partner_id': self.partner.id,
            'config_id': self.config.id,
            'amount_total': 100.0,
            'applied_promotion_id': self.promo.id,
            'applied_discount_percentage': 15.0,
            'applied_discount_amount': 15.0,
            'promotion_type': 'time_based',
        })
        
        self.assertEqual(order.applied_promotion_id, self.promo)
        self.assertEqual(order.applied_discount_percentage, 15.0)
        self.assertEqual(order.applied_discount_amount, 15.0)
        self.assertEqual(order.promotion_type, 'time_based')