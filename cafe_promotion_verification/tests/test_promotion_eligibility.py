from odoo.tests import TransactionCase, tagged
from datetime import date, timedelta, datetime
from odoo.fields import Datetime


@tagged('post_install', '-at_install')
class TestPromotionEligibility(TransactionCase):
    def setUp(self):
        super().setUp()
        self.Service = self.env['cafe.promotion.eligibility.service']
        self.Promotion = self.env['cafe.promotion']
        self.Partner = self.env['res.partner']
        self.PosConfig = self.env['pos.config']
        
        self.today = date.today()
        self.next_week = self.today + timedelta(weeks=1)
        self.last_week = self.today - timedelta(weeks=1)
        
        # Create POS configs
        self.branch_a = self.PosConfig.create({
            'name': 'Branch A',
            'module_pos_restaurant': True,
        })
        self.branch_b = self.PosConfig.create({
            'name': 'Branch B',
            'module_pos_restaurant': True,
        })
        
        # Create promotions
        self.morning_promo = self.Promotion.create({
            'name': 'Morning Coffee Deal',
            'discount_percentage': 10.0,
            'start_date': self.today,
            'end_date': self.next_week,
            'start_time': 6.0,
            'end_time': 10.0,
            'minimum_amount': 5.0,
            'pos_config_ids': [(6, 0, [self.branch_a.id, self.branch_b.id])],
            'priority': 10,
        })
        
        self.happy_hour_promo = self.Promotion.create({
            'name': 'Happy Hour',
            'discount_percentage': 15.0,
            'start_date': self.today,
            'end_date': self.next_week,
            'start_time': 15.0,
            'end_time': 17.0,
            'minimum_amount': 10.0,
            'pos_config_ids': [(6, 0, [self.branch_a.id, self.branch_b.id])],
            'priority': 20,
        })
        
        # Create customers
        self.student_verified = self.Partner.create({
            'name': 'Verified Student',
            'membership_type': 'student',
            'verification_status': 'verified',
            'verification_date': self.today,
            'verification_expiry_date': self.next_week,
        })
        
        self.corporate_verified = self.Partner.create({
            'name': 'Verified Corporate',
            'membership_type': 'corporate',
            'verification_status': 'verified',
            'verification_date': self.today,
            'verification_expiry_date': self.next_week,
        })
        
        self.student_pending = self.Partner.create({
            'name': 'Pending Student',
            'membership_type': 'student',
            'verification_status': 'pending',
        })
        
        self.regular_customer = self.Partner.create({
            'name': 'Regular Customer',
            'membership_type': 'regular',
        })

    def _create_mock_order(self, amount_total, order_time, order_date=None, config=None, partner=None):
        """Create a mock order dict for eligibility testing."""
        if order_date is None:
            order_date = self.today
        if config is None:
            config = self.branch_a
            
        order_datetime = datetime.combine(order_date, datetime.min.time().replace(hour=int(order_time)))
        order_datetime = order_datetime.replace(minute=int((order_time % 1) * 60))
        
        return {
            'amount_total': amount_total,
            'date_order': Datetime.to_string(order_datetime),
        }, config, partner

    def test_morning_promo_eligible_before_10am(self):
        """Test Morning Coffee Deal applies before 10 AM."""
        order_data, config, _ = self._create_mock_order(20.0, 9.0)  # 9:00 AM
        eligible = self.Service.get_eligible_promotions(order_data, self.env['res.partner'], config)
        
        self.assertIn(self.morning_promo, eligible)
        self.assertNotIn(self.happy_hour_promo, eligible)

    def test_morning_promo_not_eligible_after_10am(self):
        """Test Morning Coffee Deal does not apply after 10 AM."""
        order_data, config, _ = self._create_mock_order(20.0, 10.0)  # 10:00 AM
        eligible = self.Service.get_eligible_promotions(order_data, self.env['res.partner'], config)
        
        self.assertNotIn(self.morning_promo, eligible)

    def test_happy_hour_eligible_3pm_to_5pm(self):
        """Test Happy Hour applies 3 PM to 5 PM."""
        order_data, config, _ = self._create_mock_order(20.0, 16.0)  # 4:00 PM
        eligible = self.Service.get_eligible_promotions(order_data, self.env['res.partner'], config)
        
        self.assertIn(self.happy_hour_promo, eligible)
        self.assertNotIn(self.morning_promo, eligible)

    def test_happy_hour_not_eligible_at_5pm(self):
        """Test Happy Hour does not apply at 5 PM."""
        order_data, config, _ = self._create_mock_order(20.0, 17.0)  # 5:00 PM
        eligible = self.Service.get_eligible_promotions(order_data, self.env['res.partner'], config)
        
        self.assertNotIn(self.happy_hour_promo, eligible)

    def test_promo_branch_isolation(self):
        """Test promotion only applies to configured branches."""
        # Create branch-specific promo
        branch_a_only = self.Promotion.create({
            'name': 'Branch A Only',
            'discount_percentage': 20.0,
            'start_time': 6.0,
            'end_time': 22.0,
            'pos_config_ids': [(6, 0, [self.branch_a.id])],
        })
        
        order_data_a, _, _ = self._create_mock_order(20.0, 12.0, config=self.branch_a)
        order_data_b, _, _ = self._create_mock_order(20.0, 12.0, config=self.branch_b)
        
        eligible_a = self.Service.get_eligible_promotions(order_data_a, self.env['res.partner'], self.branch_a)
        eligible_b = self.Service.get_eligible_promotions(order_data_b, self.env['res.partner'], self.branch_b)
        
        self.assertIn(branch_a_only, eligible_a)
        self.assertNotIn(branch_a_only, eligible_b)

    def test_promo_minimum_amount(self):
        """Test promotion minimum amount requirement."""
        order_data_low, config, _ = self._create_mock_order(3.0, 9.0)  # Below $5 minimum
        order_data_high, config, _ = self._create_mock_order(10.0, 9.0)  # Above $5 minimum
        
        eligible_low = self.Service.get_eligible_promotions(order_data_low, self.env['res.partner'], config)
        eligible_high = self.Service.get_eligible_promotions(order_data_high, self.env['res.partner'], config)
        
        self.assertNotIn(self.morning_promo, eligible_low)
        self.assertIn(self.morning_promo, eligible_high)

    def test_promo_inactive_not_eligible(self):
        """Test inactive promotion not eligible."""
        self.morning_promo.active = False
        
        order_data, config, _ = self._create_mock_order(20.0, 9.0)
        eligible = self.Service.get_eligible_promotions(order_data, self.env['res.partner'], config)
        
        self.assertNotIn(self.morning_promo, eligible)

    def test_promo_expired_not_eligible(self):
        """Test expired promotion not eligible."""
        self.morning_promo.end_date = self.last_week
        
        order_data, config, _ = self._create_mock_order(20.0, 9.0)
        eligible = self.Service.get_eligible_promotions(order_data, self.env['res.partner'], config)
        
        self.assertNotIn(self.morning_promo, eligible)

    def test_membership_discount_student_verified(self):
        """Test verified student gets 10% membership discount."""
        discount = self.Service.get_membership_discount(self.student_verified)
        self.assertEqual(discount, 10.0)

    def test_membership_discount_corporate_verified(self):
        """Test verified corporate gets 15% membership discount."""
        discount = self.Service.get_membership_discount(self.corporate_verified)
        self.assertEqual(discount, 15.0)

    def test_membership_discount_pending_zero(self):
        """Test pending student gets 0% membership discount."""
        discount = self.Service.get_membership_discount(self.student_pending)
        self.assertEqual(discount, 0.0)

    def test_membership_discount_regular_zero(self):
        """Test regular customer gets 0% membership discount."""
        discount = self.Service.get_membership_discount(self.regular_customer)
        self.assertEqual(discount, 0.0)

    def test_select_best_promotion_time_based_wins(self):
        """Test time-based promotion wins when higher than membership."""
        # Happy Hour 15% vs Student 10% -> Happy Hour wins
        result = self.Service.select_best_promotion(self.happy_hour_promo, 10.0)
        
        self.assertEqual(result['promotion'], self.happy_hour_promo)
        self.assertEqual(result['discount_percentage'], 15.0)
        self.assertEqual(result['promotion_type'], 'time_based')

    def test_select_best_promotion_membership_wins(self):
        """Test membership wins when higher than time-based."""
        # Morning 10% vs Corporate 15% -> Corporate wins
        result = self.Service.select_best_promotion(self.morning_promo, 15.0)
        
        self.assertIsNone(result['promotion'])
        self.assertEqual(result['discount_percentage'], 15.0)
        self.assertEqual(result['promotion_type'], 'membership')

    def test_select_best_promotion_tie_priority_wins(self):
        """Test tie-break: higher priority wins."""
        # Both 10%, morning priority 10, create another with priority 20
        promo_high_priority = self.Promotion.create({
            'name': 'High Priority Promo',
            'discount_percentage': 10.0,
            'start_time': 6.0,
            'end_time': 10.0,
            'priority': 20,
            'pos_config_ids': [(6, 0, [self.branch_a.id])],
        })
        
        result = self.Service.select_best_promotion(promo_high_priority | self.morning_promo, 0.0)
        
        self.assertEqual(result['promotion'], promo_high_priority)
        self.assertEqual(result['discount_percentage'], 10.0)

    def test_select_best_promotion_tie_id_wins(self):
        """Test tie-break: lower ID (earlier created) wins when priority equal."""
        # Create two promos with same discount and priority
        promo_later = self.Promotion.create({
            'name': 'Later Promo',
            'discount_percentage': 10.0,
            'start_time': 6.0,
            'end_time': 10.0,
            'priority': 10,
            'pos_config_ids': [(6, 0, [self.branch_a.id])],
        })
        
        # morning_promo has lower ID (created first)
        result = self.Service.select_best_promotion(self.morning_promo | promo_later, 0.0)
        
        self.assertEqual(result['promotion'], self.morning_promo)

    def test_select_best_promotion_membership_tie_priority_zero(self):
        """Test membership wins tie when time-based priority <= 0."""
        promo_zero_priority = self.Promotion.create({
            'name': 'Zero Priority Promo',
            'discount_percentage': 10.0,
            'start_time': 6.0,
            'end_time': 10.0,
            'priority': 0,
            'pos_config_ids': [(6, 0, [self.branch_a.id])],
        })
        
        result = self.Service.select_best_promotion(promo_zero_priority, 10.0)
        
        self.assertIsNone(result['promotion'])
        self.assertEqual(result['discount_percentage'], 10.0)
        self.assertEqual(result['promotion_type'], 'membership')

    def test_validate_and_apply_time_based(self):
        """Test server-side validation and application of time-based promo."""
        order = self.env['pos.order'].create({
            'partner_id': self.regular_customer.id,
            'config_id': self.branch_a.id,
            'amount_total': 100.0,
        })
        
        order_data = {
            'amount_total': 100.0,
            'date_order': Datetime.to_string(datetime.combine(self.today, datetime.min.time().replace(hour=9))),
        }
        
        result = self.Service.validate_and_apply(
            order, self.morning_promo, 10.0, 10.0, 'time_based'
        )
        
        self.assertTrue(result['success'])
        order.refresh()
        self.assertEqual(order.applied_promotion_id, self.morning_promo)
        self.assertEqual(order.applied_discount_percentage, 10.0)
        self.assertEqual(order.promotion_type, 'time_based')

    def test_validate_and_apply_membership(self):
        """Test server-side validation and application of membership discount."""
        order = self.env['pos.order'].create({
            'partner_id': self.student_verified.id,
            'config_id': self.branch_a.id,
            'amount_total': 100.0,
        })
        
        result = self.Service.validate_and_apply(
            order, None, 10.0, 10.0, 'membership'
        )
        
        self.assertTrue(result['success'])
        order.refresh()
        self.assertEqual(order.applied_discount_percentage, 10.0)
        self.assertEqual(order.promotion_type, 'membership')
        self.assertFalse(order.applied_promotion_id)

    def test_validate_and_apply_rejects_expired_promo(self):
        """Test validation rejects expired promotion."""
        order = self.env['pos.order'].create({
            'partner_id': self.regular_customer.id,
            'config_id': self.branch_a.id,
            'amount_total': 100.0,
        })
        
        # Expire the promotion
        self.morning_promo.end_date = self.last_week
        
        result = self.Service.validate_and_apply(
            order, self.morning_promo, 10.0, 10.0, 'time_based'
        )
        
        self.assertFalse(result['success'])
        self.assertEqual(result['error'], 'Promotion no longer eligible')

    def test_validate_and_apply_rejects_ineligible_membership(self):
        """Test validation rejects ineligible membership."""
        order = self.env['pos.order'].create({
            'partner_id': self.student_pending.id,  # Pending, not verified
            'config_id': self.branch_a.id,
            'amount_total': 100.0,
        })
        
        result = self.Service.validate_and_apply(
            order, None, 10.0, 10.0, 'membership'
        )
        
        self.assertFalse(result['success'])
        self.assertEqual(result['error'], 'Membership no longer eligible')

    def test_auto_expire_verifications(self):
        """Test scheduled job auto-expires verifications."""
        # Create expired customer
        expired_customer = self.Partner.create({
            'name': 'Expired Customer',
            'membership_type': 'student',
            'verification_status': 'verified',
            'verification_date': self.last_week,
            'verification_expiry_date': self.last_week + timedelta(days=10),
        })
        
        count = self.Service.auto_expire_verifications()
        
        expired_customer.refresh()
        self.assertEqual(expired_customer.verification_status, 'expired')
        self.assertGreaterEqual(count, 1)